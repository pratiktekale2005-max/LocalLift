from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, verify_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.invoice import Invoice, InvoiceItem, InvoicePayment
from app.models.order import Order
from app.services.audit import record_audit_event
from app.services.email import send_invoice_notification
from app.services.pdf_invoice import generate_invoice_pdf

router = APIRouter(prefix="/invoices", tags=["Invoices"])


class InvoiceItemInput(BaseModel):
    product_id: uuid.UUID | None = None
    description: str = Field(min_length=1, max_length=240)
    quantity: int = Field(gt=0, le=100000)
    unit_price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class InvoiceCreateRequest(BaseModel):
    invoice_number: str | None = Field(default=None, max_length=40)
    status: Literal["draft", "unpaid"] = "unpaid"
    invoice_date: date | None = None
    due_date: date | None = None
    customer_id: uuid.UUID | None = None
    customer_name: str = Field(min_length=2, max_length=160)
    customer_phone: str | None = Field(default=None, max_length=24)
    customer_email: str | None = Field(default=None, max_length=255)
    customer_address: str | None = Field(default=None, max_length=500)
    tax_enabled: bool = False
    tax_label: str | None = Field(default="GST", max_length=40)
    tax_rate_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    payment_method: str | None = Field(default=None, max_length=40)
    notes: str | None = Field(default=None, max_length=2000)
    terms: str | None = Field(default=None, max_length=2000)
    language: Literal["en", "mr", "hi"] = "en"
    items: list[InvoiceItemInput] = Field(min_length=1, max_length=100)


class InvoicePaymentRequest(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: str = Field(default="cash", max_length=40)
    reference: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=255)


class InvoiceFromOrderRequest(BaseModel):
    invoice_number: str | None = Field(default=None, max_length=40)
    due_date: date | None = None
    tax_enabled: bool = False
    tax_label: str | None = Field(default="GST", max_length=40)
    tax_rate_percent: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    notes: str | None = Field(default=None, max_length=2000)


def _compute_totals(
    items: list[InvoiceItemInput],
    discount: Decimal,
    tax_enabled: bool,
    tax_rate: Decimal,
) -> tuple[Decimal, Decimal, Decimal, Decimal, list[InvoiceItem]]:
    subtotal = Decimal("0.00")
    rows: list[InvoiceItem] = []
    for item in items:
        unit = Decimal(item.unit_price).quantize(Decimal("0.01"))
        line_total = (unit * item.quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        rows.append(
            InvoiceItem(
                product_id=item.product_id,
                description=item.description.strip(),
                quantity=item.quantity,
                unit_price=unit,
                line_total=line_total,
            )
        )
    disc = Decimal(discount).quantize(Decimal("0.01"))
    if disc > subtotal:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_DISCOUNT", "message": "Discount cannot exceed invoice subtotal."},
        )
    taxable = subtotal - disc
    tax_amount = (
        (taxable * Decimal(tax_rate) / Decimal("100")).quantize(Decimal("0.01"))
        if tax_enabled and Decimal(tax_rate) > 0
        else Decimal("0.00")
    )
    total = (taxable + tax_amount).quantize(Decimal("0.01"))
    return subtotal, disc, tax_amount, total, rows


def _business_snapshot(membership: BusinessMember) -> dict:
    biz = membership.business
    return {
        "name": biz.name,
        "address": biz.address,
        "city": biz.city,
        "state": biz.state,
        "pincode": biz.pincode,
        "phone": biz.phone,
        "email": biz.email,
        "gstin": biz.gstin,
    }


def _next_invoice_number(db: Session, business_id: uuid.UUID) -> str:
    count = db.scalar(select(func.count(Invoice.id)).where(Invoice.business_id == business_id)) or 0
    candidate = f"INV-{count + 1001}"
    suffix = count + 1002
    while (
        db.scalars(
            select(Invoice.id).where(
                Invoice.business_id == business_id,
                Invoice.invoice_number == candidate,
            )
        ).first()
        is not None
    ):
        candidate = f"INV-{suffix}"
        suffix += 1
    return candidate


def _serialize_invoice(inv: Invoice) -> dict:
    amount_due = max(Decimal("0.00"), Decimal(inv.total_amount) - Decimal(inv.amount_paid))
    return {
        "id": str(inv.id),
        "invoice_number": inv.invoice_number,
        "order_id": str(inv.order_id) if inv.order_id else None,
        "customer_id": str(inv.customer_id) if inv.customer_id else None,
        "status": inv.status,
        "invoice_date": inv.invoice_date.isoformat(),
        "due_date": inv.due_date.isoformat() if inv.due_date else None,
        "customer_name": inv.customer_name,
        "customer_phone": inv.customer_phone,
        "customer_email": inv.customer_email,
        "customer_address": inv.customer_address,
        "tax_enabled": inv.tax_enabled,
        "tax_label": inv.tax_label,
        "tax_rate_percent": str(inv.tax_rate_percent),
        "subtotal": str(inv.subtotal),
        "discount_amount": str(inv.discount_amount),
        "tax_amount": str(inv.tax_amount),
        "total_amount": str(inv.total_amount),
        "amount_paid": str(inv.amount_paid),
        "amount_due": str(amount_due.quantize(Decimal("0.01"))),
        "payment_method": inv.payment_method,
        "notes": inv.notes,
        "terms": inv.terms,
        "language": inv.language,
        "business_snapshot": inv.business_snapshot,
        "items": [
            {
                "id": str(i.id),
                "description": i.description,
                "quantity": i.quantity,
                "unit_price": str(i.unit_price),
                "line_total": str(i.line_total),
            }
            for i in inv.items
        ],
        "payments": [
            {
                "id": str(p.id),
                "amount": str(p.amount),
                "method": p.method,
                "reference": p.reference,
                "notes": p.notes,
                "paid_at": p.paid_at.isoformat(),
            }
            for p in inv.payments
        ],
    }


