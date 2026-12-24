from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.crm import Customer, CustomerConsent
from app.schemas.crm import (
    CustomerConsentCreateRequest,
    CustomerConsentResponse,
    CustomerCreateRequest,
    CustomerResponse,
    CustomerUpdateRequest,
)
from app.services.audit import record_audit_event

router = APIRouter(prefix="/customers", tags=["Customers (CRM)"])


def _serialize_customer(customer: Customer) -> dict:
    data = CustomerResponse.model_validate(customer)
    latest_marketing = next((c for c in customer.consents if c.purpose == "marketing"), None)
    data.marketing_consent_active = bool(
        latest_marketing and latest_marketing.granted and latest_marketing.withdrawn_at is None
    )
    return data.model_dump(mode="json")


def _load_customer(db: Session, business_id: uuid.UUID, customer_id: uuid.UUID) -> Customer | None:
    return db.scalars(
        select(Customer)
        .options(joinedload(Customer.consents))
        .where(Customer.id == customer_id, Customer.business_id == business_id)
    ).unique().first()


@router.get("", summary="List customers with search, status filter, and pagination")
def list_customers(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [Customer.business_id == membership.business_id]
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(
            Customer.name.ilike(like) | Customer.phone.ilike(like) | Customer.city.ilike(like)
        )
    if status_filter in {"lead", "active", "inactive", "anonymised"}:
        conditions.append(Customer.status == status_filter)

    total = db.scalar(select(func.count(Customer.id)).where(*conditions)) or 0
    rows = db.scalars(
        select(Customer)
        .options(joinedload(Customer.consents))
        .where(*conditions)
        .order_by(desc(Customer.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).unique().all()

    return {
        "data": [_serialize_customer(r) for r in rows],
        "meta": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size if total else 0,
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a customer manually")
def create_customer(
    payload: CustomerCreateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    now = datetime.now(timezone.utc)
    customer = Customer(
        business_id=membership.business_id,
        name=payload.name.strip(),
        phone=payload.phone,
        email=payload.email,
        address=payload.address.strip() if payload.address else None,
        city=payload.city.strip() if payload.city else None,
        source=payload.source,
        status=payload.status,
        notes=payload.notes.strip() if payload.notes else None,
        last_interaction_at=now,
    )
    db.add(customer)
    db.flush()

    db.add(
        CustomerConsent(
            business_id=membership.business_id,
            customer_id=customer.id,
            purpose="marketing",
            granted=payload.consent_marketing,
            source="dashboard",
            note="Recorded during manual customer creation",
            recorded_at=now,
            withdrawn_at=None if payload.consent_marketing else now,
        )
    )
    record_audit_event(
        db,
        action="customer.created",
        entity_type="customer",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=customer.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    created = _load_customer(db, membership.business_id, customer.id)
    assert created is not None
    return {"data": _serialize_customer(created)}


@router.get("/{customer_id}", summary="Get customer details and consent history")
def get_customer(
    customer_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    customer = _load_customer(db, membership.business_id, customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CUSTOMER_NOT_FOUND", "message": "Customer not found."},
        )
    return {"data": _serialize_customer(customer)}


@router.patch("/{customer_id}", summary="Update customer details")
def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    customer = _load_customer(db, membership.business_id, customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CUSTOMER_NOT_FOUND", "message": "Customer not found."},
        )
    if customer.is_anonymised:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "CUSTOMER_ANONYMISED", "message": "Anonymised customer records cannot be edited."},
        )
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(customer, field, value)
    db.commit()
    updated = _load_customer(db, membership.business_id, customer.id)
    assert updated is not None
    return {"data": _serialize_customer(updated)}


@router.post("/{customer_id}/consents", status_code=status.HTTP_201_CREATED, summary="Record or withdraw customer consent (DPDP)")
def record_customer_consent(
    customer_id: uuid.UUID,
    payload: CustomerConsentCreateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    customer = _load_customer(db, membership.business_id, customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CUSTOMER_NOT_FOUND", "message": "Customer not found."},
        )
    now = datetime.now(timezone.utc)
    if not payload.granted:
        for existing in customer.consents:
            if existing.purpose == payload.purpose and existing.granted and existing.withdrawn_at is None:
                existing.withdrawn_at = now

    consent = CustomerConsent(
        business_id=membership.business_id,
        customer_id=customer.id,
        purpose=payload.purpose,
        granted=payload.granted,
        source="dashboard",
        note=payload.note.strip() if payload.note else None,
        recorded_at=now,
        withdrawn_at=None if payload.granted else now,
    )
    db.add(consent)
    record_audit_event(
        db,
        action="customer.consent_recorded",
        entity_type="customer",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=customer.id,
        metadata={"purpose": payload.purpose, "granted": payload.granted},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(consent)
    return {"data": CustomerConsentResponse.model_validate(consent).model_dump(mode="json")}


@router.post("/{customer_id}/anonymise", summary="Anonymise customer PII per DPDP erasure request")
def anonymise_customer(
    customer_id: uuid.UUID,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    customer = _load_customer(db, membership.business_id, customer_id)
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CUSTOMER_NOT_FOUND", "message": "Customer not found."},
        )
    now = datetime.now(timezone.utc)
    customer.name = "Anonymised Customer"
    customer.phone = "0000000000"
    customer.email = None
    customer.address = None
    customer.city = None
    customer.notes = None
    customer.status = "anonymised"
    customer.is_anonymised = True
    for consent in customer.consents:
        if consent.granted and consent.withdrawn_at is None:
            consent.withdrawn_at = now
    record_audit_event(
        db,
        action="customer.anonymised",
        entity_type="customer",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=customer.id,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    refreshed = _load_customer(db, membership.business_id, customer.id)
    assert refreshed is not None
    return {"data": _serialize_customer(refreshed)}
