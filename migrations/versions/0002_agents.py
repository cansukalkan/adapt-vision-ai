"""Ajan zinciri: adım sonuçları, tahminler, iş alanları, görev devri ve anlık bildirimler.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-15
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")
OLD_CASE_STATUSES = "('created', 'queued', 'analyzing', 'analyzed', 'failed', 'cancelled')"
NEW_CASE_STATUSES = (
    "('created', 'queued', 'analyzing', 'awaiting_review', 'analyzed', 'failed', 'cancelled')"
)


def upgrade() -> None:
    op.add_column("events", sa.Column("target_role_id", sa.String(64)))

    op.drop_constraint("ck_cases_status", "cases", type_="check")
    op.create_check_constraint("ck_cases_status", "cases", f"status IN {NEW_CASE_STATUSES}")

    op.add_column("jobs", sa.Column("dedupe_key", sa.String(128), unique=True))
    op.add_column("jobs", sa.Column("attempts", sa.Integer(), nullable=False,
                                    server_default=sa.text("0")))
    op.add_column("jobs", sa.Column("error_code", sa.String(64)))

    op.create_table(
        "agent_results",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.id"), nullable=False),
        sa.Column("case_id", sa.String(64), sa.ForeignKey("cases.id")),
        sa.Column("step", sa.String(64), nullable=False),
        sa.Column("role_id", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("output", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'{}'::jsonb")),
        sa.Column("duration_ms", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.UniqueConstraint("job_id", "step", name="uq_agent_results_job_step"),
        sa.CheckConstraint("status IN ('completed', 'failed', 'skipped')",
                           name="ck_agent_results_status"),
    )
    op.create_table(
        "predictions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("case_id", sa.String(64), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column("asset_id", sa.String(64), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("model_version", sa.String(128), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("normal_reference_max", sa.Float()),
        sa.Column("heatmap_uri", sa.Text()),
        sa.Column("overlay_uri", sa.Text()),
        sa.Column("details", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
    )

    # Olay yazıldığında (transaction commit edilince) dinleyenlere seq numarası bildirilir.
    op.execute("""
        CREATE FUNCTION adapt_notify_event() RETURNS trigger AS $$
        BEGIN
            PERFORM pg_notify('adapt_events', NEW.seq::text);
            RETURN NEW;
        END $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER events_notify AFTER INSERT ON events
        FOR EACH ROW EXECUTE FUNCTION adapt_notify_event();
    """)
    # Kuyruğa yeni iş girince (veya iş yeniden kuyruğa alınınca) worker uyandırılır.
    op.execute("""
        CREATE FUNCTION adapt_notify_job() RETURNS trigger AS $$
        BEGIN
            IF NEW.status = 'queued' THEN
                PERFORM pg_notify('adapt_jobs', NEW.id);
            END IF;
            RETURN NEW;
        END $$ LANGUAGE plpgsql;
    """)
    op.execute("""
        CREATE TRIGGER jobs_notify AFTER INSERT OR UPDATE OF status ON jobs
        FOR EACH ROW EXECUTE FUNCTION adapt_notify_job();
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS jobs_notify ON jobs")
    op.execute("DROP FUNCTION IF EXISTS adapt_notify_job()")
    op.execute("DROP TRIGGER IF EXISTS events_notify ON events")
    op.execute("DROP FUNCTION IF EXISTS adapt_notify_event()")
    op.drop_table("predictions")
    op.drop_table("agent_results")
    op.drop_column("jobs", "error_code")
    op.drop_column("jobs", "attempts")
    op.drop_column("jobs", "dedupe_key")
    op.drop_constraint("ck_cases_status", "cases", type_="check")
    op.create_check_constraint("ck_cases_status", "cases", f"status IN {OLD_CASE_STATUSES}")
    op.drop_column("events", "target_role_id")
