import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Product
from app.models.inventory import InventoryMovement, InventorySetting
from app.models.order import Order
from app.services.notifications import create_notification

STOCK_DEDUCTION_STATUSES = {"confirmed", "processing", "ready", "completed"}


def _lock_product(db: Session, business_id: uuid.UUID, product_id: uuid.UUID) -> Product | None:
    stmt = select(Product).where(Product.id == product_id, Product.business_id == business_id)
    bind = db.get_bind()
    if bind is not None and bind.dialect.name == "postgresql":
        stmt = stmt.with_for_update()
    return db.scalars(stmt).first()


def get_or_create_inventory_setting(
    db: Session, business_id: uuid.UUID, product: Product
) -> InventorySetting:
    setting = db.scalars(
        select(InventorySetting).where(
            InventorySetting.business_id == business_id,
            InventorySetting.product_id == product.id,
        )
    ).first()
    if setting is None:
        setting = InventorySetting(
            business_id=business_id,
            product_id=product.id,
            opening_stock=product.stock_quantity,
            reorder_quantity=max(product.low_stock_threshold * 2, 10),
            allow_negative_stock=False,
        )
        db.add(setting)
        db.flush()
    return setting


def _emit_stock_alerts(db: Session, product: Product) -> None:
    if product.stock_quantity <= 0:
        create_notification(
            db,
            business_id=product.business_id,
            category="out_of_stock",
            title=f"Out of stock: {product.name}",
            body=f"{product.name} has reached {product.stock_quantity} units. Please restock when available.",
            entity_type="product",
            entity_id=product.id,
            dedupe_unread=True,
        )
    elif product.stock_quantity <= product.low_stock_threshold:
        create_notification(
            db,
            business_id=product.business_id,
            category="low_stock",
            title=f"Low stock alert: {product.name}",
            body=(
                f"{product.name} has {product.stock_quantity} unit(s) left "
                f"(threshold: {product.low_stock_threshold})."
            ),
            entity_type="product",
            entity_id=product.id,
            dedupe_unread=True,
        )


def adjust_product_stock(
    db: Session,
    *,
    business_id: uuid.UUID,
    product_id: uuid.UUID,
    quantity_change: int,
    movement_type: str,
    reason: str | None = None,
    actor_user_id: uuid.UUID | None = None,
    related_order_id: uuid.UUID | None = None,
    enforce_non_negative: bool = True,
) -> InventoryMovement:
    """Atomically adjust product stock and write an immutable InventoryMovement record."""
    if quantity_change == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "ZERO_QUANTITY_CHANGE", "message": "Quantity change cannot be zero."},
        )

    product = _lock_product(db, business_id, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."},
        )

    setting = get_or_create_inventory_setting(db, business_id, product)
    previous = product.stock_quantity
    new_qty = previous + quantity_change

    if enforce_non_negative and new_qty < 0 and not setting.allow_negative_stock:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INSUFFICIENT_STOCK",
                "message": (
                    f"Insufficient stock for '{product.name}'. "
                    f"Available: {previous}, requested reduction: {abs(quantity_change)}."
                ),
            },
        )

    product.stock_quantity = new_qty
    if new_qty == 0 and product.status == "active":
        product.status = "out_of_stock"
    elif new_qty > 0 and product.status == "out_of_stock":
        product.status = "active"

    movement = InventoryMovement(
        business_id=business_id,
        product_id=product.id,
        actor_user_id=actor_user_id,
        related_order_id=related_order_id,
        movement_type=movement_type,
        previous_quantity=previous,
        quantity_change=quantity_change,
        new_quantity=new_qty,
        reason=reason.strip() if reason else None,
    )
    db.add(movement)
    _emit_stock_alerts(db, product)
    return movement


def apply_order_inventory_transition(
    db: Session,
    *,
    order: Order,
    new_status: str,
    actor_user_id: uuid.UUID | None = None,
) -> None:
    """Safely deduct stock once on confirmation/progress, and restore once on cancellation."""
    if new_status in STOCK_DEDUCTION_STATUSES and not order.stock_deducted:
        for item in order.items:
            if item.product_id is None:
                continue
            adjust_product_stock(
                db,
                business_id=order.business_id,
                product_id=item.product_id,
                quantity_change=-item.quantity,
                movement_type="sale",
                reason=f"Order {order.order_number} moved to {new_status}",
                actor_user_id=actor_user_id,
                related_order_id=order.id,
            )
        order.stock_deducted = True
    elif new_status == "cancelled" and order.stock_deducted and not order.stock_restored:
        for item in order.items:
            if item.product_id is None:
                continue
            adjust_product_stock(
                db,
                business_id=order.business_id,
                product_id=item.product_id,
                quantity_change=item.quantity,
                movement_type="return",
                reason=f"Stock restored after cancelling order {order.order_number}",
                actor_user_id=actor_user_id,
                related_order_id=order.id,
                enforce_non_negative=False,
            )
        order.stock_restored = True
