"""Verified payment financial fields are immutable, including when voided."""

from alembic import op

revision = "payment_invariants"
down_revision = "3f15aef89592"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE FUNCTION strivx_payment_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
      IF TG_OP = 'DELETE' THEN RAISE EXCEPTION 'payment history cannot be deleted'; END IF;
      IF OLD.status = 'void' THEN RAISE EXCEPTION 'void payment immutable'; END IF;
      IF OLD.status = 'verified' THEN
        IF NEW.status != 'void' OR length(trim(coalesce(NEW.void_reason,''))) = 0
          OR ROW(NEW.business_id,NEW.plan_id,NEW.amount_minor,NEW.currency,NEW.paid_at,NEW.method,NEW.external_reference,NEW.notes,NEW.recorded_by,NEW.verified_by,NEW.verified_at)
          IS DISTINCT FROM ROW(OLD.business_id,OLD.plan_id,OLD.amount_minor,OLD.currency,OLD.paid_at,OLD.method,OLD.external_reference,OLD.notes,OLD.recorded_by,OLD.verified_by,OLD.verified_at)
        THEN RAISE EXCEPTION 'verified payment immutable'; END IF;
      END IF;
      RETURN NEW; END $$""")
    op.execute(
        "CREATE TRIGGER verified_payment_immutable BEFORE UPDATE OR DELETE ON payments FOR EACH ROW EXECUTE FUNCTION strivx_payment_immutable()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER verified_payment_immutable ON payments")
    op.execute("DROP FUNCTION strivx_payment_immutable()")
