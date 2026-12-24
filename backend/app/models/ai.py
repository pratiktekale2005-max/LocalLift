from datetime import date, datetime
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import JSONType, TimestampMixin, new_uuid, utc_now


class AIUsageLog(Base):
    __tablename__ = "ai_usage_logs"
    __table_args__ = (
        Index("ix_ai_usage_logs_biz_created", "business_id", "created_at"),
        Index("ix_ai_usage_logs_status", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    feature: Mapped[str] = mapped_column(String(48), nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str | None] = mapped_column(String(80), nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    estimated_tokens: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class AIGeneratedContent(TimestampMixin, Base):
    __tablename__ = "ai_generated_contents"
    __table_args__ = (
        CheckConstraint("language IN ('en', 'mr', 'hi')", name="ck_ai_content_language"),
        Index("ix_ai_generated_contents_biz_created", "business_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    content_type: Mapped[str] = mapped_column(String(48), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), default="whatsapp", nullable=False)
    tone: Mapped[str] = mapped_column(String(32), default="friendly", nullable=False)
    language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    title: Mapped[str | None] = mapped_column(String(180), nullable=True)
    prompt_summary: Mapped[str | None] = mapped_column(String(300), nullable=True)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    is_saved_draft: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), default="unknown", nullable=False)


class MarketingCampaign(TimestampMixin, Base):
    __tablename__ = "marketing_campaigns"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'scheduled', 'archived')", name="ck_campaigns_status"),
        Index("ix_marketing_campaigns_biz_date", "business_id", "scheduled_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    occasion: Mapped[str | None] = mapped_column(String(120), nullable=True)
    language: Mapped[str] = mapped_column(String(8), default="en", nullable=False)
    platform: Mapped[str] = mapped_column(String(32), default="whatsapp", nullable=False)
    message_draft: Mapped[str] = mapped_column(Text, nullable=False)
    scheduled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft", nullable=False)


class FestivalCalendarEntry(TimestampMixin, Base):
    """Admin-configurable Indian festival calendar (never assumes fixed lunar dates)."""

    __tablename__ = "festival_calendar_entries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name_en: Mapped[str] = mapped_column(String(120), nullable=False)
    name_mr: Mapped[str] = mapped_column(String(120), nullable=False)
    name_hi: Mapped[str] = mapped_column(String(120), nullable=False)
    typical_month: Mapped[int] = mapped_column(Integer, nullable=False)
    configured_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_date_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_lunar_calendar: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    campaign_idea_en: Mapped[str] = mapped_column(Text, nullable=False)
    campaign_idea_mr: Mapped[str] = mapped_column(Text, nullable=False)
    campaign_idea_hi: Mapped[str] = mapped_column(Text, nullable=False)


class BusinessInsight(TimestampMixin, Base):
    __tablename__ = "business_insights"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'useful', 'dismissed')", name="ck_insights_status"),
        Index("ix_business_insights_biz_status", "business_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    insight_key: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)
    date_range_label: Mapped[str] = mapped_column(String(80), nullable=False)
    supporting_metric: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    source: Mapped[str] = mapped_column(String(24), default="rules", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
