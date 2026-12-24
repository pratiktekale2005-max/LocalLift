from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, verify_csrf
from app.api.v1.analytics import compute_business_analytics
from app.core.database import get_db
from app.models.ai import BusinessInsight
from app.models.business import BusinessMember
from app.models.catalog import Product
from app.services.notifications import create_notification

router = APIRouter(prefix="/insights", tags=["Business Insights"])


class InsightStatusRequest(BaseModel):
    status: Literal["active", "useful", "dismissed"]


@router.get("", summary="List stored business insights")
def list_insights(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(BusinessInsight)
        .where(
            BusinessInsight.business_id == membership.business_id,
            BusinessInsight.status != "dismissed",
        )
        .order_by(desc(BusinessInsight.created_at))
        .limit(30)
    ).all()
    return {
        "data": [
            {
                "id": str(r.id),
                "insight_key": r.insight_key,
                "title": r.title,
                "explanation": r.explanation,
                "recommendation": r.recommendation,
                "date_range_label": r.date_range_label,
                "supporting_metric": r.supporting_metric,
                "source": r.source,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]
    }


@router.post("/generate", status_code=status.HTTP_201_CREATED, summary="Compute factual rule-based insights from live business data")
def generate_insights(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    bid = membership.business_id
    analytics = compute_business_analytics(db, bid, preset="last_30d")
    metrics = analytics["metrics"]
    range_label = analytics["range_label"]

    low_stock_products = db.scalars(
        select(Product).where(
            Product.business_id == bid,
            Product.stock_quantity <= Product.low_stock_threshold,
        )
    ).all()

    candidates: list[dict] = []

    if metrics["non_cancelled_orders"] == 0 and metrics["total_enquiries"] == 0:
        candidates.append(
            {
                "insight_key": "insufficient_data",
                "title": "Not enough activity data yet",
                "explanation": "Zero orders and zero enquiries were recorded in the last 30 days.",
                "recommendation": "Share your public storefront link on WhatsApp and add at least 3 active products to start collecting real insights.",
                "supporting_metric": {"non_cancelled_orders": 0, "total_enquiries": 0},
            }
        )
    else:
        if analytics["top_products"]:
            top = analytics["top_products"][0]
            candidates.append(
                {
                    "insight_key": "top_product",
                    "title": f"Top-performing product: {top['name']}",
                    "explanation": f"{top['name']} generated ₹{top['revenue']} across {top['units_sold']} unit(s) ordered.",
                    "recommendation": "Consider keeping healthy stock for this product and highlighting it as Featured on your storefront.",
                    "supporting_metric": top,
                }
            )
        if metrics["total_enquiries"] >= 3 and metrics["enquiry_conversion_rate"] < 30.0:
            candidates.append(
                {
                    "insight_key": "low_enquiry_conversion",
                    "title": "Enquiry conversion can be improved",
                    "explanation": f"Only {metrics['enquiry_conversion_rate']}% of enquiries converted to orders ({metrics['converted_enquiries']}/{metrics['total_enquiries']}).",
                    "recommendation": "Reply quickly via WhatsApp click-to-chat and convert confirmed conversations into orders to track follow-ups.",
                    "supporting_metric": {
                        "total_enquiries": metrics["total_enquiries"],
                        "converted_enquiries": metrics["converted_enquiries"],
                        "conversion_rate": metrics["enquiry_conversion_rate"],
                    },
                }
            )
        if analytics["low_performing_products"]:
            names = ", ".join(p["name"] for p in analytics["low_performing_products"][:3])
            candidates.append(
                {
                    "insight_key": "zero_order_products",
                    "title": "Active products without recent orders",
                    "explanation": f"The following active product(s) had 0 orders in the last 30 days: {names}.",
                    "recommendation": "Check product pricing, add clear photos, or share them in a WhatsApp update to test customer interest.",
                    "supporting_metric": {"count": len(analytics["low_performing_products"])},
                }
            )

    if low_stock_products:
        sample = ", ".join(f"{p.name} ({p.stock_quantity})" for p in low_stock_products[:4])
        candidates.append(
            {
                "insight_key": "low_stock_attention",
                "title": f"{len(low_stock_products)} product(s) need stock attention",
                "explanation": f"At or below low-stock threshold: {sample}.",
                "recommendation": "Review the Inventory page and plan replenishment before running promotions on these items.",
                "supporting_metric": {"low_stock_count": len(low_stock_products)},
            }
        )

    created = []
    for item in candidates:
        row = BusinessInsight(
            business_id=bid,
            insight_key=item["insight_key"],
            title=item["title"],
            explanation=item["explanation"],
            recommendation=item["recommendation"],
            date_range_label=range_label,
            supporting_metric=item["supporting_metric"],
            source="rules",
            status="active",
        )
        db.add(row)
        db.flush()
        created.append(
            {
                "id": str(row.id),
                "insight_key": row.insight_key,
                "title": row.title,
                "explanation": row.explanation,
                "recommendation": row.recommendation,
                "date_range_label": row.date_range_label,
                "supporting_metric": row.supporting_metric,
                "source": row.source,
                "status": row.status,
                "created_at": row.created_at.isoformat(),
            }
        )

    if created:
        create_notification(
            db,
            business_id=bid,
            category="insight",
            title=f"{len(created)} new business insight(s) ready",
            body="Review factual insights calculated from your latest 30-day records.",
            entity_type="insight",
        )
    db.commit()
    return {"data": created}


@router.patch("/{insight_id}", summary="Mark an insight as useful or dismissed")
def update_insight_status(
    insight_id: uuid.UUID,
    payload: InsightStatusRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(BusinessInsight).where(
            BusinessInsight.id == insight_id,
            BusinessInsight.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "INSIGHT_NOT_FOUND", "message": "Insight not found."},
        )
    row.status = payload.status
    db.commit()
    return {"data": {"id": str(row.id), "status": row.status}}
