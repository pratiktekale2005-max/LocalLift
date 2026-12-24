from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hashlib
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.core.rate_limit import enforce_public_rate_limit
from app.models.business import Business, BusinessMember
from app.models.catalog import Product
from app.models.crm import Customer, CustomerConsent, Enquiry
from app.models.order import Order, OrderItem
from app.models.storefront import StorefrontAnalyticsEvent, StorefrontSettings
from app.schemas.crm import (
    EnquiryResponse,
    EnquiryUpdateRequest,
    PublicEnquiryCreateRequest,
)
from app.schemas.order import OrderResponse
from app.services.audit import record_audit_event
from app.services.notifications import create_notification

router = APIRouter(prefix="/enquiries", tags=["Enquiries"])


def _fingerprint(business_id: uuid.UUID, phone: str, message: str) -> str:
    raw = f"{business_id}:{''.join(c for c in phone if c.isdigit())}:{message.strip().lower()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _upsert_customer_from_enquiry(
    db: Session,
    *,
    business_id: uuid.UUID,
    name: str,
    phone: str,
    email: str | None,
    consent_contact: bool,
    consent_marketing: bool,
) -> Customer:
    now = datetime.now(timezone.utc)
    existing = db.scalars(
        select(Customer).where(
            Customer.business_id == business_id,
            Customer.phone == phone,
            Customer.is_anonymised.is_(False),
        )
    ).first()
    if existing is not None:
        existing.last_interaction_at = now
        if email and not existing.email:
            existing.email = email
        customer = existing
    else:
        customer = Customer(
            business_id=business_id,
            name=name,
            phone=phone,
            email=email,
            source="enquiry",
            status="lead",
            last_interaction_at=now,
        )
        db.add(customer)
        db.flush()

    db.add(
        CustomerConsent(
            business_id=business_id,
            customer_id=customer.id,
            purpose="enquiry_response",
            granted=consent_contact,
            source="storefront_form",
            recorded_at=now,
            withdrawn_at=None if consent_contact else now,
        )
    )
    if consent_marketing:
        db.add(
            CustomerConsent(
                business_id=business_id,
                customer_id=customer.id,
                purpose="marketing",
                granted=True,
                source="storefront_form",
                recorded_at=now,
            )
        )
    return customer


@router.post("/public/{slug}", status_code=status.HTTP_201_CREATED, summary="Submit a public storefront enquiry")
def submit_public_enquiry(
    slug: str,
    payload: PublicEnquiryCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    enforce_public_rate_limit(request, "enquiry", max_requests=10, window_seconds=60, extra_key=slug.lower())

    # Honeypot bot trap
    if payload.website and payload.website.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "SPAM_DETECTED", "message": "Enquiry submission could not be accepted."},
        )

    business = db.scalars(
        select(Business).where(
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

    sf_settings = db.scalars(
        select(StorefrontSettings).where(StorefrontSettings.business_id == business.id)
    ).first()
    if sf_settings is not None and not sf_settings.enable_enquiries:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "ENQUIRIES_DISABLED", "message": "This business has temporarily paused online enquiries."},
        )

    product_id = None
    subject = payload.subject.strip() if payload.subject else None
    if payload.product_id is not None:
        product = db.scalars(
            select(Product).where(
                Product.id == payload.product_id,
                Product.business_id == business.id,
                Product.status == "active",
            )
        ).first()
        if product is not None:
            product_id = product.id
            if not subject:
                subject = f"Enquiry: {product.name}"

    fp = _fingerprint(business.id, payload.phone, payload.message)
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    dup = db.scalars(
        select(Enquiry.id).where(
            Enquiry.business_id == business.id,
            Enquiry.submission_fingerprint == fp,
            Enquiry.created_at >= cutoff,
        )
    ).first()
    if dup is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DUPLICATE_ENQUIRY",
                "message": "We already received this enquiry recently. The business will contact you soon.",
            },
        )

    customer = _upsert_customer_from_enquiry(
        db,
        business_id=business.id,
        name=payload.name.strip(),
        phone=payload.phone,
        email=payload.email,
        consent_contact=payload.consent_contact,
        consent_marketing=payload.consent_marketing,
    )
    enquiry = Enquiry(
        business_id=business.id,
        customer_id=customer.id,
        product_id=product_id,
        name=payload.name.strip(),
        phone=payload.phone,
        email=payload.email,
        subject=subject,
        message=payload.message.strip(),
        status="new",
        source="storefront",
        consent_contact=payload.consent_contact,
        consent_marketing=payload.consent_marketing,
        submission_fingerprint=fp,
    )
    db.add(enquiry)
    db.add(
        StorefrontAnalyticsEvent(
            business_id=business.id,
            product_id=product_id,
            event_type="enquiry_submit",
            event_date=datetime.now(timezone.utc).date(),
        )
    )
    create_notification(
        db,
        business_id=business.id,
        category="new_enquiry",
        title=f"New enquiry from {payload.name.strip()}",
        body=payload.message.strip()[:220],
        entity_type="enquiry",
        entity_id=enquiry.id,
    )
    db.commit()
    return {
        "data": {
            "id": str(enquiry.id),
            "status": "received",
            "message": "Your enquiry has been sent to the business.",
        }
    }


