"""İlk şema: kaynak, görüntü, vaka, oturum, iş ve olay tabloları.

Revision ID: 0001
Revises:
Create Date: 2026-11-15
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")  # satırın gerçek yazılma anı (UTC, timestamptz)


def upgrade() -> None:
    op.create_table(
        "sources",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("uri", sa.Text(), nullable=False),
        sa.Column("license_id", sa.String(64), nullable=False),
        sa.Column("access_scope", sa.String(32), nullable=False),
        sa.Column("source_version", sa.String(128), nullable=False),
        sa.Column("attribution", sa.Text(), nullable=False),
        sa.Column("acquired_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
    )
    op.create_table(
        "assets",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("sources.id"), nullable=False),
        sa.Column("raw_uri", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("mime", sa.String(64), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("group_id", sa.String(64), nullable=False),
        sa.Column("asset_type", sa.String(16), nullable=False),
        sa.Column("category", sa.String(64)),
        sa.Column("official_split", sa.String(16)),
        sa.Column("defect_type", sa.String(64)),
        sa.Column("is_anomaly", sa.Boolean()),
        sa.Column("mask_uri", sa.Text()),
        sa.Column("source_path", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.UniqueConstraint("source_id", "sha256", "raw_uri", name="uq_assets_source_sha_uri"),
        sa.CheckConstraint("asset_type IN ('image', 'mask')", name="ck_assets_type"),
        sa.CheckConstraint("char_length(sha256) = 64", name="ck_assets_sha256_len"),
        sa.CheckConstraint("width > 0 AND height > 0", name="ck_assets_dimensions"),
    )
    op.create_table(
        "cases",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("asset_id", sa.String(64), sa.ForeignKey("assets.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("status", sa.String(16), nullable=False, server_default="created"),
        sa.Column("idempotency_key", sa.String(128), unique=True),
        sa.Column("request_hash", sa.String(64)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint(
            "status IN ('created', 'queued', 'analyzing', 'analyzed', 'failed', 'cancelled')",
            name="ck_cases_status",
        ),
    )
    op.create_table(
        "sessions",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("time_limit_seconds", sa.Integer(), nullable=False,
                  server_default=sa.text("3600")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("ended_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('active', 'paused', 'closed')", name="ck_sessions_status"),
        sa.CheckConstraint("time_limit_seconds > 0 AND time_limit_seconds <= 3600",
                           name="ck_sessions_time_limit"),
    )
    op.create_table(
        "jobs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("kind", sa.String(64), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="queued"),
        sa.Column("case_id", sa.String(64), sa.ForeignKey("cases.id")),
        sa.Column("session_id", sa.String(64), sa.ForeignKey("sessions.id")),
        sa.Column("payload", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'{}'::jsonb")),
        sa.Column("lease_owner", sa.String(128)),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint(
            "status IN ('queued', 'running', 'paused', 'completed', 'failed', 'cancelled', "
            "'interrupted')",
            name="ck_jobs_status",
        ),
    )
    op.create_table(
        "events",
        sa.Column("seq", sa.BigInteger(), sa.Identity(always=True), primary_key=True),
        sa.Column("event_id", sa.String(64), nullable=False, unique=True),
        sa.Column("schema_version", sa.String(16), nullable=False),
        sa.Column("trace_id", sa.String(64), nullable=False),
        sa.Column("session_id", sa.String(64)),
        sa.Column("run_id", sa.String(64)),
        sa.Column("task_id", sa.String(64)),
        sa.Column("role_id", sa.String(64)),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32)),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("progress", postgresql.JSONB()),
        sa.Column("artifact_refs", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'[]'::jsonb")),
        sa.Column("cost_delta", postgresql.JSONB()),
        sa.Column("error_code", sa.String(64)),
        sa.Column("mode", sa.String(16), nullable=False, server_default="live"),
        sa.CheckConstraint("mode IN ('live', 'replay', 'synthetic')", name="ck_events_mode"),
    )
    op.create_index("ix_events_trace_seq", "events", ["trace_id", "seq"])


def downgrade() -> None:
    op.drop_index("ix_events_trace_seq", table_name="events")
    for table in ("events", "jobs", "sessions", "cases", "assets", "sources"):
        op.drop_table(table)
