"""Shared short-lived abuse counters; no raw IP retention."""

import sqlalchemy as sa

from alembic import op

revision = "batch2_risk_counters"
down_revision = "batch2_challenges"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "security_counters",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("count", sa.BigInteger(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("throttle_until", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("count >= 0"),
    )
    op.create_index("ix_security_counters_expires_at", "security_counters", ["expires_at"])


def downgrade():
    op.drop_table("security_counters")