@router.get("", summary="List current business enquiries")
def list_enquiries(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [Enquiry.business_id == membership.business_id]
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(Enquiry.name.ilike(like) | Enquiry.phone.ilike(like) | Enquiry.message.ilike(like))
    if status_filter in {"new", "contacted", "converted", "closed"}:
        conditions.append(Enquiry.status == status_filter)

    total = db.scalar(select(func.count(Enquiry.id)).where(*conditions)) or 0
    rows = db.scalars(
        select(Enquiry)
        .where(*conditions)
        .order_by(desc(Enquiry.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "data": [EnquiryResponse.model_validate(r).model_dump(mode="json") for r in rows],
        "meta": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size if total else 0,
        },
    }


@router.patch("/{enquiry_id}", summary="Update enquiry status, notes, or staff assignment")
def update_enquiry(
    enquiry_id: uuid.UUID,
    payload: EnquiryUpdateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(Enquiry).where(
            Enquiry.id == enquiry_id,
            Enquiry.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ENQUIRY_NOT_FOUND", "message": "Enquiry not found."},
        )
    updates = payload.model_dump(exclude_unset=True)
    if "assigned_to_user_id" in updates and updates["assigned_to_user_id"] is not None:
        assignee = db.scalars(
            select(BusinessMember.id).where(
                BusinessMember.business_id == membership.business_id,
                BusinessMember.user_id == updates["assigned_to_user_id"],
                BusinessMember.is_active.is_(True),
            )
        ).first()
        if assignee is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_ASSIGNEE", "message": "Assigned staff member does not belong to this business."},
            )
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(row, field, value)
    db.commit()
    db.refresh(row)
    return {"data": EnquiryResponse.model_validate(row).model_dump(mode="json")}


@router.post("/{enquiry_id}/convert-order", status_code=status.HTTP_201_CREATED, summary="Convert an enquiry into an order")
def convert_enquiry_to_order(
    enquiry_id: uuid.UUID,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    enquiry = db.scalars(
        select(Enquiry).where(
            Enquiry.id == enquiry_id,
            Enquiry.business_id == membership.business_id,
        )
    ).first()
    if enquiry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ENQUIRY_NOT_FOUND", "message": "Enquiry not found."},
        )
    if enquiry.converted_order_id is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "ALREADY_CONVERTED", "message": "This enquiry was already converted to an order."},
        )

    order_count = db.scalar(
        select(func.count(Order.id)).where(Order.business_id == membership.business_id)
    ) or 0
    order_number = f"LL-{order_count + 1001}"

    subtotal = Decimal("0.00")
    order_items: list[OrderItem] = []
    if enquiry.product_id is not None:
        product = db.scalars(
            select(Product).where(
                Product.id == enquiry.product_id,
                Product.business_id == membership.business_id,
            )
        ).first()
        if product is not None:
            price = Decimal(product.price)
            subtotal = price
            order_items.append(
                OrderItem(
                    product_id=product.id,
                    product_name_snapshot=product.name,
                    unit_price_snapshot=price,
                    quantity=1,
                    line_total=price,
                )
            )

    order = Order(
        business_id=membership.business_id,
        customer_id=enquiry.customer_id,
        enquiry_id=enquiry.id,
        order_number=order_number,
        status="pending",
        customer_name=enquiry.name,
        customer_phone=enquiry.phone,
        subtotal=subtotal,
        discount_amount=Decimal("0.00"),
        total_amount=subtotal,
        payment_mode="manual_enquiry_only",
        notes=f"Converted from enquiry: {enquiry.message[:300]}",
    )
    order.items = order_items
    db.add(order)
    db.flush()

    enquiry.status = "converted"
    enquiry.converted_order_id = order.id
    record_audit_event(
        db,
        action="enquiry.converted_to_order",
        entity_type="order",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=order.id,
        metadata={"enquiry_id": str(enquiry.id)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(order)
    return {"data": OrderResponse.model_validate(order).model_dump(mode="json")}
