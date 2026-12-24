from collections import defaultdict
import csv
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import io

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.catalog import Product
from app.models.crm import Customer, Enquiry
from app.models.order import Order

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _safe_csv_cell(value: object) -> str:
    """Prevent spreadsheet CSV formula injection."""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def _resolve_date_range(
    preset: str,
    date_from: date | None,
    date_to: date | None,
) -> tuple[datetime, datetime, str]:
    now = datetime.now(timezone.utc)
    today = now.date()

    if preset == "today":
        start_d, end_d = today, today
    elif preset == "last_7d":
        start_d, end_d = today - timedelta(days=6), today
    elif preset == "this_month":
        start_d, end_d = today.replace(day=1), today
    elif preset == "previous_month":
        first_this = today.replace(day=1)
        end_d = first_this - timedelta(days=1)
        start_d = end_d.replace(day=1)
    elif preset == "custom" and date_from and date_to:
        if date_from > date_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "INVALID_DATE_RANGE", "message": "Start date must be before end date."},
            )
        start_d, end_d = date_from, date_to
    else:
        preset = "last_30d"
        start_d, end_d = today - timedelta(days=29), today

    start_dt = datetime.combine(start_d, time.min, tzinfo=timezone.utc)
    end_dt = datetime.combine(end_d, time.max, tzinfo=timezone.utc)
    return start_dt, end_dt, f"{start_d.isoformat()} to {end_d.isoformat()}"


