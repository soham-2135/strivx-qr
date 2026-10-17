"""Extend existing data-driven categories, preserving the five seeded sectors."""

import sqlalchemy as sa

from alembic import op

revision = "batch2_custom_sectors"
down_revision = "batch2_customer_sessions"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "categories", sa.Column("description", sa.String(500), nullable=False, server_default="")
    )
    op.add_column(
        "categories",
        sa.Column("attributes", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json")),
    )
    op.add_column(
        "categories", sa.Column("guidance", sa.String(500), nullable=False, server_default="")
    )
    op.add_column(
        "categories",
        sa.Column("is_custom", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "sector_suggestion_usage",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.CheckConstraint("attempts >= 0"),
    )


def downgrade():
    op.drop_table("sector_suggestion_usage")
    for name in ["is_custom", "guidance", "attributes", "description"]:
        op.drop_column("categories", name)
