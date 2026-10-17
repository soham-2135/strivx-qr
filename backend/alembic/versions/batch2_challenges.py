"""Store only HMACs for short-lived Turnstile replay protection."""

import sqlalchemy as sa

from alembic import op

revision = "batch2_challenges"
down_revision = "batch2_daily_quotas"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "challenge_tokens",
        sa.Column("token_hmac", sa.String(64), primary_key=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_challenge_tokens_expires_at", "challenge_tokens", ["expires_at"])


def downgrade():
    op.drop_table("challenge_tokens")
