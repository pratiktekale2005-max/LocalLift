"""Idempotent seed script for configurable LocalLift experimental subscription plans."""

from decimal import Decimal

from sqlalchemy import select

from app.core.database import get_engine
from app.models.billing import PlanEntitlement, SubscriptionPlan

DEFAULT_PLANS: list[dict] = [
    {
        "code": "free",
        "name": "Free",
        "description": "Pilot starter plan with basic storefront, enquiries, and limited products.",
        "price_monthly_inr": Decimal("0.00"),
        "sort_order": 1,
        "entitlements": [
            ("max_products", "int", 10, None, "Maximum active/draft products (-1 = unlimited)"),
            ("monthly_ai_requests", "int", 10, None, "Monthly AI requests"),
            ("max_staff", "int", 1, None, "Maximum staff/owner accounts"),
            ("inventory_enabled", "bool", None, False, "Access to inventory module"),
            ("advanced_analytics_enabled", "bool", None, False, "Access to advanced analytics"),
            ("ai_marketing_enabled", "bool", None, True, "Access to AI marketing drafts"),
            ("custom_storefront_enabled", "bool", None, False, "Custom storefront branding"),
            ("priority_support", "bool", None, False, "Priority support channel"),
        ],
    },
    {
        "code": "starter",
        "name": "Starter",
        "description": "Growing solo shops needing higher product limits, CRM, orders, and inventory.",
        "price_monthly_inr": Decimal("199.00"),
        "sort_order": 2,
        "entitlements": [
            ("max_products", "int", 50, None, "Maximum active/draft products"),
            ("monthly_ai_requests", "int", 30, None, "Monthly AI requests"),
            ("max_staff", "int", 1, None, "Maximum staff/owner accounts"),
            ("inventory_enabled", "bool", None, True, "Access to inventory module"),
            ("advanced_analytics_enabled", "bool", None, False, "Access to advanced analytics"),
            ("ai_marketing_enabled", "bool", None, True, "Access to AI marketing drafts"),
            ("custom_storefront_enabled", "bool", None, False, "Custom storefront branding"),
            ("priority_support", "bool", None, False, "Priority support channel"),
        ],
    },
    {
        "code": "growth",
        "name": "Growth",
        "description": "Active local brands unlocking AI marketing allowance, inventory, and insights.",
        "price_monthly_inr": Decimal("499.00"),
        "sort_order": 3,
        "entitlements": [
            ("max_products", "int", 250, None, "Maximum active/draft products"),
            ("monthly_ai_requests", "int", 150, None, "Monthly AI requests"),
            ("max_staff", "int", 3, None, "Maximum staff/owner accounts"),
            ("inventory_enabled", "bool", None, True, "Access to inventory module"),
            ("advanced_analytics_enabled", "bool", None, True, "Access to advanced analytics"),
            ("ai_marketing_enabled", "bool", None, True, "Access to AI marketing drafts"),
            ("custom_storefront_enabled", "bool", None, True, "Custom storefront branding"),
            ("priority_support", "bool", None, False, "Priority support channel"),
        ],
    },
    {
        "code": "pro",
        "name": "Pro",
        "description": "Multi-staff SMEs needing unlimited products, higher AI quotas, and priority support.",
        "price_monthly_inr": Decimal("999.00"),
        "sort_order": 4,
        "entitlements": [
            ("max_products", "int", -1, None, "Unlimited products"),
            ("monthly_ai_requests", "int", 500, None, "Monthly AI requests"),
            ("max_staff", "int", 10, None, "Maximum staff/owner accounts"),
            ("inventory_enabled", "bool", None, True, "Access to inventory module"),
            ("advanced_analytics_enabled", "bool", None, True, "Access to advanced analytics"),
            ("ai_marketing_enabled", "bool", None, True, "Access to AI marketing drafts"),
            ("custom_storefront_enabled", "bool", None, True, "Custom storefront branding"),
            ("priority_support", "bool", None, True, "Priority support channel"),
        ],
    },
]


def seed_subscription_plans(db) -> int:
    added = 0
    for item in DEFAULT_PLANS:
        plan = db.scalars(
            select(SubscriptionPlan).where(SubscriptionPlan.code == item["code"])
        ).first()
        if plan is None:
            plan = SubscriptionPlan(
                code=item["code"],
                name=item["name"],
                description=item["description"],
                price_monthly_inr=item["price_monthly_inr"],
                sort_order=item["sort_order"],
                is_active=True,
            )
            db.add(plan)
            db.flush()
            added += 1

        for key, val_type, int_val, bool_val, desc in item["entitlements"]:
            ent = db.scalars(
                select(PlanEntitlement).where(
                    PlanEntitlement.plan_id == plan.id,
                    PlanEntitlement.key == key,
                )
            ).first()
            if ent is None:
                db.add(
                    PlanEntitlement(
                        plan_id=plan.id,
                        key=key,
                        value_type=val_type,
                        int_value=int_val,
                        bool_value=bool_val,
                        description=desc,
                    )
                )
    db.commit()
    return added


def main() -> None:
    from sqlalchemy.orm import Session

    engine = get_engine()
    if engine is None:
        raise SystemExit("DATABASE_URL is not configured in backend/.env.")
    with Session(engine) as session:
        count = seed_subscription_plans(session)
        print(f"Seeded subscription plans ({count} newly created).")


if __name__ == "__main__":
    main()
