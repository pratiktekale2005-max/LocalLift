from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import (
    get_current_membership,
    get_current_user,
    require_business_owner,
    verify_csrf,
)
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.business import Business, BusinessCategory, BusinessMember
from app.models.user import User
from app.schemas.business import (
    BusinessCreateRequest,
    BusinessResponse,
    BusinessUpdateRequest,
    PublicBusinessResponse,
)
from app.services.audit import record_audit_event
from app.services.storage import save_business_logo
from app.utils.slug import slugify

router = APIRouter(prefix="/businesses", tags=["Businesses"])


def _serialize_business(business: Business, role: str | None = None) -> dict:
    data = BusinessResponse.model_validate(business)
    data.member_role = role
    return data.model_dump(mode="json")


def _generate_unique_slug(db: Session, base_slug: str) -> str:
    candidate = base_slug
    suffix = 2
    while db.scalars(select(Business.id).where(Business.slug == candidate)).first() is not None:
        candidate = f"{base_slug[:84]}-{suffix}"
        suffix += 1
    return candidate


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a new business profile")
def create_business(
    payload: BusinessCreateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    category = db.scalars(
        select(BusinessCategory).where(
            BusinessCategory.id == payload.category_id,
            BusinessCategory.is_active.is_(True),
        )
    ).first()
    if category is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_CATEGORY", "message": "Selected business category does not exist."},
        )

    if payload.slug:
        existing_slug = db.scalars(select(Business.id).where(Business.slug == payload.slug)).first()
        if existing_slug is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "SLUG_TAKEN", "message": "This storefront URL is already taken."},
            )
        slug = payload.slug
    else:
        slug = _generate_unique_slug(db, slugify(payload.name))

    business = Business(
        category_id=category.id,
        name=payload.name,
        slug=slug,
        description=payload.description.strip() if payload.description else None,
        phone=payload.phone.strip() if payload.phone else None,
        whatsapp_number=payload.whatsapp_number.strip() if payload.whatsapp_number else None,
        email=payload.email,
        address=payload.address.strip() if payload.address else None,
        city=payload.city.strip() if payload.city else None,
        state=payload.state.strip() if payload.state else "Maharashtra",
        pincode=payload.pincode.strip() if payload.pincode else None,
        is_public=True,
        is_indexed=True,
        status="active",
    )
    db.add(business)
    db.flush()

    membership = BusinessMember(
        business_id=business.id,
        user_id=current_user.id,
        role="owner",
        is_active=True,
    )
    db.add(membership)
    record_audit_event(
        db,
        action="business.created",
        entity_type="business",
        actor_user_id=current_user.id,
        business_id=business.id,
        entity_id=business.id,
        metadata={"slug": business.slug},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    created = db.scalars(
        select(Business).options(joinedload(Business.category)).where(Business.id == business.id)
    ).one()
    return {"data": _serialize_business(created, role="owner")}


@router.get("/current", summary="View the current user's active business profile")
def get_current_business(
    membership: BusinessMember = Depends(get_current_membership),
) -> dict:
    return {"data": _serialize_business(membership.business, role=membership.role)}


@router.patch("/current", summary="Update the current business profile (Owner only)")
def update_current_business(
    payload: BusinessUpdateRequest,
    request: Request,
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    business = db.get(Business, membership.business_id)
    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BUSINESS_NOT_FOUND", "message": "Business not found."},
        )

    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates and updates["category_id"] is not None:
        category = db.scalars(
            select(BusinessCategory).where(
                BusinessCategory.id == updates["category_id"],
                BusinessCategory.is_active.is_(True),
            )
        ).first()
        if category is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_CATEGORY", "message": "Selected business category does not exist."},
            )

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(business, field, value)

    record_audit_event(
        db,
        action="business.updated",
        entity_type="business",
        actor_user_id=membership.user_id,
        business_id=business.id,
        entity_id=business.id,
        metadata={"fields": sorted(updates.keys())},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()

    updated = db.scalars(
        select(Business).options(joinedload(Business.category)).where(Business.id == business.id)
    ).one()
    return {"data": _serialize_business(updated, role=membership.role)}


@router.post("/current/logo", summary="Upload or replace the business logo (Owner only)")
async def upload_business_logo(
    request: Request,
    file: UploadFile = File(...),
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    logo_url = await save_business_logo(
        file=file,
        business_id=membership.business_id,
        settings=settings,
    )
    business = db.get(Business, membership.business_id)
    if business is not None:
        business.logo_url = logo_url
        record_audit_event(
            db,
            action="business.logo_uploaded",
            entity_type="business",
            actor_user_id=membership.user_id,
            business_id=business.id,
            entity_id=business.id,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
    return {"data": {"logo_url": logo_url}}


@router.get("/logos/{business_id}/{filename}", summary="Serve a validated local business logo")
def serve_business_logo(
    business_id: uuid.UUID,
    filename: str,
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    safe_name = Path(filename).name
    if safe_name != filename or ".." in filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename.")
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    file_path = (upload_root / "logos" / str(business_id) / safe_name).resolve()
    if not str(file_path).startswith(str(upload_root)) or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Logo not found.")
    return FileResponse(file_path)


@router.get("/public/{slug}", summary="Fetch public-safe business storefront summary")
def get_public_business(slug: str, db: Session = Depends(get_db)) -> dict:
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
    return {"data": PublicBusinessResponse.model_validate(business).model_dump(mode="json")}


@router.get("/current/members", summary="List members of the current business (Owner only)")
def list_business_members(
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(BusinessMember)
        .options(joinedload(BusinessMember.user))
        .where(BusinessMember.business_id == membership.business_id)
        .order_by(BusinessMember.created_at.asc())
    ).all()
    return {
        "data": [
            {
                "id": str(m.id),
                "user_id": str(m.user_id),
                "full_name": m.user.full_name,
                "email": m.user.email,
                "role": m.role,
                "is_active": m.is_active,
            }
            for m in rows
        ]
    }


@router.get("/{business_id}", summary="Get a specific business (enforces tenant isolation)")
def get_business_by_id(
    business_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    stmt = (
        select(BusinessMember)
        .options(joinedload(BusinessMember.business).joinedload(Business.category))
        .where(
            BusinessMember.business_id == business_id,
            BusinessMember.user_id == current_user.id,
            BusinessMember.is_active.is_(True),
        )
    )
    membership = db.scalars(stmt).first()
    if membership is None and current_user.platform_role != "super_admin":
        # Return 404 to prevent tenant enumeration
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BUSINESS_NOT_FOUND", "message": "Business not found."},
        )
    if membership is not None:
        return {"data": _serialize_business(membership.business, role=membership.role)}
    business = db.scalars(
        select(Business).options(joinedload(Business.category)).where(Business.id == business_id)
    ).first()
    if business is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "BUSINESS_NOT_FOUND", "message": "Business not found."},
        )
    return {"data": _serialize_business(business, role="super_admin")}
