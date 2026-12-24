"""Phase 4 intelligence: inventory, notifications, AI usage/drafts, campaigns, festivals, insights.

Revision ID: 20261224_0003
Revises: 20261224_0002
Create Date: 2026-12-24 11:20:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261224_0003"
down_revision: Union[str, None] = "20261224_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _json_type() -> sa.JSON:
    return sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.add_column(sa.Column("stock_deducted", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("stock_restored", sa.Boolean(), nullable=False, server_default=sa.false()))

    op.create_table(
        "inventory_settings",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("opening_stock", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("reorder_quantity", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("allow_negative_stock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("supplier_name", sa.String(length=160), nullable=True),
        sa.Column("supplier_phone", sa.String(length=24), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("opening_stock >= 0", name="ck_inv_settings_opening_non_neg"),
        sa.CheckConstraint("reorder_quantity >= 0", name="ck_inv_settings_reorder_non_neg"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("business_id", "product_id", name="uq_inventory_settings_biz_prod"),
    )

    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("related_order_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("movement_type", sa.String(length=32), nullable=False),
        sa.Column("previous_quantity", sa.Integer(), nullable=False),
        sa.Column("quantity_change", sa.Integer(), nullable=False),
        sa.Column("new_quantity", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "movement_type IN ('initial_stock', 'purchase', 'sale', 'return', 'damage', 'manual_adjustment')",
            name="ck_inventory_movements_type",
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["related_order_id"], ["orders.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_inventory_movements_biz_prod_created",
        "inventory_movements",
        ["business_id", "product_id", "created_at"],
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("entity_type", sa.String(length=40), nullable=True),
        sa.Column("entity_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_dismissed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "category IN ('low_stock', 'out_of_stock', 'new_enquiry', 'new_order', 'order_status', 'reminder', 'insight')",
            name="ck_notifications_category",
        ),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_notifications_biz_read_created", "notifications", ["business_id", "is_read", "created_at"])

    op.create_table(
        "ai_usage_logs",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("feature", sa.String(length=48), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=80), nullable=True),
        sa.Column("language", sa.String(length=8), nullable=False, server_default="en"),
        sa.Column("estimated_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("latency_ms", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_ai_usage_logs_biz_created", "ai_usage_logs", ["business_id", "created_at"])
    op.create_index("ix_ai_usage_logs_status", "ai_usage_logs", ["status"])

    op.create_table(
        "ai_generated_contents",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("product_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("content_type", sa.String(length=48), nullable=False),
        sa.Column("platform", sa.String(length=32), nullable=False, server_default="whatsapp"),
        sa.Column("tone", sa.String(length=32), nullable=False, server_default="friendly"),
        sa.Column("language", sa.String(length=8), nullable=False, server_default="en"),
        sa.Column("title", sa.String(length=180), nullable=True),
        sa.Column("prompt_summary", sa.String(length=300), nullable=True),
        sa.Column("content_text", sa.Text(), nullable=False),
        sa.Column("is_saved_draft", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("provider", sa.String(length=32), nullable=False, server_default="unknown"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("language IN ('en', 'mr', 'hi')", name="ck_ai_content_language"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_ai_generated_contents_biz_created", "ai_generated_contents", ["business_id", "created_at"])

    op.create_table(
        "marketing_campaigns",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("occasion", sa.String(length=120), nullable=True),
        sa.Column("language", sa.String(length=8), nullable=False, server_default="en"),
        sa.Column("platform", sa.String(length=32), nullable=False, server_default="whatsapp"),
        sa.Column("message_draft", sa.Text(), nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('draft', 'scheduled', 'archived')", name="ck_campaigns_status"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_marketing_campaigns_biz_date", "marketing_campaigns", ["business_id", "scheduled_date"])

    op.create_table(
        "festival_calendar_entries",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("name_en", sa.String(length=120), nullable=False),
        sa.Column("name_mr", sa.String(length=120), nullable=False),
        sa.Column("name_hi", sa.String(length=120), nullable=False),
        sa.Column("typical_month", sa.Integer(), nullable=False),
        sa.Column("configured_date", sa.Date(), nullable=True),
        sa.Column("is_date_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_lunar_calendar", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("campaign_idea_en", sa.Text(), nullable=False),
        sa.Column("campaign_idea_mr", sa.Text(), nullable=False),
        sa.Column("campaign_idea_hi", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug", name="uq_festival_calendar_slug"),
    )
    op.create_index("ix_festival_calendar_entries_slug", "festival_calendar_entries", ["slug"], unique=True)

    op.create_table(
        "business_insights",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("business_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("insight_key", sa.String(length=120), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("recommendation", sa.Text(), nullable=False),
        sa.Column("date_range_label", sa.String(length=80), nullable=False),
        sa.Column("supporting_metric", _json_type(), nullable=True),
        sa.Column("source", sa.String(length=24), nullable=False, server_default="rules"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('active', 'useful', 'dismissed')", name="ck_insights_status"),
        sa.ForeignKeyConstraint(["business_id"], ["businesses.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_business_insights_biz_status", "business_insights", ["business_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_business_insights_biz_status", table_name="business_insights")
    op.drop_table("business_insights")
    op.drop_index("ix_festival_calendar_entries_slug", table_name="festival_calendar_entries")
    op.drop_table("festival_calendar_entries")
    op.drop_index("ix_marketing_campaigns_biz_date", table_name="marketing_campaigns")
    op.drop_table("marketing_campaigns")
    op.drop_index("ix_ai_generated_contents_biz_created", table_name="ai_generated_contents")
    op.drop_table("ai_generated_contents")
    op.drop_index("ix_ai_usage_logs_status", table_name="ai_usage_logs")
    op.drop_index("ix_ai_usage_logs_biz_created", table_name="ai_usage_logs")
    op.drop_table("ai_usage_logs")
    op.drop_index("ix_notifications_biz_read_created", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_inventory_movements_biz_prod_created", table_name="inventory_movements")
    op.drop_table("inventory_movements")
    op.drop_table("inventory_settings")
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_column("stock_restored")
        batch_op.drop_column("stock_deducted")
