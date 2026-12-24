from datetime import datetime, timedelta, timezone
import hashlib
import io
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from reportlab.graphics import renderSVG
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, require_business_owner, verify_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.rate_limit import enforce_public_rate_limit
from app.models.business import Business, BusinessMember
from app.models.catalog import Product, ProductCategory
from app.models.storefront import StorefrontAnalyticsEvent, StorefrontSettings
from app.schemas.catalog import ProductCategoryResponse, PublicProductResponse
from app.schemas.storefront import (
    PublicStorefrontEventRequest,
    PublicStorefrontResponse,
    StorefrontSettingsResponse,
    StorefrontSettingsUpdateRequest,
)
from app.utils.whatsapp import build_whatsapp_url

router = APIRouter(prefix="/storefront", tags=["Storefront"])

VALID_THEMES = {"retail", "grocery", "clothing", "food", "masala", "services"}


class StorefrontDraftRequest(BaseModel):
    theme: Literal["retail", "grocery", "clothing", "food", "masala", "services"] | None = None
    headline: str | None = Field(default=None, max_length=180)
    about_section: str | None = Field(default=None, max_length=2000)
    contact_note: str | None = Field(default=None, max_length=300)
    primary_color: str | None = Field(default=None, max_length=20)
    show_prices: bool | None = None
    show_address: bool | None = None
    show_hours: bool | None = None
    enable_enquiries: bool | None = None
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=300)


def _get_or_create_settings(db: Session, business_id) -> StorefrontSettings:
    sf = db.scalars(
        select(StorefrontSettings).where(StorefrontSettings.business_id == business_id)
    ).first()
    if sf is None:
        sf = StorefrontSettings(business_id=business_id)
        db.add(sf)
        db.commit()
        db.refresh(sf)
    return sf


def _daily_visitor_hash(request: Request) -> str:
    ip = request.client.host if request.client else "unknown"
    day = datetime.now(timezone.utc).date().isoformat()
    return hashlib.sha256(f"{day}:{ip}".encode("utf-8")).hexdigest()


