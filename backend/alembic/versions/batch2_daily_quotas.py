"""Add success reservations without changing monthly attempt history."""

import sqlalchemy as sa

from alembic import op

revision = "batch2_daily_quotas"
down_revision = "payment_invariants"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "global_daily_budget",
        sa.Column("pending_requests", sa.BigInteger(), nullable=False, server_default="0"),
    )
    op.add_column(
        "global_daily_budget",
        sa.Column("successful_requests", sa.BigInteger(), nullable=False, server_default="0"),
    )
    op.create_check_constraint(
        "global_success_nonnegative",
        "global_daily_budget",
        "pending_requests >= 0 AND successful_requests >= 0",
    )
    op.add_column("idempotency_keys", sa.Column("quota_date", sa.Date(), nullable=True))
    op.create_table(
        "business_daily_quota",
        sa.Column("business_id", sa.Uuid(), sa.ForeignKey("businesses.id"), primary_key=True),
        sa.Column("date", sa.Date(), primary_key=True),
        sa.Column("pending_requests", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("successful_requests", sa.BigInteger(), nullable=False, server_default="0"),
        sa.CheckConstraint(
            "pending_requests >= 0 AND successful_requests >= 0",
            name="business_success_nonnegative",
        ),
    )
    # Historical usage remains authoritative; never reset today's existing successes.
    op.execute(
        "INSERT INTO global_daily_budget (date,reserved_calls,pending_requests,successful_requests) SELECT date,0,0,sum(generation_successes) FROM usage_daily GROUP BY date ON CONFLICT (date) DO UPDATE SET successful_requests=EXCLUDED.successful_requests"
    )
    op.execute(
        "INSERT INTO business_daily_quota (business_id,date,pending_requests,successful_requests) SELECT business_id,date,0,generation_successes FROM usage_daily"
    )


def downgrade():
    op.drop_table("business_daily_quota")
    op.drop_column("idempotency_keys", "quota_date")
    op.drop_constraint("global_success_nonnegative", "global_daily_budget", type_="check")
    op.drop_column("global_daily_budget", "successful_requests")
    op.drop_column("global_daily_budget", "pending_requests")