def _load_invoice(db: Session, business_id: uuid.UUID, invoice_id: uuid.UUID) -> Invoice | None:
    return db.scalars(
        select(Invoice)
        .options(joinedload(Invoice.items), joinedload(Invoice.payments))
        .where(Invoice.id == invoice_id, Invoice.business_id == business_id)
    ).unique().first()


@router.get("/summary", summary="Get invoice KPI summary")
def get_invoice_summary(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(select(Invoice).where(Invoice.business_id == membership.business_id)).all()
    today = datetime.now(timezone.utc).date()
    paid = 0
    unpaid = 0
    overdue = 0
    total_invoiced = Decimal("0.00")
    total_received = Decimal("0.00")
    for inv in rows:
        if inv.status == "cancelled":
            continue
        total_invoiced += Decimal(inv.total_amount)
        total_received += Decimal(inv.amount_paid)
        if inv.status == "paid":
            paid += 1
        elif inv.status in {"unpaid", "partially_paid", "overdue"}:
            unpaid += 1
            if inv.due_date and inv.due_date < today and Decimal(inv.amount_paid) < Decimal(inv.total_amount):
                overdue += 1
    outstanding = max(Decimal("0.00"), total_invoiced - total_received)
    return {
        "data": {
            "total_invoices": len(rows),
            "paid_invoices": paid,
            "unpaid_invoices": unpaid,
            "overdue_invoices": overdue,
            "total_invoiced": str(total_invoiced.quantize(Decimal("0.01"))),
            "total_received": str(total_received.quantize(Decimal("0.01"))),
            "outstanding_amount": str(outstanding.quantize(Decimal("0.01"))),
        }
    }


@router.get("", summary="List business invoices with search & status filter")
def list_invoices(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status"),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [Invoice.business_id == membership.business_id]
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(Invoice.invoice_number.ilike(like) | Invoice.customer_name.ilike(like))
    if status_filter in {"draft", "unpaid", "partially_paid", "paid", "overdue", "cancelled"}:
        conditions.append(Invoice.status == status_filter)
    rows = db.scalars(
        select(Invoice)
        .options(joinedload(Invoice.items), joinedload(Invoice.payments))
        .where(*conditions)
        .order_by(desc(Invoice.created_at))
        .limit(100)
    ).unique().all()
    return {"data": [_serialize_invoice(r) for r in rows]}


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a business invoice manually")
def create_invoice(
    payload: InvoiceCreateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    inv_no = (payload.invoice_number or "").strip() or _next_invoice_number(db, membership.business_id)
    dup = db.scalars(
        select(Invoice.id).where(
            Invoice.business_id == membership.business_id,
            Invoice.invoice_number == inv_no,
        )
    ).first()
    if dup is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DUPLICATE_INVOICE_NUMBER", "message": f"Invoice number '{inv_no}' already exists."},
        )

    subtotal, disc, tax_amount, total, item_rows = _compute_totals(
        payload.items, payload.discount_amount, payload.tax_enabled, payload.tax_rate_percent
    )
    inv = Invoice(
        business_id=membership.business_id,
        customer_id=payload.customer_id,
        invoice_number=inv_no,
        status=payload.status,
        invoice_date=payload.invoice_date or datetime.now(timezone.utc).date(),
        due_date=payload.due_date,
        business_snapshot=_business_snapshot(membership),
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone,
        customer_email=payload.customer_email,
        customer_address=payload.customer_address,
        tax_enabled=payload.tax_enabled,
        tax_label=payload.tax_label if payload.tax_enabled else None,
        tax_rate_percent=payload.tax_rate_percent if payload.tax_enabled else Decimal("0.00"),
        subtotal=subtotal,
        discount_amount=disc,
        tax_amount=tax_amount,
        total_amount=total,
        amount_paid=Decimal("0.00"),
        payment_method=payload.payment_method,
        notes=payload.notes,
        terms=payload.terms,
        language=payload.language,
    )
    inv.items = item_rows
    db.add(inv)
    db.flush()
    record_audit_event(
        db,
        action="invoice.created",
        entity_type="invoice",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=inv.id,
        metadata={"invoice_number": inv.invoice_number, "total": str(inv.total_amount)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    created = _load_invoice(db, membership.business_id, inv.id)
    assert created is not None
    send_invoice_notification(to_email=created.customer_email, event="created", invoice_number=created.invoice_number, settings=settings)
    return {"data": _serialize_invoice(created)}


@router.post("/from-order/{order_id}", status_code=status.HTTP_201_CREATED, summary="Generate an invoice from an existing order")
def create_invoice_from_order(
    order_id: uuid.UUID,
    payload: InvoiceFromOrderRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    order = db.scalars(
        select(Order)
        .options(joinedload(Order.items))
        .where(Order.id == order_id, Order.business_id == membership.business_id)
    ).unique().first()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "ORDER_NOT_FOUND", "message": "Order not found."})

    items = [
        InvoiceItemInput(
            product_id=it.product_id,
            description=it.product_name_snapshot,
            quantity=it.quantity,
            unit_price=it.unit_price_snapshot,
        )
        for it in order.items
    ]
    if not items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"code": "EMPTY_ORDER", "message": "Order has no line items."})

    inv_no = (payload.invoice_number or "").strip() or _next_invoice_number(db, membership.business_id)
    subtotal, disc, tax_amount, total, item_rows = _compute_totals(
        items, order.discount_amount, payload.tax_enabled, payload.tax_rate_percent
    )
    inv = Invoice(
        business_id=membership.business_id,
        order_id=order.id,
        customer_id=order.customer_id,
        invoice_number=inv_no,
        status="unpaid",
        invoice_date=datetime.now(timezone.utc).date(),
        due_date=payload.due_date,
        business_snapshot=_business_snapshot(membership),
        customer_name=order.customer_name,
        customer_phone=order.customer_phone,
        customer_address=order.customer_address,
        tax_enabled=payload.tax_enabled,
        tax_label=payload.tax_label if payload.tax_enabled else None,
        tax_rate_percent=payload.tax_rate_percent if payload.tax_enabled else Decimal("0.00"),
        subtotal=subtotal,
        discount_amount=disc,
        tax_amount=tax_amount,
        total_amount=total,
        amount_paid=Decimal("0.00"),
        notes=payload.notes or f"Generated from order {order.order_number}",
    )
    inv.items = item_rows
    db.add(inv)
    db.commit()
    created = _load_invoice(db, membership.business_id, inv.id)
    assert created is not None
    return {"data": _serialize_invoice(created)}


@router.get("/{invoice_id}", summary="View single invoice")
def get_invoice(
    invoice_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    inv = _load_invoice(db, membership.business_id, invoice_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "INVOICE_NOT_FOUND", "message": "Invoice not found."})
    return {"data": _serialize_invoice(inv)}


@router.get("/{invoice_id}/pdf", summary="Download PDF invoice")
def download_invoice_pdf(
    invoice_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> Response:
    inv = _load_invoice(db, membership.business_id, invoice_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "INVOICE_NOT_FOUND", "message": "Invoice not found."})
    pdf_bytes = generate_invoice_pdf(inv)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'},
    )


