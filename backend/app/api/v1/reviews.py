from datetime import datetime, timedelta, timezone
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.core.rate_limit import enforce_public_rate_limit
from app.core.security import generate_opaque_token, hash_token
from app.models.business import Business, BusinessMember
from app.models.order import Order
from app.models.review import Review, ReviewToken
from app.services.audit import record_audit_event

router = APIRouter(prefix="/reviews", tags=["Reviews & Ratings"])


class PublicReviewSubmitRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    reviewer_name: str = Field(min_length=2, max_length=120)
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=5, max_length=2000)


class OwnerResponseRequest(BaseModel):
    owner_response: str = Field(min_length=2, max_length=1500)


class ReportReviewRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=300)


@router.post("/request-token/{order_id}", status_code=status.HTTP_201_CREATED, summary="Generate a verified single-use review token for a completed order")
def issue_review_token(
    order_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    order = db.scalars(
        select(Order).where(Order.id == order_id, Order.business_id == membership.business_id)
    ).first()
    if order is None:
        raise HTTPException(status_code=404, detail={"code": "ORDER_NOT_FOUND", "message": "Order not found."})
    if order.status != "completed":
        raise HTTPException(
            status_code=400,
            detail={"code": "ORDER_NOT_COMPLETED", "message": "Reviews can only be requested for completed orders."},
        )
    existing_review = db.scalars(select(Review.id).where(Review.order_id == order.id)).first()
    if existing_review is not None:
        raise HTTPException(status_code=409, detail={"code": "ALREADY_REVIEWED", "message": "This order already has a review."})

    raw_token = generate_opaque_token(24)
    old = db.scalars(select(ReviewToken).where(ReviewToken.order_id == order.id)).first()
    expires = datetime.now(timezone.utc) + timedelta(days=30)
    if old is not None:
        old.token_hash = hash_token(raw_token)
        old.expires_at = expires
        old.used_at = None
    else:
        db.add(
            ReviewToken(
                business_id=membership.business_id,
                order_id=order.id,
                token_hash=hash_token(raw_token),
                expires_at=expires,
            )
        )
    db.commit()
    return {"data": {"order_id": str(order.id), "review_token": raw_token, "expires_at": expires.isoformat()}}


@router.post("/public/{slug}", status_code=status.HTTP_201_CREATED, summary="Submit a verified customer review using an order review token")
def submit_public_review(
    slug: str,
    payload: PublicReviewSubmitRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict:
    enforce_public_rate_limit(request, "review", max_requests=8, window_seconds=60, extra_key=slug.lower())
    business = db.scalars(
        select(Business).where(
            Business.slug == slug.strip().lower(),
            Business.is_public.is_(True),
            Business.status == "active",
        )
    ).first()
    if business is None:
        raise HTTPException(status_code=404, detail={"code": "STOREFRONT_NOT_FOUND", "message": "Storefront not found."})

    rt = db.scalars(
        select(ReviewToken).where(
            ReviewToken.business_id == business.id,
            ReviewToken.token_hash == hash_token(payload.token),
        )
    ).first()
    if rt is None:
        raise HTTPException(status_code=403, detail={"code": "INVALID_REVIEW_TOKEN", "message": "Valid verified-order review token required."})
    if rt.used_at is not None:
        raise HTTPException(status_code=409, detail={"code": "REVIEW_ALREADY_SUBMITTED", "message": "This order has already been reviewed."})
    exp = rt.expires_at if rt.expires_at.tzinfo else rt.expires_at.replace(tzinfo=timezone.utc)
    if exp <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail={"code": "TOKEN_EXPIRED", "message": "Review link has expired."})

    review = Review(
        business_id=business.id,
        order_id=rt.order_id,
        reviewer_name=payload.reviewer_name.strip(),
        rating=payload.rating,
        comment=payload.comment.strip(),
        moderation_status="pending",
    )
    rt.used_at = datetime.now(timezone.utc)
    db.add(review)
    db.commit()
    return {"data": {"id": str(review.id), "moderation_status": review.moderation_status}}


@router.get("/public/{slug}", summary="List published reviews and aggregate rating for a public storefront")
def list_public_reviews(
    slug: str,
    rating: int | None = Query(default=None, ge=1, le=5),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
) -> dict:
    business = db.scalars(
        select(Business).where(
            Business.slug == slug.strip().lower(),
            Business.is_public.is_(True),
            Business.status == "active",
        )
    ).first()
    if business is None:
        raise HTTPException(status_code=404, detail={"code": "STOREFRONT_NOT_FOUND", "message": "Storefront not found."})

    all_published = [Review.business_id == business.id, Review.moderation_status == "published"]
    avg_rating = db.scalar(select(func.avg(Review.rating)).where(*all_published))
    total_count = db.scalar(select(func.count(Review.id)).where(*all_published)) or 0

    conds = list(all_published)
    if rating is not None:
        conds.append(Review.rating == rating)

    order_expr = desc(Review.rating) if sort == "highest" else Review.rating.asc() if sort == "lowest" else desc(Review.created_at)
    rows = db.scalars(select(Review).where(*conds).order_by(order_expr).limit(50)).all()
    return {
        "data": {
            "average_rating": round(float(avg_rating), 1) if avg_rating is not None else None,
            "total_reviews": total_count,
            "reviews": [
                {
                    "id": str(r.id),
                    "reviewer_name": r.reviewer_name,
                    "rating": r.rating,
                    "comment": r.comment,
                    "owner_response": r.owner_response,
                    "created_at": r.created_at.isoformat(),
                }
                for r in rows
            ],
        }
    }


@router.get("", summary="List all reviews for the current business dashboard")
def list_tenant_reviews(
    status_filter: str | None = Query(default=None, alias="status"),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conds = [Review.business_id == membership.business_id]
    if status_filter in {"pending", "published", "rejected", "reported"}:
        conds.append(Review.moderation_status == status_filter)
    rows = db.scalars(select(Review).where(*conds).order_by(desc(Review.created_at)).limit(100)).all()
    avg_pub = db.scalar(
        select(func.avg(Review.rating)).where(
            Review.business_id == membership.business_id,
            Review.moderation_status == "published",
        )
    )
    return {
        "data": [
            {
                "id": str(r.id),
                "order_id": str(r.order_id),
                "reviewer_name": r.reviewer_name,
                "rating": r.rating,
                "comment": r.comment,
                "moderation_status": r.moderation_status,
                "owner_response": r.owner_response,
                "report_reason": r.report_reason,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
        "meta": {"average_published_rating": round(float(avg_pub), 1) if avg_pub is not None else None},
    }


@router.post("/{review_id}/respond", summary="Post an official business owner reply to a review")
def respond_to_review(
    review_id: uuid.UUID,
    payload: OwnerResponseRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(Review).where(Review.id == review_id, Review.business_id == membership.business_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "REVIEW_NOT_FOUND", "message": "Review not found."})
    row.owner_response = payload.owner_response.strip()
    row.owner_responded_at = datetime.now(timezone.utc)
    db.commit()
    return {"data": {"id": str(row.id), "owner_response": row.owner_response}}


@router.post("/{review_id}/report", summary="Report an inappropriate review for admin moderation")
def report_review(
    review_id: uuid.UUID,
    payload: ReportReviewRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(Review).where(Review.id == review_id, Review.business_id == membership.business_id)
    ).first()
    if row is None:
        raise HTTPException(status_code=404, detail={"code": "REVIEW_NOT_FOUND", "message": "Review not found."})
    row.moderation_status = "reported"
    row.report_reason = payload.reason.strip()
    record_audit_event(
        db,
        action="review.reported",
        entity_type="review",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=row.id,
        metadata={"reason": row.report_reason},
    )
    db.commit()
    return {"data": {"id": str(row.id), "moderation_status": row.moderation_status}}
