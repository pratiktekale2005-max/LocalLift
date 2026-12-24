"""SQLAlchemy ORM models registry for Alembic metadata discovery."""

from app.core.database import Base
from app.models.ai import (
    AIGeneratedContent,
    AIUsageLog,
    BusinessInsight,
    FestivalCalendarEntry,
    MarketingCampaign,
)
from app.models.audit import AuditLog
from app.models.billing import (
    BillingHistory,
    BusinessSubscription,
    PaymentTransaction,
    PaymentWebhookEvent,
    PlanEntitlement,
    SubscriptionAuditLog,
    SubscriptionPlan,
)
from app.models.business import Business, BusinessCategory, BusinessMember
from app.models.catalog import Product, ProductCategory, ProductImage
from app.models.crm import Customer, CustomerConsent, Enquiry
from app.models.inventory import InventoryMovement, InventorySetting
from app.models.invoice import Invoice, InvoiceItem, InvoicePayment
from app.models.notification import Notification
from app.models.order import Order, OrderItem
from app.models.review import Review, ReviewToken
from app.models.storefront import StorefrontAnalyticsEvent, StorefrontSettings
from app.models.support import SupportMessage, SupportTicket
from app.models.user import AuthToken, User, UserSession

__all__ = [
    "AIGeneratedContent",
    "AIUsageLog",
    "AuditLog",
    "AuthToken",
    "Base",
    "BillingHistory",
    "Business",
    "BusinessCategory",
    "BusinessInsight",
    "BusinessMember",
    "BusinessSubscription",
    "Customer",
    "CustomerConsent",
    "Enquiry",
    "FestivalCalendarEntry",
    "InventoryMovement",
    "InventorySetting",
    "Invoice",
    "InvoiceItem",
    "InvoicePayment",
    "MarketingCampaign",
    "Notification",
    "Order",
    "OrderItem",
    "PaymentTransaction",
    "PaymentWebhookEvent",
    "PlanEntitlement",
    "Product",
    "ProductCategory",
    "ProductImage",
    "Review",
    "ReviewToken",
    "StorefrontAnalyticsEvent",
    "StorefrontSettings",
    "SubscriptionAuditLog",
    "SubscriptionPlan",
    "SupportMessage",
    "SupportTicket",
    "User",
    "UserSession",
]
