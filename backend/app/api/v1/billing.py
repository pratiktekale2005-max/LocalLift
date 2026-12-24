from datetime import datetime, timedelta, timezone
from decimal import Decimal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, require_business_owner, verify_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.billing import (
    BillingHistory,
    BusinessSubscription,
    PaymentTransaction,
    PaymentWebhookEvent,
    SubscriptionAuditLog,
    SubscriptionPlan,
)
from app.models.business import BusinessMember
from app.services.email import send_subscription_notification
from app.services.entitlements import (
    build_entitlement_map,
    get_effective_subscription,
    get_free_plan,
    get_usage_snapshot,
)
from app.services.payments import get_payment_provider

router = APIRouter(prefix="/billing", tags=["Subscriptions & Billing"])


class CheckoutRequest(BaseModel):
    plan_code: str = Field(min_length=2, max_length=40)


class VerifyPaymentRequest(BaseModel):
    provider_order_id: str = Field(min_length=3, max_length=120)
    provider_payment_id: str = Field(min_length=3, max_length=120)
    signature: str = Field(min_length=8, max_length=256)


def _activate_paid_subscription(
    db: Session,
    *,
    tx: PaymentTransaction,
    settings: Settings,
    actor_user_id: uuid.UUID | None = None,
) -> BusinessSubscription:
    now = datetime.now(timezone.utc)
    plan = db.get(SubscriptionPlan, tx.plan_id)
    assert plan is not None
    sub = db.scalars(
        select(BusinessSubscription).where(BusinessSubscription.business_id == tx.business_id)
    ).first()
    old_code = None
    if sub is None:
        sub = BusinessSubscription(
            business_id=tx.business_id,
            plan_id=plan.id,
            status="active",
            current_period_start=now,
            current_period_end=now + timedelta(days=settings.SUBSCRIPTION_PERIOD_DAYS),
        )
        db.add(sub)
    else:
        old_plan = db.get(SubscriptionPlan, sub.plan_id)
        old_code = old_plan.code if old_plan else None
        sub.plan_id = plan.id
        sub.pending_plan_id = None
        sub.status = "active"
        sub.cancel_at_period_end = False
        sub.grace_period_end = None
        sub.current_period_start = now
        sub.current_period_end = now + timedelta(days=settings.SUBSCRIPTION_PERIOD_DAYS)

    receipt_count = db.scalar(select(func.count(BillingHistory.id))) or 0
    receipt_no = f"LL-SUB-{receipt_count + 1001}"
    db.add(
        BillingHistory(
            business_id=tx.business_id,
            transaction_id=tx.id,
            receipt_number=receipt_no,
            plan_name=plan.name,
            amount_inr=tx.amount_inr,
            status="paid",
            period_label=f"{now.date().isoformat()} to {(now + timedelta(days=settings.SUBSCRIPTION_PERIOD_DAYS)).date().isoformat()}",
        )
    )
    db.add(
        SubscriptionAuditLog(
            business_id=tx.business_id,
            actor_user_id=actor_user_id,
            action="subscription.activated",
            from_plan_code=old_code,
            to_plan_code=plan.code,
            details={"transaction_id": str(tx.id), "receipt_number": receipt_no},
        )
    )
    return sub


@router.get("/plans", summary="Public list of configurable experimental SaaS plans")
def list_plans(db: Session = Depends(get_db)) -> dict:
    plans = db.scalars(
        select(SubscriptionPlan)
        .options(joinedload(SubscriptionPlan.entitlements))
        .where(SubscriptionPlan.is_active.is_(True))
        .order_by(SubscriptionPlan.sort_order.asc())
    ).unique().all()
    return {
        "data": [
            {
                "id": str(p.id),
                "code": p.code,
                "name": p.name,
                "description": p.description,
                "price_monthly_inr": str(p.price_monthly_inr),
                "entitlements": build_entitlement_map(p),
            }
            for p in plans
        ],
        "meta": {"note": "Proposed experimental pricing plans for pilot validation."},
    }