@router.get("/settings", summary="Get current business storefront settings (includes draft for owner preview)")
def get_storefront_settings(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    sf = _get_or_create_settings(db, membership.business_id)
    data = StorefrontSettingsResponse.model_validate(sf).model_dump(mode="json")
    data["operating_hours"] = membership.business.operating_hours
    data["social_links"] = membership.business.social_links
    data["theme"] = sf.theme
    data["about_section"] = sf.about_section
    data["contact_note"] = sf.contact_note
    data["is_published"] = sf.is_published
    data["draft_config"] = sf.draft_config
    return {"data": data}


@router.patch("/settings", summary="Update published storefront settings (Owner only)")
def update_storefront_settings(
    payload: StorefrontSettingsUpdateRequest,
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    sf = _get_or_create_settings(db, membership.business_id)
    business = db.get(Business, membership.business_id)
    updates = payload.model_dump(exclude_unset=True)

    if "custom_domain" in updates and updates["custom_domain"]:
        domain_clean = updates["custom_domain"].strip().lower()
        dup = db.scalars(
            select(StorefrontSettings.id).where(
                StorefrontSettings.custom_domain == domain_clean,
                StorefrontSettings.business_id != membership.business_id,
            )
        ).first()
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DOMAIN_TAKEN", "message": "This custom domain is already reserved."},
            )
        sf.custom_domain = domain_clean
        sf.domain_verified = False
        updates.pop("custom_domain")

    if "operating_hours" in updates and business is not None:
        business.operating_hours = updates.pop("operating_hours")
    if "social_links" in updates and business is not None:
        business.social_links = updates.pop("social_links")

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(sf, field, value)

    db.commit()
    db.refresh(sf)
    data = StorefrontSettingsResponse.model_validate(sf).model_dump(mode="json")
    data["operating_hours"] = business.operating_hours if business else None
    data["social_links"] = business.social_links if business else None
    data["theme"] = sf.theme
    data["is_published"] = sf.is_published
    data["draft_config"] = sf.draft_config
    return {"data": data}


@router.post("/draft", summary="Save draft storefront changes without exposing publicly")
def save_storefront_draft(
    payload: StorefrontDraftRequest,
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    sf = _get_or_create_settings(db, membership.business_id)
    merged = dict(sf.draft_config or {})
    for field, value in payload.model_dump(exclude_unset=True).items():
        merged[field] = value
    sf.draft_config = merged
    db.commit()
    return {"data": {"draft_saved": True, "draft_config": sf.draft_config}}


@router.post("/publish", summary="Publish saved draft changes to the live public storefront")
def publish_storefront_draft(
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    sf = _get_or_create_settings(db, membership.business_id)
    draft = sf.draft_config or {}
    allowed_fields = {
        "theme", "headline", "about_section", "contact_note", "primary_color",
        "show_prices", "show_address", "show_hours", "enable_enquiries",
        "seo_title", "seo_description",
    }
    for key, val in draft.items():
        if key in allowed_fields:
            if key == "theme" and val not in VALID_THEMES:
                continue
            setattr(sf, key, val)
    sf.draft_config = None
    sf.is_published = True
    db.commit()
    return {"data": {"published": True, "theme": sf.theme}}


@router.get("/qr", summary="Generate downloadable SVG QR code for the published storefront")
def get_storefront_qr(
    membership: BusinessMember = Depends(get_current_membership),
    settings: Settings = Depends(get_settings),
) -> Response:
    biz = membership.business
    public_url = f"{settings.FRONTEND_URL.rstrip('/')}/store/{biz.slug}"
    qr_widget = qr.QrCodeWidget(public_url)
    bounds = qr_widget.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    size = 240
    drawing = Drawing(size, size, transform=[size / width, 0, 0, size / height, 0, 0])
    drawing.add(qr_widget)
    buf = io.StringIO()
    renderSVG.drawToFile(drawing, buf)
    return Response(
        content=buf.getvalue().encode("utf-8"),
        media_type="image/svg+xml",
        headers={"Content-Disposition": f'attachment; filename="{biz.slug}-qr.svg"'},
    )


@router.get("/analytics", summary="Privacy-safe storefront visitor analytics")
def get_storefront_analytics(
    days: int = Query(default=30, ge=1, le=180),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    since = datetime.now(timezone.utc).date() - timedelta(days=days - 1)
    events = db.scalars(
        select(StorefrontAnalyticsEvent).where(
            StorefrontAnalyticsEvent.business_id == membership.business_id,
            StorefrontAnalyticsEvent.event_date >= since,
        )
    ).all()
    counts = {
        "storefront_view": 0,
        "product_view": 0,
        "whatsapp_click": 0,
        "call_click": 0,
        "enquiry_submit": 0,
    }
    unique_hashes: set[str] = set()
    for e in events:
        if e.event_type in counts:
            counts[e.event_type] += 1
        if e.event_type == "storefront_view" and e.visitor_hash:
            unique_hashes.add(e.visitor_hash)
    visits = counts["storefront_view"]
    conversion = round((counts["enquiry_submit"] / visits) * 100, 1) if visits else 0.0
    return {
        "data": {
            "days": days,
            "total_visits": visits,
            "unique_visitors": len(unique_hashes),
            "product_views": counts["product_view"],
            "whatsapp_clicks": counts["whatsapp_click"],
            "call_clicks": counts["call_click"],
            "enquiry_submissions": counts["enquiry_submit"],
            "conversion_rate": conversion,
            "privacy_note": "Uses daily salted visitor hashes — raw IPs and device identities are never stored.",
        }
    }


@router.get("/public/{slug}", summary="Fetch complete published storefront payload (never exposes draft_config)")
def get_public_storefront(slug: str, db: Session = Depends(get_db)) -> dict:
    business = db.scalars(
        select(Business)
        .options(joinedload(Business.category))
        .where(
            Business.slug == slug.strip().lower(),
            Business.is_public.is_(True),
            Business.status == "active",
        )
    ).first()
    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "STOREFRONT_NOT_FOUND", "message": "Storefront not found."},
        )

    sf = db.scalars(
        select(StorefrontSettings).where(StorefrontSettings.business_id == business.id)
    ).first()
    if sf is not None and not sf.is_published:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "STOREFRONT_NOT_PUBLISHED", "message": "Storefront not found."},
        )

    show_prices = sf.show_prices if sf else True
    show_address = sf.show_address if sf else True
    show_hours = sf.show_hours if sf else True
    enable_enquiries = sf.enable_enquiries if sf else True

    categories = db.scalars(
        select(ProductCategory)
        .where(ProductCategory.business_id == business.id)
        .order_by(ProductCategory.sort_order.asc(), ProductCategory.name.asc())
    ).all()

    products = db.scalars(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.images))
        .where(Product.business_id == business.id, Product.status.in_(["active", "out_of_stock"]))
        .order_by(Product.is_featured.desc(), Product.created_at.desc())
    ).unique().all()

    wa_phone = business.whatsapp_number or business.phone
    public_products: list[PublicProductResponse] = []
    for p in products:
        msg = f"Hello {business.name}, I would like to enquire about: {p.name}."
        public_products.append(
            PublicProductResponse(
                id=p.id,
                name=p.name,
                description=p.description,
                price=p.price if show_prices else None,
                original_price=p.original_price if show_prices else None,
                stock_quantity=p.stock_quantity,
                status=p.status,
                is_featured=p.is_featured,
                primary_image_url=p.primary_image_url,
                category_id=p.category_id,
                category_name=p.category.name if p.category else None,
                images=p.images,
                whatsapp_url=build_whatsapp_url(wa_phone, msg),
            )
        )

    featured = [p for p in public_products if p.is_featured][:6]
    response = PublicStorefrontResponse(
        business_id=business.id,
        slug=business.slug,
        name=business.name,
        description=business.description,
        logo_url=business.logo_url,
        category_name_en=business.category.name_en if business.category else None,
        category_name_mr=business.category.name_mr if business.category else None,
        category_name_hi=business.category.name_hi if business.category else None,
        phone=business.phone,
        whatsapp_number=business.whatsapp_number,
        whatsapp_url=build_whatsapp_url(wa_phone, f"Hello {business.name}, I saw your digital storefront on LocalLift."),
        address=business.address if show_address else None,
        city=business.city,
        state=business.state,
        pincode=business.pincode if show_address else None,
        operating_hours=business.operating_hours if show_hours else None,
        social_links=business.social_links,
        is_indexed=business.is_indexed,
        headline=sf.headline if sf else None,
        primary_color=sf.primary_color if sf else "#2455D6",
        show_prices=show_prices,
        show_address=show_address,
        show_hours=show_hours,
        enable_enquiries=enable_enquiries,
        seo_title=sf.seo_title if sf else None,
        seo_description=sf.seo_description if sf else None,
        categories=[ProductCategoryResponse.model_validate(c) for c in categories],
        featured_products=featured,
        products=public_products,
    )
    payload_dict = response.model_dump(mode="json")
    payload_dict["theme"] = sf.theme if sf else "retail"
    payload_dict["about_section"] = sf.about_section if sf else None
    payload_dict["contact_note"] = sf.contact_note if sf else None
    return {"data": payload_dict}


