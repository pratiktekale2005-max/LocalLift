from datetime import datetime, timedelta, timezone
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_business_owner, verify_csrf
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.catalog import Product
from app.models.inventory import InventoryMovement, InventorySetting
from app.models.order import Order, OrderItem
from app.services.inventory import adjust_product_stock, get_or_create_inventory_setting

router = APIRouter(prefix="/inventory", tags=["Inventory"])


class StockAdjustmentRequest(BaseModel):
    product_id: uuid.UUID
    quantity_change: int = Field(ge=-100000, le=100000)
    movement_type: Literal[
        "initial_stock", "purchase", "sale", "return", "damage", "manual_adjustment"
    ]
    reason: str | None = Field(default=None, max_length=500)


class InventorySettingUpdateRequest(BaseModel):
    low_stock_threshold: int | None = Field(default=None, ge=0, le=100000)
    opening_stock: int | None = Field(default=None, ge=0, le=1000000)
    reorder_quantity: int | None = Field(default=None, ge=0, le=1000000)
    allow_negative_stock: bool | None = None
    supplier_name: str | None = Field(default=None, max_length=160)
    supplier_phone: str | None = Field(default=None, max_length=24)


@router.get("", summary="List inventory items with threshold status and settings")
def list_inventory(
    search: str | None = Query(default=None, max_length=120),
    alert_filter: str | None = Query(default=None, alias="alert"),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [Product.business_id == membership.business_id]
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(Product.name.ilike(like) | Product.sku.ilike(like))
    products = db.scalars(select(Product).where(*conditions).order_by(Product.stock_quantity.asc())).all()
    settings_rows = db.scalars(
        select(InventorySetting).where(InventorySetting.business_id == membership.business_id)
    ).all()
    settings_map = {s.product_id: s for s in settings_rows}

    items = []
    low_count = 0
    out_count = 0
    for p in products:
        if p.stock_quantity <= 0:
            state = "out_of_stock"
            out_count += 1
        elif p.stock_quantity <= p.low_stock_threshold:
            state = "low_stock"
            low_count += 1
        else:
            state = "healthy"
        if alert_filter in {"low_stock", "out_of_stock", "healthy"} and state != alert_filter:
            continue
        setting = settings_map.get(p.id)
        items.append(
            {
                "product_id": str(p.id),
                "name": p.name,
                "sku": p.sku,
                "status": p.status,
                "stock_quantity": p.stock_quantity,
                "low_stock_threshold": p.low_stock_threshold,
                "stock_state": state,
                "opening_stock": setting.opening_stock if setting else p.stock_quantity,
                "reorder_quantity": setting.reorder_quantity if setting else max(p.low_stock_threshold * 2, 10),
                "allow_negative_stock": setting.allow_negative_stock if setting else False,
                "supplier_name": setting.supplier_name if setting else None,
                "supplier_phone": setting.supplier_phone if setting else None,
            }
        )

    return {
        "data": items,
        "meta": {
            "total_products": len(products),
            "low_stock_count": low_count,
            "out_of_stock_count": out_count,
        },
    }


@router.post("/adjust", status_code=status.HTTP_201_CREATED, summary="Adjust product stock and record movement")
def adjust_stock(
    payload: StockAdjustmentRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    movement = adjust_product_stock(
        db,
        business_id=membership.business_id,
        product_id=payload.product_id,
        quantity_change=payload.quantity_change,
        movement_type=payload.movement_type,
        reason=payload.reason,
        actor_user_id=membership.user_id,
    )
    db.commit()
    db.refresh(movement)
    return {
        "data": {
            "id": str(movement.id),
            "product_id": str(movement.product_id),
            "movement_type": movement.movement_type,
            "previous_quantity": movement.previous_quantity,
            "quantity_change": movement.quantity_change,
            "new_quantity": movement.new_quantity,
            "reason": movement.reason,
            "created_at": movement.created_at.isoformat(),
        }
    }


@router.patch("/settings/{product_id}", summary="Update product inventory settings (Owner only)")
def update_inventory_settings(
    product_id: uuid.UUID,
    payload: InventorySettingUpdateRequest,
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    product = db.scalars(
        select(Product).where(
            Product.id == product_id, Product.business_id == membership.business_id
        )
    ).first()
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."},
        )
    setting = get_or_create_inventory_setting(db, membership.business_id, product)
    updates = payload.model_dump(exclude_unset=True)
    if "low_stock_threshold" in updates and updates["low_stock_threshold"] is not None:
        product.low_stock_threshold = updates.pop("low_stock_threshold")
    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(setting, field, value)
    db.commit()
    db.refresh(setting)
    return {
        "data": {
            "product_id": str(product.id),
            "low_stock_threshold": product.low_stock_threshold,
            "opening_stock": setting.opening_stock,
            "reorder_quantity": setting.reorder_quantity,
            "allow_negative_stock": setting.allow_negative_stock,
            "supplier_name": setting.supplier_name,
            "supplier_phone": setting.supplier_phone,
        }
    }


@router.get("/movements", summary="List stock movement history")
def list_movements(
    product_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [InventoryMovement.business_id == membership.business_id]
    if product_id:
        conditions.append(InventoryMovement.product_id == product_id)
    rows = db.execute(
        select(InventoryMovement, Product.name)
        .join(Product, Product.id == InventoryMovement.product_id)
        .where(*conditions)
        .order_by(desc(InventoryMovement.created_at))
        .limit(limit)
    ).all()
    return {
        "data": [
            {
                "id": str(m.id),
                "product_id": str(m.product_id),
                "product_name": pname,
                "movement_type": m.movement_type,
                "previous_quantity": m.previous_quantity,
                "quantity_change": m.quantity_change,
                "new_quantity": m.new_quantity,
                "reason": m.reason,
                "related_order_id": str(m.related_order_id) if m.related_order_id else None,
                "created_at": m.created_at.isoformat(),
            }
            for m, pname in rows
        ]
    }


@router.get("/forecast", summary="Transparent statistical stock demand forecast")
def get_stock_forecast(
    days: int = Query(default=30, ge=7, le=180),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    now = datetime.now(timezone.utc)
    start = now - timedelta(days=days)
    products = db.scalars(
        select(Product).where(Product.business_id == membership.business_id).order_by(Product.name.asc())
    ).all()

    sold_rows = db.execute(
        select(OrderItem.product_id, func.coalesce(func.sum(OrderItem.quantity), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            Order.business_id == membership.business_id,
            Order.status != "cancelled",
            Order.created_at >= start,
            OrderItem.product_id.is_not(None),
        )
        .group_by(OrderItem.product_id)
    ).all()
    sold_map = {pid: int(qty) for pid, qty in sold_rows}

    forecasts = []
    for p in products:
        sold_qty = sold_map.get(p.id, 0)
        avg_daily = round(sold_qty / days, 2)
        if sold_qty == 0:
            velocity = "insufficient_data"
            days_left = None
            suggested_reorder = max(p.low_stock_threshold - p.stock_quantity, 0) if p.stock_quantity < p.low_stock_threshold else 0
            note = f"No non-cancelled orders recorded in the last {days} days."
            confidence = "low"
        else:
            days_left = round(p.stock_quantity / avg_daily, 1) if avg_daily > 0 else None
            velocity = "fast_moving" if avg_daily >= 1 else "steady" if avg_daily >= 0.2 else "slow_moving"
            target_30d = int(round(avg_daily * 30))
            suggested_reorder = max(target_30d - p.stock_quantity, 0)
            confidence = "medium" if sold_qty >= 10 else "low"
            note = f"Estimate based on {sold_qty} units ordered over {days} days ({avg_daily}/day moving average)."

        forecasts.append(
            {
                "product_id": str(p.id),
                "name": p.name,
                "current_stock": p.stock_quantity,
                "units_sold_period": sold_qty,
                "avg_daily_demand": avg_daily,
                "estimated_days_of_stock": days_left,
                "suggested_reorder_qty": suggested_reorder,
                "velocity": velocity,
                "confidence": confidence,
                "explanation": note,
            }
        )

    return {
        "data": forecasts,
        "meta": {
            "historical_days": days,
            "method": "Simple moving average of non-cancelled order quantities",
            "disclaimer": "Estimates only — not guaranteed future demand. LocalLift never places automatic reorders.",
        },
    }
