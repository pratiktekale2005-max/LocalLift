from datetime import datetime, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.catalog import Product
from app.models.crm import Customer, Enquiry
from app.models.order import Order, OrderItem
from app.schemas.order import OrderCreateRequest, OrderResponse, OrderStatusUpdateRequest
from app.services.audit import record_audit_event
from app.services.inventory import apply_order_inventory_transition
from app.services.notifications import create_notification

router = APIRouter(prefix="/orders", tags=["Orders"])


def _load_order(db: Session, business_id: uuid.UUID, order_id: uuid.UUID) -> Order | None:
    return db.scalars(
        select(Order)
        .options(joinedload(Order.items))
        .where(Order.id == order_id, Order.business_id == business_id)
    ).unique().first()


@router.get("", summary="List current business orders")
def list_orders(
    search: str | None = Query(default=None, max_length=120),
    status_filter: str | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [Order.business_id == membership.business_id]
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(
            Order.order_number.ilike(like)
            | Order.customer_name.ilike(like)
            | Order.customer_phone.ilike(like)
        )
    if status_filter in {"pending", "confirmed", "processing", "ready", "completed", "cancelled"}:
        conditions.append(Order.status == status_filter)

    total = db.scalar(select(func.count(Order.id)).where(*conditions)) or 0
    rows = db.scalars(
        select(Order)
        .options(joinedload(Order.items))
        .where(*conditions)
        .order_by(desc(Order.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).unique().all()

    return {
        "data": [OrderResponse.model_validate(r).model_dump(mode="json") for r in rows],
        "meta": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size if total else 0,
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create an order with backend-calculated totals")
def create_order(
    payload: OrderCreateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    customer_id = None
    if payload.customer_id is not None:
        cust = db.scalars(
            select(Customer).where(
                Customer.id == payload.customer_id,
                Customer.business_id == membership.business_id,
            )
        ).first()
        if cust is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "CUSTOMER_NOT_FOUND", "message": "Selected customer not found."},
            )
        cust.last_interaction_at = datetime.now(timezone.utc)
        customer_id = cust.id

    enquiry = None
    if payload.enquiry_id is not None:
        enquiry = db.scalars(
            select(Enquiry).where(
                Enquiry.id == payload.enquiry_id,
                Enquiry.business_id == membership.business_id,
            )
        ).first()
        if enquiry is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "ENQUIRY_NOT_FOUND", "message": "Selected enquiry not found."},
            )

    subtotal = Decimal("0.00")
    order_items: list[OrderItem] = []

    for item in payload.items:
        product = db.scalars(
            select(Product).where(
                Product.id == item.product_id,
                Product.business_id == membership.business_id,
            )
        ).first()
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PRODUCT_NOT_FOUND", "message": "One or more selected products were not found."},
            )
        if product.status == "draft":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "PRODUCT_UNAVAILABLE",
                    "message": f"Product '{product.name}' is currently a draft and cannot be ordered.",
                },
            )
        if product.status == "out_of_stock":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "code": "PRODUCT_OUT_OF_STOCK",
                    "message": f"Product '{product.name}' is marked out of stock.",
                },
            )

        # Always compute price & line total strictly from the database product row
        unit_price = Decimal(product.price)
        line_total = (unit_price * item.quantity).quantize(Decimal("0.01"))
        subtotal += line_total
        order_items.append(
            OrderItem(
                product_id=product.id,
                product_name_snapshot=product.name,
                unit_price_snapshot=unit_price,
                quantity=item.quantity,
                line_total=line_total,
            )
        )

    discount = Decimal(payload.discount_amount).quantize(Decimal("0.01"))
    if discount > subtotal:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_DISCOUNT", "message": "Discount cannot exceed order subtotal."},
        )
    total = (subtotal - discount).quantize(Decimal("0.01"))

    order_count = db.scalar(
        select(func.count(Order.id)).where(Order.business_id == membership.business_id)
    ) or 0
    order_number = f"LL-{order_count + 1001}"

    order = Order(
        business_id=membership.business_id,
        customer_id=customer_id,
        enquiry_id=enquiry.id if enquiry else None,
        order_number=order_number,
        status="pending",
        customer_name=payload.customer_name.strip(),
        customer_phone=payload.customer_phone,
        customer_address=payload.customer_address.strip() if payload.customer_address else None,
        subtotal=subtotal,
        discount_amount=discount,
        total_amount=total,
        payment_mode="manual_enquiry_only",
        notes=payload.notes.strip() if payload.notes else None,
    )
    order.items = order_items
    db.add(order)
    db.flush()

    if enquiry is not None:
        enquiry.status = "converted"
        enquiry.converted_order_id = order.id

    create_notification(
        db,
        business_id=membership.business_id,
        category="new_order",
        title=f"New order: {order.order_number}",
        body=f"Order created for {order.customer_name} (₹{order.total_amount}).",
        entity_type="order",
        entity_id=order.id,
    )
    record_audit_event(
        db,
        action="order.created",
        entity_type="order",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=order.id,
        metadata={"order_number": order.order_number, "total": str(order.total_amount)},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    created = _load_order(db, membership.business_id, order.id)
    assert created is not None
    return {"data": OrderResponse.model_validate(created).model_dump(mode="json")}


@router.get("/{order_id}", summary="Get single order details")
def get_order(
    order_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    order = _load_order(db, membership.business_id, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": "Order not found."},
        )
    return {"data": OrderResponse.model_validate(order).model_dump(mode="json")}


@router.patch("/{order_id}/status", summary="Update order status")
def update_order_status(
    order_id: uuid.UUID,
    payload: OrderStatusUpdateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    order = _load_order(db, membership.business_id, order_id)
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "ORDER_NOT_FOUND", "message": "Order not found."},
        )
    previous_status = order.status
    apply_order_inventory_transition(
        db,
        order=order,
        new_status=payload.status,
        actor_user_id=membership.user_id,
    )
    order.status = payload.status
    if payload.notes is not None:
        order.notes = payload.notes.strip() or None
    if previous_status != payload.status:
        create_notification(
            db,
            business_id=membership.business_id,
            category="order_status",
            title=f"Order {order.order_number} updated",
            body=f"Status changed from {previous_status} to {payload.status}.",
            entity_type="order",
            entity_id=order.id,
        )
    record_audit_event(
        db,
        action="order.status_updated",
        entity_type="order",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=order.id,
        metadata={"from": previous_status, "to": payload.status},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    updated = _load_order(db, membership.business_id, order.id)
    assert updated is not None
    return {"data": OrderResponse.model_validate(updated).model_dump(mode="json")}
