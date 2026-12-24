from datetime import date, datetime
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType, TimestampMixin, new_uuid, utc_now


class StorefrontSettings(TimestampMixin, Base):
    """Per-business public storefront customization and future custom-domain readiness."""

    __tablename__ = "storefront_settings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("businesses.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )
    headline: Mapped[str | None] = mapped_column(String(180), nullable=True)
    about_section: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_note: Mapped[str | None] = mapped_column(String(300), nullable=True)
    theme: Mapped[str] = mapped_column(String(32), default="retail", nullable=False)
    banner_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    primary_color: Mapped[str] = mapped_column(String(20), default="#2455D6", nullable=False)
    # Architecture hook for future custom domains (not activated yet)
    custom_domain: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    domain_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    show_prices: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    show_address: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    show_hours: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    enable_enquiries: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    draft_config: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    seo_title: Mapped[str | None] = mapped_column(String(160), nullable=True)
    seo_description: Mapped[str | None] = mapped_column(String(300), nullable=True)


class StorefrontAnalyticsEvent(Base):
    """Privacy-safe storefront events (uses daily salted visitor hash, never raw IP)."""

    __tablename__ = "storefront_analytics_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('storefront_view', 'product_view', 'whatsapp_click', 'call_click', 'enquiry_submit')",
            name="ck_storefront_events_type",
        ),
        Index("ix_storefront_events_business_date", "business_id", "event_date", "event_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    visitor_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
