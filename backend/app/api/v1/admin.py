from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_super_admin, verify_csrf
from app.core.database import check_database_health, get_db
from app.models.ai import AIGeneratedContent, AIUsageLog
from app.models.audit import AuditLog
from app.models.billing import (
    BusinessSubscription,
    PaymentTransaction,
    PlanEntitlement,
    SubscriptionPlan,
)
from app.models.business import Business
from app.models.inventory import InventoryMovement
from app.models.review import Review
from app.models.support import SupportMessage, SupportTicket
from app.models.user import User
from app.services.audit import record_audit_event

router = APIRouter(prefix="/admin", tags=["Super Admin"])


class AdminPlanUpdateRequest(BaseModel):
    price_monthly_inr: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    is_active: bool | None = None
    max_products: int | None = Field(default=None, ge=-1)
    monthly_ai_requests: int | None = Field(default=None, ge=-1)


@router.get("/access-check", summary="Verify Super Admin RBAC access")
def admin_access_check(admin_user: User = Depends(require_super_admin)) -> dict:
    return {
        "data": {
            "authorized": True,
            "admin_id": str(admin_user.id),
            "platform_role": admin_user.platform_role,
        }
    }


@router.get("/overview", summary="Aggregate platform usage metrics (no private customer PII)")
def admin_overview(
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {
        "data": {
            "total_businesses": db.scalar(select(func.count(Business.id))) or 0,
            "total_users": db.scalar(select(func.count(User.id))) or 0,
            "ai_requests_total": db.scalar(select(func.count(AIUsageLog.id))) or 0,
            "ai_requests_failed": db.scalar(
                select(func.count(AIUsageLog.id)).where(AIUsageLog.status != "success")
            )
            or 0,
            "generated_marketing_drafts": db.scalar(select(func.count(AIGeneratedContent.id))) or 0,
            "inventory_movements_total": db.scalar(select(func.count(InventoryMovement.id))) or 0,
            "database_health": check_database_health(),
        }
    }


@router.get("/billing", summary="Aggregate SaaS subscription & payment metrics (Super Admin)")
def admin_billing_overview(
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict:
    subs = db.scalars(
        select(BusinessSubscription).options(joinedload(BusinessSubscription.plan))
    ).all()
    plan_dist: dict[str, int] = {}
    active_paid = 0
    free_users = 0
    cancellations = 0
    mrr_estimate = Decimal("0.00")
    for s in subs:
        code = s.plan.code
        plan_dist[code] = plan_dist.get(code, 0) + 1
        if s.status == "cancelled":
            cancellations += 1
        if code == "free":
            free_users += 1
        elif s.status in {"active", "trialing"}:
            active_paid += 1
            mrr_estimate += Decimal(s.plan.price_monthly_inr)

    failed_payments = (
        db.scalar(select(func.count(PaymentTransaction.id)).where(PaymentTransaction.status == "failed"))
        or 0
    )
    return {
        "data": {
            "total_subscriptions": len(subs),
            "active_paid_subscriptions": active_paid,
            "free_users": free_users,
            "cancellations": cancellations,
            "failed_payments": failed_payments,
            "estimated_mrr_inr": str(mrr_estimate.quantize(Decimal("0.01"))),
            "plan_distribution": plan_dist,
        }
    }


@router.patch("/plans/{plan_id}", summary="Update plan pricing/limits (Super Admin)")
def admin_update_plan(
    plan_id: uuid.UUID,
    payload: AdminPlanUpdateRequest,
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    plan = db.get(SubscriptionPlan, plan_id)
    if plan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found.")
    if payload.price_monthly_inr is not None:
        plan.price_monthly_inr = payload.price_monthly_inr
    if payload.is_active is not None:
        plan.is_active = payload.is_active
    for key, val in [("max_products", payload.max_products), ("monthly_ai_requests", payload.monthly_ai_requests)]:
        if val is not None:
            ent = db.scalars(
                select(PlanEntitlement).where(
                    PlanEntitlement.plan_id == plan.id, PlanEntitlement.key == key
                )
            ).first()
            if ent is not None:
                ent.int_value = val
    db.commit()
    return {"data": {"id": str(plan.id), "price_monthly_inr": str(plan.price_monthly_inr)}}


class AdminBusinessStatusRequest(BaseModel):
    status: Literal["active", "suspended"]


class AdminReviewModerateRequest(BaseModel):
    moderation_status: Literal["pending", "published", "rejected", "reported"]


class AdminTicketUpdateRequest(BaseModel):
    status: Literal["open", "in_progress", "waiting_customer", "resolved", "closed"] | None = None
    reply_body: str | None = Field(default=None, max_length=2000)
    is_internal_note: bool = False


@router.get("/businesses", summary="List registered businesses (Super Admin)")
def admin_list_businesses(
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(select(Business).order_by(desc(Business.created_at)).limit(100)).all()
    return {
        "data": [
            {
                "id": str(b.id),
                "name": b.name,
                "slug": b.slug,
                "city": b.city,
                "status": b.status,
                "is_public": b.is_public,
                "created_at": b.created_at.isoformat(),
            }
            for b in rows
        ]
    }


@router.patch("/businesses/{business_id}/status", summary="Activate or suspend a business (audit-logged)")
def admin_update_business_status(
    business_id: uuid.UUID,
    payload: AdminBusinessStatusRequest,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    biz = db.get(Business, business_id)
    if biz is None:
        raise HTTPException(status_code=404, detail="Business not found.")
    old = biz.status
    biz.status = payload.status
    record_audit_event(
        db,
        action="admin.business_status_changed",
        entity_type="business",
        actor_user_id=admin.id,
        business_id=biz.id,
        entity_id=biz.id,
        metadata={"from": old, "to": payload.status},
    )
    db.commit()
    return {"data": {"id": str(biz.id), "status": biz.status}}


@router.get("/reviews", summary="List reviews for moderation (Super Admin)")
def admin_list_reviews(
    status_filter: str | None = Query(default=None, alias="status"),
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict:
    conds = []
    if status_filter in {"pending", "published", "rejected", "reported"}:
        conds.append(Review.moderation_status == status_filter)
    rows = db.scalars(select(Review).where(*conds).order_by(desc(Review.created_at)).limit(100)).all()
    return {
        "data": [
            {
                "id": str(r.id),
                "business_id": str(r.business_id),
                "reviewer_name": r.reviewer_name,
                "rating": r.rating,
                "comment": r.comment,
                "moderation_status": r.moderation_status,
                "report_reason": r.report_reason,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.patch("/reviews/{review_id}", summary="Moderate a review (audit-logged)")
def admin_moderate_review(
    review_id: uuid.UUID,
    payload: AdminReviewModerateRequest,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    r = db.get(Review, review_id)
    if r is None:
        raise HTTPException(status_code=404, detail="Review not found.")
    r.moderation_status = payload.moderation_status
    record_audit_event(
        db,
        action="admin.review_moderated",
        entity_type="review",
        actor_user_id=admin.id,
        business_id=r.business_id,
        entity_id=r.id,
        metadata={"status": payload.moderation_status},
    )
    db.commit()
    return {"data": {"id": str(r.id), "moderation_status": r.moderation_status}}


@router.get("/tickets", summary="List all support tickets including internal notes (Super Admin)")
def admin_list_tickets(
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict:
    conds = []
    if status_filter in {"open", "in_progress", "waiting_customer", "resolved", "closed"}:
        conds.append(SupportTicket.status == status_filter)
    if priority in {"low", "normal", "high", "urgent"}:
        conds.append(SupportTicket.priority == priority)
    rows = db.scalars(
        select(SupportTicket)
        .options(joinedload(SupportTicket.messages))
        .where(*conds)
        .order_by(desc(SupportTicket.created_at))
        .limit(100)
    ).unique().all()
    return {
        "data": [
            {
                "id": str(t.id),
                "ticket_number": t.ticket_number,
                "business_id": str(t.business_id),
                "subject": t.subject,
                "priority": t.priority,
                "status": t.status,
                "created_at": t.created_at.isoformat(),
                "messages": [
                    {
                        "id": str(m.id),
                        "author_role": m.author_role,
                        "body": m.body,
                        "is_internal_note": m.is_internal_note,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in t.messages
                ],
            }
            for t in rows
        ]
    }


@router.patch("/tickets/{ticket_id}", summary="Respond, add internal note, or update support ticket status")
def admin_update_ticket(
    ticket_id: uuid.UUID,
    payload: AdminTicketUpdateRequest,
    admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    t = db.get(SupportTicket, ticket_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Ticket not found.")
    if payload.status is not None:
        t.status = payload.status
        if payload.status in {"resolved", "closed"} and t.resolved_at is None:
            t.resolved_at = datetime.now(timezone.utc)
    if payload.reply_body and payload.reply_body.strip():
        db.add(
            SupportMessage(
                ticket_id=t.id,
                author_user_id=admin.id,
                author_role="super_admin",
                body=payload.reply_body.strip(),
                is_internal_note=payload.is_internal_note,
            )
        )
    record_audit_event(
        db,
        action="admin.ticket_updated",
        entity_type="support_ticket",
        actor_user_id=admin.id,
        business_id=t.business_id,
        entity_id=t.id,
        metadata={"status": t.status, "internal_note": payload.is_internal_note},
    )
    db.commit()
    return {"data": {"id": str(t.id), "status": t.status}}


@router.get("/audit-logs", summary="View recent security & admin audit logs")
def admin_audit_logs(
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(100)).all()
    return {
        "data": [
            {
                "id": str(a.id),
                "action": a.action,
                "entity_type": a.entity_type,
                "business_id": str(a.business_id) if a.business_id else None,
                "created_at": a.created_at.isoformat(),
            }
            for a in rows
        ]
    }