@router.get("/subscription", summary="Get active business subscription, entitlements, and usage")
def get_current_subscription(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    sub, plan = get_effective_subscription(db, membership.business_id, settings)
    usage = get_usage_snapshot(db, membership.business_id)
    return {
        "data": {
            "status": sub.status if sub else "active",
            "plan": {
                "code": plan.code,
                "name": plan.name,
                "price_monthly_inr": str(plan.price_monthly_inr),
            }
            if plan
            else None,
            "entitlements": build_entitlement_map(plan),
            "usage": usage,
            "current_period_end": sub.current_period_end.isoformat() if sub and sub.current_period_end else None,
            "grace_period_end": sub.grace_period_end.isoformat() if sub and sub.grace_period_end else None,
            "cancel_at_period_end": sub.cancel_at_period_end if sub else False,
            "payment_gateway_configured": settings.payment_configured,
            "payment_provider": settings.PAYMENT_PROVIDER,
        }
    }


@router.post("/checkout", status_code=status.HTTP_201_CREATED, summary="Create server-side payment order for plan upgrade")
def create_checkout(
    payload: CheckoutRequest,
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    plan = db.scalars(
        select(SubscriptionPlan).where(
            SubscriptionPlan.code == payload.plan_code.strip().lower(),
            SubscriptionPlan.is_active.is_(True),
        )
    ).first()
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "PLAN_NOT_FOUND", "message": "Selected plan not found."})

    # Downgrade to free does not require gateway checkout & never deletes data
    if Decimal(plan.price_monthly_inr) <= 0:
        sub, _old = get_effective_subscription(db, membership.business_id, settings)
        old_code = sub.plan.code if sub and sub.plan else None
        if sub is not None:
            sub.plan_id = plan.id
            sub.status = "active"
            sub.current_period_end = None
            sub.cancel_at_period_end = False
        db.add(
            SubscriptionAuditLog(
                business_id=membership.business_id,
                actor_user_id=membership.user_id,
                action="subscription.downgraded_to_free",
                from_plan_code=old_code,
                to_plan_code="free",
            )
        )
        db.commit()
        return {"data": {"plan_code": "free", "activated": True, "requires_payment": False}}

    provider = get_payment_provider(settings)
    order_res = provider.create_order(
        amount_inr=Decimal(plan.price_monthly_inr),
        receipt=f"sub-{membership.business_id.hex[:12]}",
        notes={"business_id": str(membership.business_id), "plan_code": plan.code},
    )
    tx = PaymentTransaction(
        business_id=membership.business_id,
        plan_id=plan.id,
        provider=order_res.provider,
        provider_order_id=order_res.provider_order_id,
        amount_inr=Decimal(plan.price_monthly_inr),
        currency=order_res.currency,
        status="created",
        is_test_mode=order_res.is_test_mode,
    )
    db.add(tx)
    db.commit()
    return {
        "data": {
            "requires_payment": True,
            "provider": order_res.provider,
            "provider_order_id": order_res.provider_order_id,
            "amount_paise": order_res.amount_paise,
            "currency": order_res.currency,
            "key_id": order_res.key_id,
            "is_test_mode": order_res.is_test_mode,
            "plan_name": plan.name,
        }
    }


@router.post("/verify-payment", summary="Verify gateway signature server-side and activate subscription")
def verify_payment(
    payload: VerifyPaymentRequest,
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    tx = db.scalars(
        select(PaymentTransaction).where(
            PaymentTransaction.provider_order_id == payload.provider_order_id,
            PaymentTransaction.business_id == membership.business_id,
        )
    ).first()
    if tx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"code": "TX_NOT_FOUND", "message": "Payment order not found."})
    if tx.status == "captured":
        return {"data": {"verified": True, "already_processed": True}}

    provider = get_payment_provider(settings)
    if not provider.verify_checkout_signature(
        order_id=payload.provider_order_id,
        payment_id=payload.provider_payment_id,
        signature=payload.signature,
    ):
        tx.status = "failed"
        tx.failure_reason = "Invalid checkout signature"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_SIGNATURE", "message": "Payment signature verification failed."},
        )

    tx.provider_payment_id = payload.provider_payment_id
    tx.status = "captured"
    _activate_paid_subscription(db, tx=tx, settings=settings, actor_user_id=membership.user_id)
    plan = db.get(SubscriptionPlan, tx.plan_id)
    db.commit()
    send_subscription_notification(
        to_email=membership.business.email,
        event="activated",
        plan_name=plan.name if plan else "Paid",
        settings=settings,
    )
    return {"data": {"verified": True, "status": "active"}}


