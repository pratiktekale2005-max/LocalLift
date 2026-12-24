from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TimestampMixin, new_uuid, utc_now


class Customer(TimestampMixin, Base):
    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint(
            "source IN ('manual', 'enquiry', 'order', 'whatsapp')",
            name="ck_customers_source",
        ),
        CheckConstraint(
            "status IN ('lead', 'active', 'inactive', 'anonymised')",
            name="ck_customers_status",
        ),
        Index("ix_customers_business_phone", "business_id", "phone"),
        Index("ix_customers_business_status", "business_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(24), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="lead", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_interaction_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_anonymised: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    consents: Mapped[list["CustomerConsent"]] = relationship(
        back_populates="customer",
        cascade="all, delete-orphan",
        order_by="CustomerConsent.recorded_at.desc()",
    )


class CustomerConsent(Base):
    """Records customer consent grants & withdrawals with purpose and timestamps (DPDP Act)."""

    __tablename__ = "customer_consents"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('enquiry_response', 'order_updates', 'marketing')",
            name="ck_customer_consents_purpose",
        ),
        CheckConstraint(
            "source IN ('manual', 'storefront_form', 'dashboard')",
            name="ck_customer_consents_source",
        ),
        Index("ix_customer_consents_customer_purpose", "customer_id", "purpose", "recorded_at"),
        Index("ix_customer_consents_business", "business_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False
    )
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    source: Mapped[str] = mapped_column(String(32), default="dashboard", nullable=False)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    customer: Mapped[Customer] = relationship(back_populates="consents")


class Enquiry(TimestampMixin, Base):
    __tablename__ = "enquiries"
    __table_args__ = (
        CheckConstraint(
            "status IN ('new', 'contacted', 'converted', 'closed')",
            name="ck_enquiries_status",
        ),
        CheckConstraint(
            "source IN ('storefront', 'whatsapp', 'manual')",
            name="ck_enquiries_source",
        ),
        Index("ix_enquiries_business_status_created", "business_id", "status", "created_at"),
        Index("ix_enquiries_fingerprint", "business_id", "submission_fingerprint"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=new_uuid)
    business_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False
    )
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True
    )
    product_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    assigned_to_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    converted_order_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    phone: Mapped[str] = mapped_column(String(24), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(180), nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="new", nullable=False)
    source: Mapped[str] = mapped_column(String(20), default="storefront", nullable=False)
    internal_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_contact: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    consent_marketing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    submission_fingerprint: Mapped[str | None] = mapped_column(String(64), nullable=True)
