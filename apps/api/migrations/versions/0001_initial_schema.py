"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-05-14
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "suppliers",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("contact_email", sa.String(255), nullable=False, server_default=""),
        sa.Column("contact_phone", sa.String(64), nullable=False, server_default=""),
        sa.Column("product_categories", sa.Text, nullable=False, server_default="[]"),
        sa.Column("min_order_qty", sa.Float, nullable=False, server_default="0"),
        sa.Column("max_order_qty", sa.Float, nullable=False, server_default="0"),
        sa.Column("lead_time_days", sa.Integer, nullable=False, server_default="0"),
        sa.Column("tier", sa.String(16), nullable=False, server_default="standard"),
        sa.Column("reliability_score", sa.Float, nullable=False, server_default="50"),
        sa.Column("avg_margin_pct", sa.Float, nullable=False, server_default="15"),
        sa.Column("active", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "deals",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("stage", sa.String(32), nullable=False, server_default="prospecting", index=True),
        sa.Column("company", sa.String(255), nullable=False),
        sa.Column("contact_name", sa.String(255), nullable=False, server_default=""),
        sa.Column("contact_email", sa.String(255), nullable=False, server_default=""),
        sa.Column("contact_phone", sa.String(64), nullable=False, server_default=""),
        sa.Column("product_category", sa.String(255), nullable=False, server_default=""),
        sa.Column("product_description", sa.Text, nullable=False, server_default=""),
        sa.Column("quantity", sa.Float, nullable=False, server_default="0"),
        sa.Column("quantity_unit", sa.String(32), nullable=False, server_default=""),
        sa.Column("urgency", sa.String(16), nullable=False, server_default="medium"),
        sa.Column("payment_capability", sa.String(16), nullable=False, server_default="unknown"),
        sa.Column("estimated_budget_usd", sa.Float, nullable=False, server_default="0"),
        sa.Column("source", sa.String(64), nullable=False, server_default=""),
        sa.Column("raw_signal", sa.Text, nullable=False, server_default=""),
        sa.Column("lead_score_total", sa.Float, nullable=False, server_default="0"),
        sa.Column("lead_score_qualified", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("selected_supplier_id", sa.String(36), sa.ForeignKey("suppliers.id"), nullable=True),
        sa.Column("negotiation_notes", sa.Text, nullable=False, server_default=""),
        sa.Column("revenue_usd", sa.Float, nullable=False, server_default="0"),
        sa.Column("broker_margin_usd", sa.Float, nullable=False, server_default="0"),
        sa.Column("loss_reason", sa.String(512), nullable=False, server_default=""),
        sa.Column("team_name", sa.String(128), nullable=False, server_default="", index=True),
        sa.Column("assigned_agent", sa.String(128), nullable=False, server_default=""),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "deal_events",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("deal_id", sa.String(36), sa.ForeignKey("deals.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("detail", sa.Text, nullable=False, server_default=""),
        sa.Column("actor", sa.String(128), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "quotations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("deal_id", sa.String(36), sa.ForeignKey("deals.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("unit_price_usd", sa.Float, nullable=False),
        sa.Column("quantity", sa.Float, nullable=False),
        sa.Column("supplier_cost_usd", sa.Float, nullable=False),
        sa.Column("total_price_usd", sa.Float, nullable=False),
        sa.Column("broker_margin_usd", sa.Float, nullable=False),
        sa.Column("margin_pct", sa.Float, nullable=False),
        sa.Column("valid_days", sa.Integer, nullable=False, server_default="7"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "supplier_matches",
        sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("deal_id", sa.String(36), sa.ForeignKey("deals.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("supplier_id", sa.String(36), sa.ForeignKey("suppliers.id"), nullable=False, index=True),
        sa.Column("match_score", sa.Float, nullable=False),
        sa.Column("category_score", sa.Float, nullable=False, server_default="0"),
        sa.Column("qty_score", sa.Float, nullable=False, server_default="0"),
        sa.Column("reliability_score", sa.Float, nullable=False, server_default="0"),
        sa.Column("tier_bonus", sa.Float, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("supplier_matches")
    op.drop_table("quotations")
    op.drop_table("deal_events")
    op.drop_table("deals")
    op.drop_table("suppliers")
