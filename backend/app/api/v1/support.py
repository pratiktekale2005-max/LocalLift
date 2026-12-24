from datetime import datetime, timezone
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.support import SupportMessage, SupportTicket

router = APIRouter(prefix="/support", tags=["Support Tickets"])


class TicketCreateRequest(BaseModel):
    subject: str = Field(min_length=4, max_length=180)
    description: str = Field(min_length=10, max_length=3000)
    category: Literal["storefront", "products", "orders", "billing", "technical", "other"] = "technical"
    priority: Literal["low", "normal", "high", "urgent"] = "normal"


class TicketReplyRequest(BaseModel):
    body: str = Field(min_length=2, max_length=2000)


def _serialize_tenant_ticket(t: SupportTicket) -> dict:
    """Never expose internal admin notes to business owners/staff."""
    public_msgs = [
        {
            "id": str(m.id),
            "author_role": m.author_role,
            "body": m.body,
            "created_at": m.created_at.isoformat(),
        }
        for m in t.messages
        if not m.is_internal_note
    ]
    return {
        "id": str(t.id),
        "ticket_number": t.ticket_number,
        "subject": t.subject,
        "description": t.description,
        "category": t.category,
        "priority": t.priority,
        "status": t.status,
        "created_at": t.created_at.isoformat(),
        "updated_at": t.updated_at.isoformat(),
        "messages": public_msgs,
    }


@router.get("/tickets", summary="List current business support tickets")
def list_tickets(
    status_filter: str | None = Query(default=None, alias="status"),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conds = [SupportTicket.business_id == membership.business_id]
    if status_filter in {"open", "in_progress", "waiting_customer", "resolved", "closed"}:
        conds.append(SupportTicket.status == status_filter)
    rows = db.scalars(
        select(SupportTicket)
        .options(joinedload(SupportTicket.messages))
        .where(*conds)
        .order_by(desc(SupportTicket.created_at))
        .limit(50)
    ).unique().all()
    return {"data": [_serialize_tenant_ticket(r) for r in rows]}


@router.post("/tickets", status_code=status.HTTP_201_CREATED, summary="Create a support ticket")
def create_ticket(
    payload: TicketCreateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    count = db.scalar(select(func.count(SupportTicket.id))) or 0
    ticket_no = f"SUP-{count + 1001}"
    t = SupportTicket(
        business_id=membership.business_id,
        created_by_user_id=membership.user_id,
        ticket_number=ticket_no,
        subject=payload.subject.strip(),
        description=payload.description.strip(),
        category=payload.category,
        priority=payload.priority,
        status="open",
    )
    db.add(t)
    db.commit()
    loaded = db.scalars(
        select(SupportTicket).options(joinedload(SupportTicket.messages)).where(SupportTicket.id == t.id)
    ).unique().one()
    return {"data": _serialize_tenant_ticket(loaded)}


@router.post("/tickets/{ticket_id}/replies", status_code=status.HTTP_201_CREATED, summary="Reply to own business support ticket")
def reply_ticket(
    ticket_id: uuid.UUID,
    payload: TicketReplyRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    t = db.scalars(
        select(SupportTicket).where(
            SupportTicket.id == ticket_id, SupportTicket.business_id == membership.business_id
        )
    ).first()
    if t is None:
        raise HTTPException(status_code=404, detail={"code": "TICKET_NOT_FOUND", "message": "Ticket not found."})
    if t.status == "closed":
        raise HTTPException(status_code=400, detail={"code": "TICKET_CLOSED", "message": "Closed tickets cannot accept new replies."})
    msg = SupportMessage(
        ticket_id=t.id,
        author_user_id=membership.user_id,
        author_role=membership.role,
        body=payload.body.strip(),
        is_internal_note=False,
    )
    db.add(msg)
    t.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"data": {"id": str(msg.id), "body": msg.body}}


@router.post("/tickets/{ticket_id}/close", summary="Close own business support ticket")
def close_ticket(
    ticket_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    t = db.scalars(
        select(SupportTicket).where(
            SupportTicket.id == ticket_id, SupportTicket.business_id == membership.business_id
        )
    ).first()
    if t is None:
        raise HTTPException(status_code=404, detail={"code": "TICKET_NOT_FOUND", "message": "Ticket not found."})
    t.status = "closed"
    t.resolved_at = t.resolved_at or datetime.now(timezone.utc)
    db.commit()
    return {"data": {"id": str(t.id), "status": t.status}}
