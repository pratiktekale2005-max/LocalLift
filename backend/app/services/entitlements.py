from datetime import datetime, timedelta, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.models.ai import AIUsageLog
from app.models.billing import BusinessSubscription, SubscriptionAuditLog, SubscriptionPlan
from app.models.catalog import Product
from app.models.business import BusinessMember


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def get_free_plan(db: Session) -> SubscriptionPlan | None:
    return db.scalars(
        select(SubscriptionPlan)
        .options(joinedload(SubscriptionPlan.entitlements))
        .where(SubscriptionPlan.code == "free")
    ).unique().first()


def get_effective_subscription(
    db: Session, business_id: uuid.UUID, settings: Settings | None = None
) -> tuple[BusinessSubscription | None, SubscriptionPlan | None]:
    """Return active subscription + effective plan (evaluating expiry & grace periods cleanly)."""
    sub = db.scalars(
        select(BusinessSubscription)
        .options(joinedload(BusinessSubscription.plan).joinedload(SubscriptionPlan.entitlements))
        .where(BusinessSubscription.business_id == business_id)
    ).unique().first()

    if sub is None:
        free_plan = get_free_plan(db)
        if free_plan is not None:
            sub = BusinessSubscription(
                business_id=business_id,
                plan_id=free_plan.id,
                status="active",
                current_period_start=datetime.now(timezone.utc),
            )
            db.add(sub)
            db.add(
                SubscriptionAuditLog(
                    business_id=business_id,
                    action="subscription.free_assigned",
                    to_plan_code="free",
                )
            )
            db.commit()
            db.refresh(sub)
            return sub, free_plan
        return None, None

    now = datetime.now(timezone.utc)
    grace_days = settings.SUBSCRIPTION_GRACE_DAYS if settings else 5
    period_end = _as_utc(sub.current_period_end)
    grace_end = _as_utc(sub.grace_period_end)

    if sub.plan.code != "free" and period_end is not None and period_end <= now:
        if sub.status in {"active", "trialing"}:
            sub.status = "past_due"
            sub.grace_period_end = period_end + timedelta(days=grace_days)
            db.add(
                SubscriptionAuditLog(
                    business_id=business_id,
                    action="subscription.entered_grace_period",
                    from_plan_code=sub.plan.code,
                    to_plan_code=sub.plan.code,
                )
            )
            db.commit()
            grace_end = _as_utc(sub.grace_period_end)
        if sub.status == "past_due" and grace_end is not None and grace_end <= now:
            free_plan = get_free_plan(db)
            old_code = sub.plan.code
            sub.status = "expired"
            if free_plan is not None:
                sub.plan_id = free_plan.id
            db.add(
                SubscriptionAuditLog(
                    business_id=business_id,
                    action="subscription.expired_to_free",
                    from_plan_code=old_code,
                    to_plan_code="free",
                )
            )
            db.commit()
            return sub, free_plan

    if sub.status in {"expired", "cancelled"} and sub.plan.code != "free":
        free_plan = get_free_plan(db)
        if free_plan is not None:
            return sub, free_plan

    return sub, sub.plan


def build_entitlement_map(plan: SubscriptionPlan | None) -> dict[str, int | bool | None]:
    if plan is None:
        return {}
    out: dict[str, int | bool | None] = {}
    for ent in plan.entitlements:
        out[ent.key] = ent.bool_value if ent.value_type == "bool" else ent.int_value
    return out


def get_usage_snapshot(db: Session, business_id: uuid.UUID) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return {
        "products_count": db.scalar(select(func.count(Product.id)).where(Product.business_id == business_id)) or 0,
        "staff_count": db.scalar(
            select(func.count(BusinessMember.id)).where(
                BusinessMember.business_id == business_id, BusinessMember.is_active.is_(True)
            )
        )
        or 0,
        "ai_requests_this_month": db.scalar(
            select(func.count(AIUsageLog.id)).where(
                AIUsageLog.business_id == business_id,
                AIUsageLog.created_at >= month_start,
                AIUsageLog.status == "success",
            )
        )
        or 0,
    }


def enforce_product_limit(db: Session, business_id: uuid.UUID) -> None:
    _sub, plan = get_effective_subscription(db, business_id)
    if plan is None:
        return
    ents = build_entitlement_map(plan)
    limit = ents.get("max_products")
    if isinstance(limit, int) and limit >= 0:
        current = db.scalar(select(func.count(Product.id)).where(Product.business_id == business_id)) or 0
        if current >= limit:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "PLAN_LIMIT_REACHED",
                    "message": (
                        f"Your {plan.name} plan allows up to {limit} products "
                        f"({current} used). Upgrade your plan to add more products."
                    ),
                },
            )
