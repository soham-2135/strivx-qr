"""Protect immutable routing and append-only audit records."""

from alembic import op

revision = "phase2_invariants"
down_revision = "7220ecb0bc62"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""CREATE FUNCTION strivx_immutable_slug() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
      IF NEW.public_slug IS DISTINCT FROM OLD.public_slug THEN RAISE EXCEPTION 'immutable slug'; END IF;
      RETURN NEW; END $$""")
    op.execute(
        "CREATE TRIGGER immutable_slug BEFORE UPDATE ON businesses FOR EACH ROW EXECUTE FUNCTION strivx_immutable_slug()"
    )
    op.execute("""CREATE FUNCTION strivx_append_only_audit() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN
      IF TG_OP = 'DELETE' AND current_setting('strivx.retention', true) = 'on' AND OLD.created_at < now() - interval '24 months' THEN RETURN OLD; END IF;
      RAISE EXCEPTION 'append only audit'; END $$""")
    op.execute(
        "CREATE TRIGGER append_only_audit BEFORE UPDATE OR DELETE ON audit_logs FOR EACH ROW EXECUTE FUNCTION strivx_append_only_audit()"
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER append_only_audit ON audit_logs")
    op.execute("DROP FUNCTION strivx_append_only_audit()")
    op.execute("DROP TRIGGER immutable_slug ON businesses")
    op.execute("DROP FUNCTION strivx_immutable_slug()")
