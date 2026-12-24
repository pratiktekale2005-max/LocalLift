import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.notification import Notification


def create_notification(
    db: Session,
    *,
    business_id: uuid.UUID,
    category: str,
    title: str,
    body: str,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    dedupe_unread: bool = False,
) -> Notification | None:
    """Create a backend-generated tenant notification inside the active DB transaction."""
    if dedupe_unread and entity_id is not None:
        existing = db.scalars(
            select(Notification.id).where(
                Notification.business_id == business_id,
                Notification.category == category,
                Notification.entity_id == entity_id,
                Notification.is_read.is_(False),
                Notification.is_dismissed.is_(False),
            )
        ).first()
        if existing is not None:
            return None

    row = Notification(
        business_id=business_id,
        category=category,
        title=title[:180],
        body=body,
        entity_type=entity_type,
        entity_id=entity_id,
    )
    db.add(row)
    return row
