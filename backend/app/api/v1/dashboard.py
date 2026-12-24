from fastapi import APIRouter, Depends
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.catalog import Product
from app.models.crm import Customer, Enquiry
from app.models.order import Order
from app.models.storefront import StorefrontAnalyticsEvent
from app.schemas.crm import EnquiryResponse
from app.schemas.order import OrderResponse

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", summary="Get real DB-backed dashboard KPIs and recent records")
def get_dashboard_summary(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    bid = membership.business_id

    total_products = db.scalar(select(func.count(Product.id)).where(Product.business_id == bid)) or 0
    active_products = (
        db.scalar(
            select(func.count(Product.id)).where(
                Product.business_id == bid, Product.status == "active"
            )
        )
        or 0
    )
    total_customers = (
        db.scalar(
            select(func.count(Customer.id)).where(
                Customer.business_id == bid, Customer.is_anonymised.is_(False)
            )
        )
        or 0
    )
    new_enquiries = (
        db.scalar(
            select(func.count(Enquiry.id)).where(
                Enquiry.business_id == bid, Enquiry.status == "new"
            )
        )
        or 0
    )
    total_enquiries = db.scalar(select(func.count(Enquiry.id)).where(Enquiry.business_id == bid)) or 0
    pending_orders = (
        db.scalar(
            select(func.count(Order.id)).where(
                Order.business_id == bid,
                Order.status.in_(["pending", "confirmed", "processing", "ready"]),
            )
        )
        or 0
    )
    completed_orders = (
        db.scalar(
            select(func.count(Order.id)).where(
                Order.business_id == bid, Order.status == "completed"
            )
        )
        or 0
    )
    storefront_views = (
        db.scalar(
            select(func.count(StorefrontAnalyticsEvent.id)).where(
                StorefrontAnalyticsEvent.business_id == bid,
                StorefrontAnalyticsEvent.event_type == "storefront_view",
            )
        )
        or 0
    )

    recent_enquiries = db.scalars(
        select(Enquiry)
        .where(Enquiry.business_id == bid)
        .order_by(desc(Enquiry.created_at))
        .limit(5)
    ).all()
    recent_orders = db.scalars(
        select(Order)
        .where(Order.business_id == bid)
        .order_by(desc(Order.created_at))
        .limit(5)
    ).all()

    business = membership.business
    return {
        "data": {
            "metrics": {
                "total_products": total_products,
                "active_products": active_products,
                "total_customers": total_customers,
                "total_enquiries": total_enquiries,
                "new_enquiries": new_enquiries,
                "pending_orders": pending_orders,
                "completed_orders": completed_orders,
                "storefront_views": storefront_views,
            },
            "storefront": {
                "slug": business.slug,
                "is_public": business.is_public,
                "is_indexed": business.is_indexed,
                "status": business.status,
            },
            "recent_enquiries": [
                EnquiryResponse.model_validate(e).model_dump(mode="json")
                for e in recent_enquiries
            ],
            "recent_orders": [
                OrderResponse.model_validate(o).model_dump(mode="json")
                for o in recent_orders
            ],
        }
    }