@router.post("/{invoice_id}/payments", status_code=status.HTTP_201_CREATED, summary="Record full or partial payment")
def record_payment(
    invoice_id: uuid.UUID,
    payload: InvoicePaymentRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    inv = _load_invoice(db, membership.business_id, invoice_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "INVOICE_NOT_FOUND", "message": "Invoice not found."})
    if inv.status == "cancelled":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"code": "INVOICE_CANCELLED", "message": "Cannot record payment on a cancelled invoice."})

    amount = Decimal(payload.amount).quantize(Decimal("0.01"))
    new_paid = (Decimal(inv.amount_paid) + amount).quantize(Decimal("0.01"))
    if new_paid > Decimal(inv.total_amount):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "OVERPAYMENT", "message": "Payment exceeds remaining invoice balance."},
        )
    db.add(
        InvoicePayment(
            business_id=membership.business_id,
            invoice_id=inv.id,
            recorded_by_user_id=membership.user_id,
            amount=amount,
            method=payload.method,
            reference=payload.reference,
            notes=payload.notes,
        )
    )
    inv.amount_paid = new_paid
    inv.payment_method = payload.method
    inv.status = "paid" if new_paid >= Decimal(inv.total_amount) else "partially_paid"
    db.commit()
    updated = _load_invoice(db, membership.business_id, inv.id)
    assert updated is not None
    send_invoice_notification(to_email=updated.customer_email, event="payment_recorded", invoice_number=updated.invoice_number, settings=settings)
    return {"data": _serialize_invoice(updated)}


@router.post("/{invoice_id}/cancel", summary="Cancel an invoice with audit history")
def cancel_invoice(
    invoice_id: uuid.UUID,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    inv = _load_invoice(db, membership.business_id, invoice_id)
    if inv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "INVOICE_NOT_FOUND", "message": "Invoice not found."})
    inv.status = "cancelled"
    record_audit_event(
        db,
        action="invoice.cancelled",
        entity_type="invoice",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=inv.id,
        metadata={"invoice_number": inv.invoice_number},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    updated = _load_invoice(db, membership.business_id, inv.id)
    assert updated is not None
    return {"data": _serialize_invoice(updated)}