def compute_business_analytics(
    db: Session,
    business_id,
    preset: str = "last_30d",
    date_from: date | None = None,
    date_to: date | None = None,
) -> dict:
    start_dt, end_dt, range_label = _resolve_date_range(preset, date_from, date_to)

    orders = db.scalars(
        select(Order)
        .options(joinedload(Order.items))
        .where(
            Order.business_id == business_id,
            Order.created_at >= start_dt,
            Order.created_at <= end_dt,
        )
    ).unique().all()

    gross_sales = Decimal("0.00")
    discounts = Decimal("0.00")
    net_sales = Decimal("0.00")
    non_cancelled_count = 0
    completed_orders = 0
    cancelled_orders = 0
    pending_orders = 0

    status_counts: dict[str, int] = defaultdict(int)
    daily_sales: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    product_perf: dict[str, dict] = {}
    customer_order_counts: dict[str, int] = defaultdict(int)

    for ord_row in orders:
        status_counts[ord_row.status] += 1
        if ord_row.status == "cancelled":
            cancelled_orders += 1
            continue
        if ord_row.status == "completed":
            completed_orders += 1
        else:
            pending_orders += 1

        gross_sales += Decimal(ord_row.subtotal)
        discounts += Decimal(ord_row.discount_amount)
        net_sales += Decimal(ord_row.total_amount)
        non_cancelled_count += 1
        day_key = ord_row.created_at.date().isoformat()
        daily_sales[day_key] += Decimal(ord_row.total_amount)
        if ord_row.customer_id:
            customer_order_counts[str(ord_row.customer_id)] += 1

        for item in ord_row.items:
            key = str(item.product_id) if item.product_id else item.product_name_snapshot
            entry = product_perf.setdefault(
                key,
                {
                    "product_id": str(item.product_id) if item.product_id else None,
                    "name": item.product_name_snapshot,
                    "units_sold": 0,
                    "revenue": Decimal("0.00"),
                },
            )
            entry["units_sold"] += item.quantity
            entry["revenue"] += Decimal(item.line_total)

    aov = (net_sales / non_cancelled_count).quantize(Decimal("0.01")) if non_cancelled_count else Decimal("0.00")

    top_products = sorted(product_perf.values(), key=lambda x: x["revenue"], reverse=True)[:10]
    top_ids = {p["product_id"] for p in top_products if p["product_id"]}
    all_active_products = db.scalars(
        select(Product)
        .options(joinedload(Product.category))
        .where(Product.business_id == business_id, Product.status == "active")
    ).all()
    category_map: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for p in all_active_products:
        perf = product_perf.get(str(p.id))
        if perf:
            cname = p.category.name if p.category else "Uncategorised"
            category_map[cname] += perf["revenue"]

    low_performing = [
        {"product_id": str(p.id), "name": p.name, "units_sold": 0, "revenue": "0.00"}
        for p in all_active_products
        if str(p.id) not in top_ids and str(p.id) not in product_perf
    ][:10]

    total_enquiries = (
        db.scalar(
            select(func.count(Enquiry.id)).where(
                Enquiry.business_id == business_id,
                Enquiry.created_at >= start_dt,
                Enquiry.created_at <= end_dt,
            )
        )
        or 0
    )
    converted_enquiries = (
        db.scalar(
            select(func.count(Enquiry.id)).where(
                Enquiry.business_id == business_id,
                Enquiry.created_at >= start_dt,
                Enquiry.created_at <= end_dt,
                Enquiry.status == "converted",
            )
        )
        or 0
    )
    conversion_rate = round((converted_enquiries / total_enquiries) * 100, 1) if total_enquiries else 0.0

    new_customers = (
        db.scalar(
            select(func.count(Customer.id)).where(
                Customer.business_id == business_id,
                Customer.is_anonymised.is_(False),
                Customer.created_at >= start_dt,
                Customer.created_at <= end_dt,
            )
        )
        or 0
    )
    source_rows = db.execute(
        select(Customer.source, func.count(Customer.id))
        .where(Customer.business_id == business_id, Customer.is_anonymised.is_(False))
        .group_by(Customer.source)
    ).all()
    unique_ordering_customers = len(customer_order_counts)
    returning_customers = sum(1 for c in customer_order_counts.values() if c >= 2)
    returning_pct = (
        round((returning_customers / unique_ordering_customers) * 100, 1)
        if unique_ordering_customers
        else 0.0
    )

    return {
        "range_label": range_label,
        "timezone": "UTC",
        "metrics": {
            "gross_sales": str(gross_sales.quantize(Decimal("0.01"))),
            "discounts": str(discounts.quantize(Decimal("0.01"))),
            "refunds": "0.00",
            "net_sales": str(net_sales.quantize(Decimal("0.01"))),
            "total_orders": len(orders),
            "non_cancelled_orders": non_cancelled_count,
            "completed_orders": completed_orders,
            "pending_orders": pending_orders,
            "cancelled_orders": cancelled_orders,
            "average_order_value": str(aov),
            "total_enquiries": total_enquiries,
            "converted_enquiries": converted_enquiries,
            "enquiry_conversion_rate": conversion_rate,
            "new_customers": new_customers,
            "returning_customer_pct": returning_pct,
        },
        "orders_by_status": dict(status_counts),
        "daily_sales": [
            {"date": d, "net_sales": str(daily_sales[d].quantize(Decimal("0.01")))}
            for d in sorted(daily_sales.keys())
        ],
        "top_products": [
            {**p, "revenue": str(p["revenue"].quantize(Decimal("0.01")))} for p in top_products
        ],
        "low_performing_products": low_performing,
        "category_performance": [
            {"category": k, "revenue": str(v.quantize(Decimal("0.01")))}
            for k, v in sorted(category_map.items(), key=lambda x: x[1], reverse=True)
        ],
        "customer_sources": [{"source": src, "count": int(cnt)} for src, cnt in source_rows],
    }


@router.get("/overview", summary="Compute tenant-scoped business analytics")
def get_analytics_overview(
    preset: str = Query(default="last_30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    data = compute_business_analytics(db, membership.business_id, preset, date_from, date_to)
    return {"data": data}


@router.get("/export-csv", summary="Export authorized business analytics as CSV")
def export_analytics_csv(
    preset: str = Query(default="last_30d"),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    analytics = compute_business_analytics(db, membership.business_id, preset, date_from, date_to)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Label", "Value"])
    for key, val in analytics["metrics"].items():
        writer.writerow(["Metric", _safe_csv_cell(key), _safe_csv_cell(val)])
    for row in analytics["daily_sales"]:
        writer.writerow(["Daily Sales", _safe_csv_cell(row["date"]), _safe_csv_cell(row["net_sales"])])
    for prod in analytics["top_products"]:
        writer.writerow(["Top Product", _safe_csv_cell(prod["name"]), _safe_csv_cell(prod["revenue"])])

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="locallift-analytics.csv"'},
    )
