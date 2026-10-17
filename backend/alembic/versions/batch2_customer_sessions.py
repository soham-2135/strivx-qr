"""Anonymous abuse metadata, separate from administrator authentication."""

import sqlalchemy as sa

from alembic import op

revision = "batch2_customer_sessions"
down_revision = "batch2_risk_counters"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "customer_sessions",
        sa.Column("business_id", sa.Uuid(), sa.ForeignKey("businesses.id"), primary_key=True),
        sa.Column("token_hmac", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_customer_sessions_expires_at", "customer_sessions", ["expires_at"])


def downgrade():
    op.drop_table("customer_sessions")
