"""Internal business referral pilot and immutable subscription-credit ledger."""

import sqlalchemy as sa

from alembic import op

revision = "batch2_referrals"
down_revision = "batch2_custom_sectors"
branch_labels = None
depends_on = None


def entity():
    return [
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade():
    op.create_table(
        "referral_policy",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("credit_minor", sa.BigInteger(), nullable=False),
        sa.Column("minimum_payment_minor", sa.BigInteger(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "id = 1 AND credit_minor > 0 AND minimum_payment_minor >= credit_minor AND version > 0"
        ),
    )
    op.create_table(
        "referral_codes",
        *entity(),
        sa.Column(
            "business_id", sa.Uuid(), sa.ForeignKey("businesses.id"), nullable=False, unique=True
        ),
        sa.Column("code", sa.String(24), nullable=False, unique=True),
    )
    op.create_table(
        "referrals",
        *entity(),
        sa.Column("referrer_id", sa.Uuid(), sa.ForeignKey("businesses.id"), nullable=False),
        sa.Column(
            "referred_id", sa.Uuid(), sa.ForeignKey("businesses.id"), nullable=False, unique=True
        ),
        sa.Column("code_id", sa.Uuid(), sa.ForeignKey("referral_codes.id"), nullable=False),
        sa.Column("credit_minor", sa.BigInteger(), nullable=False),
        sa.Column("minimum_payment_minor", sa.BigInteger(), nullable=False),
        sa.Column("policy_version", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(20), nullable=False),
        sa.Column(
            "qualifying_payment_id",
            sa.Uuid(),
            sa.ForeignKey("payments.id"),
            nullable=True,
            unique=True,
        ),
        sa.Column("payment_hmac", sa.String(64), nullable=True, unique=True),
        sa.Column("identity_check", sa.String(300), nullable=False),
        sa.CheckConstraint(
            "referrer_id != referred_id AND credit_minor > 0 AND minimum_payment_minor >= credit_minor"
        ),
        sa.CheckConstraint("state IN ('attributed','granted','applied','cancelled','reversed')"),
    )
    op.create_table(
        "referral_credits",
        *entity(),
        sa.Column("referral_id", sa.Uuid(), sa.ForeignKey("referrals.id"), nullable=False),
        sa.Column("business_id", sa.Uuid(), sa.ForeignKey("businesses.id"), nullable=False),
        sa.Column("kind", sa.String(12), nullable=False),
        sa.Column("amount_minor", sa.BigInteger(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reference", sa.String(300), nullable=False),
        sa.UniqueConstraint("referral_id", "kind"),
        sa.CheckConstraint(
            "(kind = 'grant' AND amount_minor > 0) OR (kind IN ('apply','reverse') AND amount_minor < 0)"
        ),
    )
    op.execute(
        "CREATE FUNCTION strivx_referral_credit_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'referral credit ledger immutable'; END $$"
    )
    op.execute(
        "CREATE TRIGGER referral_credit_immutable BEFORE UPDATE OR DELETE ON referral_credits FOR EACH ROW EXECUTE FUNCTION strivx_referral_credit_immutable()"
    )


def downgrade():
    op.execute("DROP TRIGGER referral_credit_immutable ON referral_credits")
    op.execute("DROP FUNCTION strivx_referral_credit_immutable()")
    for table in ["referral_credits", "referrals", "referral_codes", "referral_policy"]:
        op.drop_table(table)
