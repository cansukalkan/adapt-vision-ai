"""Veri sağlığı, veri sürümleri, deney kampanyaları ve oturum süresi.

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-15
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")
JSONB_EMPTY = sa.text("'{}'::jsonb")


def upgrade() -> None:
    op.create_table(
        "health_runs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("rules_version", sa.String(64), nullable=False),
        sa.Column("split_sha256", sa.String(64), nullable=False),
        sa.Column("summary", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
    )
    op.create_table(
        "quality_issues",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("run_id", sa.String(64), sa.ForeignKey("health_runs.id"), nullable=False),
        sa.Column("image_path", sa.Text(), nullable=False),
        sa.Column("partition", sa.String(16), nullable=False),
        sa.Column("issue_type", sa.String(32), nullable=False),
        sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("disposition", sa.String(16), nullable=False),
        sa.Column("measurement", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint("severity IN ('info', 'warning', 'blocking')",
                           name="ck_quality_issues_severity"),
        sa.CheckConstraint("disposition IN ('flagged', 'quarantined', 'accepted')",
                           name="ck_quality_issues_disposition"),
    )
    op.create_index("ix_quality_issues_run", "quality_issues", ["run_id"])
    op.create_table(
        "dataset_versions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("parent_id", sa.String(64), sa.ForeignKey("dataset_versions.id")),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("params", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("code_version", sa.String(128), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.UniqueConstraint("kind", "source_sha256", "code_version", name="uq_dataset_versions"),
    )
    op.create_table(
        "campaigns",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("policy", sa.String(32), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("condition", sa.String(32), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("catalog_id", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.id")),
        sa.Column("session_id", sa.String(64), sa.ForeignKey("sessions.id")),
        sa.Column("baseline", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("incumbent", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("plan", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'[]'::jsonb")),
        sa.Column("spent", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("stop_reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint("status IN ('queued', 'running', 'paused', 'completed', 'failed', "
                           "'stopped')", name="ck_campaigns_status"),
    )
    op.create_table(
        "campaign_candidates",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("campaign_id", sa.String(64), sa.ForeignKey("campaigns.id"), nullable=False),
        sa.Column("step_index", sa.Integer(), nullable=False),
        sa.Column("action_id", sa.String(64), nullable=False),
        sa.Column("family", sa.String(16), nullable=False),
        sa.Column("decision", sa.String(16), nullable=False),
        sa.Column("auroc", sa.Float()),
        sa.Column("clean_auroc", sa.Float()),
        sa.Column("delta", sa.Float()),
        sa.Column("cost", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.UniqueConstraint("campaign_id", "step_index", name="uq_campaign_candidates_step"),
        sa.CheckConstraint("decision IN ('accepted', 'rejected', 'failed', 'skipped')",
                           name="ck_campaign_candidates_decision"),
    )
    op.add_column("sessions", sa.Column("paused_at", sa.DateTime(timezone=True)))
    op.add_column("sessions", sa.Column("paused_seconds", sa.Integer(), nullable=False,
                                        server_default=sa.text("0")))
    op.add_column("sessions", sa.Column("note", sa.Text()))


def downgrade() -> None:
    op.drop_column("sessions", "note")
    op.drop_column("sessions", "paused_seconds")
    op.drop_column("sessions", "paused_at")
    op.drop_table("campaign_candidates")
    op.drop_table("campaigns")
    op.drop_table("dataset_versions")
    op.drop_index("ix_quality_issues_run", table_name="quality_issues")
    op.drop_table("quality_issues")
    op.drop_table("health_runs")