@router.post("/cancel", summary="Cancel paid subscription at period end")
def cancel_subscription(
    membership: BusinessMember = Depends(require_business_owner),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    sub, plan = get_effective_subscription(db, membership.business_id, settings)
    if sub is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found.")
    sub.cancel_at_period_end = True
    sub.cancelled_at = datetime.now(timezone.utc)
    if plan and plan.code != "free":
        sub.status = "cancelled"
    db.add(
        SubscriptionAuditLog(
            business_id=membership.business_id,
            actor_user_id=membership.user_id,
            action="subscription.cancelled",
            from_plan_code=plan.code if plan else None,
            to_plan_code="free",
        )
    )
    db.commit()
    send_subscription_notification(
        to_email=membership.business.email,
        event="cancelled",
        plan_name=plan.name if plan else "Plan",
        settings=settings,
    )
    return {"data": {"cancelled": True, "status": sub.status}}


@router.get("/history", summary="List LocalLift subscription billing and payment history")
def billing_history(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    receipts = db.scalars(
        select(BillingHistory)
        .where(BillingHistory.business_id == membership.business_id)
        .order_by(desc(BillingHistory.issued_at))
        .limit(50)
    ).all()
    txs = db.scalars(
        select(PaymentTransaction)
        .where(PaymentTransaction.business_id == membership.business_id)
        .order_by(desc(PaymentTransaction.created_at))
        .limit(50)
    ).all()
    return {
        "data": {
            "receipts": [
                {
                    "id": str(r.id),
                    "receipt_number": r.receipt_number,
                    "plan_name": r.plan_name,
                    "amount_inr": str(r.amount_inr),
                    "status": r.status,
                    "period_label": r.period_label,
                    "issued_at": r.issued_at.isoformat(),
                }
                for r in receipts
            ],
            "transactions": [
                {
                    "id": str(t.id),
                    "provider": t.provider,
                    "provider_order_id": t.provider_order_id,
                    "amount_inr": str(t.amount_inr),
                    "status": t.status,
                    "is_test_mode": t.is_test_mode,
                    "created_at": t.created_at.isoformat(),
                }
                for t in txs
            ],
        }
    }


@router.post("/webhooks/razorpay", summary="Idempotent Razorpay webhook receiver")
async def razorpay_webhook(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    raw_body = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")
    provider = get_payment_provider(settings)
    if not provider.verify_webhook_signature(raw_body=raw_body, signature=signature):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_WEBHOOK_SIGNATURE", "message": "Invalid webhook signature."},
        )

    import json

    body = json.loads(raw_body.decode("utf-8"))
    event_id = str(request.headers.get("X-Razorpay-Event-Id") or body.get("id") or "")
    event_type = str(body.get("event") or "unknown")
    if not event_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing event ID.")

    # Idempotency check
    existing = db.scalars(
        select(PaymentWebhookEvent.id).where(PaymentWebhookEvent.provider_event_id == event_id)
    ).first()
    if existing is not None:
        return {"data": {"received": True, "duplicate": True}}

    db.add(
        PaymentWebhookEvent(
            provider="razorpay",
            provider_event_id=event_id,
            event_type=event_type,
            payload={"event": event_type},
        )
    )
    payment_entity = ((body.get("payload") or {}).get("payment") or {}).get("entity") or {}
    order_id = payment_entity.get("order_id")
    payment_id = payment_entity.get("id")

    if order_id:
        tx = db.scalars(
            select(PaymentTransaction).where(PaymentTransaction.provider_order_id == str(order_id))
        ).first()
        if tx is not None:
            if event_type == "payment.captured" and tx.status != "captured":
                tx.status = "captured"
                tx.provider_payment_id = str(payment_id) if payment_id else None
                _activate_paid_subscription(db, tx=tx, settings=settings)
            elif event_type == "payment.failed" and tx.status != "captured":
                tx.status = "failed"
                tx.failure_reason = str(payment_entity.get("error_description") or "Payment failed")[:250]
            elif event_type == "refund.processed":
                tx.status = "refunded"
                free_plan = get_free_plan(db)
                sub = db.scalars(select(BusinessSubscription).where(BusinessSubscription.business_id == tx.business_id)).first()
                if sub is not None and free_plan is not None:
                    sub.plan_id = free_plan.id
                    sub.status = "expired"

    db.commit()
    return {"data": {"received": True, "duplicate": False}}
