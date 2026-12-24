import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func, select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.notification import Notification

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", summary="List notifications and unread count")
def list_notifications(
    category: str | None = Query(default=None),
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [
        Notification.business_id == membership.business_id,
        Notification.is_dismissed.is_(False),
    ]
    if category in {"low_stock", "out_of_stock", "new_enquiry", "new_order", "order_status", "reminder", "insight"}:
        conditions.append(Notification.category == category)
    if unread_only:
        conditions.append(Notification.is_read.is_(False))

    rows = db.scalars(
        select(Notification).where(*conditions).order_by(desc(Notification.created_at)).limit(limit)
    ).all()
    unread_count = (
        db.scalar(
            select(func.count(Notification.id)).where(
                Notification.business_id == membership.business_id,
                Notification.is_read.is_(False),
                Notification.is_dismissed.is_(False),
            )
        )
        or 0
    )
    return {
        "data": [
            {
                "id": str(n.id),
                "category": n.category,
                "title": n.title,
                "body": n.body,
                "entity_type": n.entity_type,
                "entity_id": str(n.entity_id) if n.entity_id else None,
                "is_read": n.is_read,
                "created_at": n.created_at.isoformat(),
            }
            for n in rows
        ],
        "meta": {"unread_count": unread_count},
    }


@router.patch("/{notification_id}/read", summary="Mark a notification as read")
def mark_read(
    notification_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOTIFICATION_NOT_FOUND", "message": "Notification not found."},
        )
    row.is_read = True
    db.commit()
    return {"data": {"id": str(row.id), "is_read": True}}


@router.patch("/{notification_id}/dismiss", summary="Dismiss a notification")
def dismiss_notification(
    notification_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "NOTIFICATION_NOT_FOUND", "message": "Notification not found."},
        )
    row.is_read = True
    row.is_dismissed = True
    db.commit()
    return {"data": {"id": str(row.id), "is_dismissed": True}}


@router.post("/read-all", summary="Mark all unread notifications as read")
def mark_all_read(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    db.execute(
        update(Notification)
        .where(
            Notification.business_id == membership.business_id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True)
    )
    db.commit()
    return {"data": {"marked_all_read": True}}