@router.get("/public-sitemap", summary="List public indexable storefront slugs for sitemap.xml")
def get_public_sitemap_slugs(db: Session = Depends(get_db)) -> dict:
    rows = db.execute(
        select(Business.slug, Business.updated_at).where(
            Business.is_public.is_(True),
            Business.is_indexed.is_(True),
            Business.status == "active",
        )
    ).all()
    return {"data": [{"slug": slug, "updated_at": updated_at.isoformat()} for slug, updated_at in rows]}


@router.post("/public/{slug}/events", status_code=status.HTTP_202_ACCEPTED, summary="Record privacy-safe storefront analytics event")
def record_public_event(
    slug: str,
    payload: PublicStorefrontEventRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    enforce_public_rate_limit(request, "event", max_requests=60, window_seconds=60, extra_key=slug.lower())
    business = db.scalars(
        select(Business.id).where(
            Business.slug == slug.strip().lower(),
            Business.is_public.is_(True),
            Business.status == "active",
        )
    ).first()
    if business is None:
        return {"data": {"recorded": False}}

    db.add(
        StorefrontAnalyticsEvent(
            business_id=business,
            product_id=payload.product_id,
            event_type=payload.event_type,
            visitor_hash=_daily_visitor_hash(request),
            event_date=datetime.now(timezone.utc).date(),
        )
    )
    db.commit()
    return {"data": {"recorded": True}}
