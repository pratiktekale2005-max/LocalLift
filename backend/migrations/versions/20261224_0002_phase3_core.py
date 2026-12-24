"""Phase 3 core business platform tables.

Revision ID: 20261224_0002
Revises: 20261224_0001
Create Date: 2026-12-24 11:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261224_0002"
down_revision: Union[str, None] = "20261224_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "product_categories",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("business_id", "slug", name="uq_product_categories_business_slug"),
    )
    op.create_index("ix_product_categories_business_sort", "product_categories", ["business_id", "sort_order"])

    op.create_table(
        "products",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("category_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=180), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("original_price", sa.Numeric(12, 2), nullable=True),
        sa.Column("sku", sa.String(length=80), nullable=True),
        sa.Column("stock_quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("low_stock_threshold", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("primary_image_url", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('active', 'draft', 'out_of_stock')", name="ck_products_status"),
        sa.CheckConstraint("price >= 0", name="ck_products_price_non_neg"),
        sa.CheckConstraint("original_price IS NULL OR original_price >= 0", name="ck_products_original_price_non_neg"),
        sa.CheckConstraint("stock_quantity >= 0", name="ck_products_stock_non_neg"),
        sa.CheckConstraint("low_stock_threshold >= 0", name="ck_products_low_stock_non_neg"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["category_id"], ["product_categories.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_products_business_status", "products", ["business_id", "status"])
    op.create_index("ix_products_business_category", "products", ["business_id", "category_id"])
    op.create_index("ix_products_business_featured", "products", ["business_id", "is_featured"])
    op.create_index(
        "uq_products_business_sku_not_null",
        "products",
        ["business_id", "sku"],
        unique=True,
        postgresql_where=sa.text("sku IS NOT NULL"),
        sqlite_where=sa.text("sku IS NOT NULL"),
    )

    op.create_table(
        "product_images",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("image_url", sa.String(length=500), nullable=False),
        sa.Column("alt_text", sa.String(length=200), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_product_images_product", "product_images", ["product_id", "sort_order"])
    op.create_index("ix_product_images_business", "product_images", ["business_id"])

    op.create_table(
        "customers",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("phone", sa.String(length=24), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("city", sa.String(length=100), nullable=True),
        sa.Column("source", sa.String(length=20), nullable=False, server_default="manual"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="lead"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("last_interaction_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_anonymised", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("source IN ('manual', 'enquiry', 'order', 'whatsapp')", name="ck_customers_source"),
        sa.CheckConstraint("status IN ('lead', 'active', 'inactive', 'anonymised')", name="ck_customers_status"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_customers_business_phone", "customers", ["business_id", "phone"])
    op.create_index("ix_customers_business_status", "customers", ["business_id", "status"])

    op.create_table(
        "customer_consents",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("customer_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("purpose", sa.String(length=32), nullable=False),
        sa.Column("granted", sa.Boolean(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False, server_default="dashboard"),
        sa.Column("note", sa.String(length=255), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "purpose IN ('enquiry_response', 'order_updates', 'marketing')",
            name="ck_customer_consents_purpose",
        ),
        sa.CheckConstraint(
            "source IN ('manual', 'storefront_form', 'dashboard')",
            name="ck_customer_consents_source",
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_customer_consents_customer_purpose",
        "customer_consents",
        ["customer_id", "purpose", "recorded_at"],
    )
    op.create_index("ix_customer_consents_business", "customer_consents", ["business_id"])

    op.create_table(
        "enquiries",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("customer_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("assigned_to_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("converted_order_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("phone", sa.String(length=24), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("subject", sa.String(length=180), nullable=True),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="new"),
        sa.Column("source", sa.String(length=20), nullable=False, server_default="storefront"),
        sa.Column("internal_notes", sa.Text(), nullable=True),
        sa.Column("consent_contact", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("consent_marketing", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("submission_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('new', 'contacted', 'converted', 'closed')", name="ck_enquiries_status"),
        sa.CheckConstraint("source IN ('storefront', 'whatsapp', 'manual')", name="ck_enquiries_source"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["assigned_to_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_enquiries_business_status_created", "enquiries", ["business_id", "status", "created_at"])
    op.create_index("ix_enquiries_fingerprint", "enquiries", ["business_id", "submission_fingerprint"])

    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("customer_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("enquiry_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("order_number", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("customer_name", sa.String(length=160), nullable=False),
        sa.Column("customer_phone", sa.String(length=24), nullable=False),
        sa.Column("customer_address", sa.Text(), nullable=True),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("discount_amount", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("total_amount", sa.Numeric(12, 2), nullable=False, server_default="0.00"),
        sa.Column("payment_mode", sa.String(length=40), nullable=False, server_default="manual_enquiry_only"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending', 'confirmed', 'processing', 'ready', 'completed', 'cancelled')",
            name="ck_orders_status",
        ),
        sa.CheckConstraint("subtotal >= 0", name="ck_orders_subtotal_non_neg"),
        sa.CheckConstraint("discount_amount >= 0", name="ck_orders_discount_non_neg"),
        sa.CheckConstraint("total_amount >= 0", name="ck_orders_total_non_neg"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["enquiry_id"], ["enquiries.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("business_id", "order_number", name="uq_orders_business_number"),
    )
    op.create_index("ix_orders_business_status_created", "orders", ["business_id", "status", "created_at"])

    op.create_table(
        "order_items",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("order_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("product_name_snapshot", sa.String(length=180), nullable=False),
        sa.Column("unit_price_snapshot", sa.Numeric(12, 2), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("line_total", sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_order_items_qty_pos"),
        sa.CheckConstraint("unit_price_snapshot >= 0", name="ck_order_items_price_non_neg"),
        sa.CheckConstraint("line_total >= 0", name="ck_order_items_total_non_neg"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"])

    op.create_table(
        "storefront_settings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("headline", sa.String(length=180), nullable=True),
        sa.Column("banner_url", sa.String(length=500), nullable=True),
        sa.Column("primary_color", sa.String(length=20), nullable=False, server_default="#2455D6"),
        sa.Column("custom_domain", sa.String(length=255), nullable=True),
        sa.Column("domain_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("show_prices", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("show_address", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("show_hours", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("enable_enquiries", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("seo_title", sa.String(length=160), nullable=True),
        sa.Column("seo_description", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("business_id", name="uq_storefront_settings_business"),
        sa.UniqueConstraint("custom_domain", name="uq_storefront_settings_custom_domain"),
    )

    op.create_table(
        "storefront_analytics_events",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("event_type", sa.String(length=32), nullable=False),
        sa.Column("visitor_hash", sa.String(length=64), nullable=True),
        sa.Column("event_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('storefront_view', 'product_view', 'whatsapp_click', 'call_click', 'enquiry_submit')",
            name="ck_storefront_events_type",
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_storefront_events_business_date",
        "storefront_analytics_events",
        ["business_id", "event_date", "event_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_storefront_events_business_date", table_name="storefront_analytics_events")
    op.drop_table("storefront_analytics_events")
    op.drop_table("storefront_settings")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_table("order_items")
    op.drop_index("ix_orders_business_status_created", table_name="orders")
    op.drop_table("orders")
    op.drop_index("ix_enquiries_fingerprint", table_name="enquiries")
    op.drop_index("ix_enquiries_business_status_created", table_name="enquiries")
    op.drop_table("enquiries")
    op.drop_index("ix_customer_consents_business", table_name="customer_consents")
    op.drop_index("ix_customer_consents_customer_purpose", table_name="customer_consents")
    op.drop_table("customer_consents")
    op.drop_index("ix_customers_business_status", table_name="customers")
    op.drop_index("ix_customers_business_phone", table_name="customers")
    op.drop_table("customers")
    op.drop_index("ix_product_images_business", table_name="product_images")
    op.drop_index("ix_product_images_product", table_name="product_images")
    op.drop_table("product_images")
    op.drop_index("uq_products_business_sku_not_null", table_name="products")
    op.drop_index("ix_products_business_featured", table_name="products")
    op.drop_index("ix_products_business_category", table_name="products")
    op.drop_index("ix_products_business_status", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_product_categories_business_sort", table_name="product_categories")
    op.drop_table("product_categories")
