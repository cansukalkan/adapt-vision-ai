"""Ajan mesajları (needs §10.2), insan kararları ve insan kararı vaka durumları (DEC-005).

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-15
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")
JSONB_EMPTY = sa.text("'{}'::jsonb")
JSONB_LIST = sa.text("'[]'::jsonb")
OLD_CASE_STATUSES = ("created", "queued", "analyzing", "awaiting_review", "analyzed", "failed",
                     "cancelled")
NEW_CASE_STATUSES = OLD_CASE_STATUSES + ("approved", "rejected", "needs_evidence")


def upgrade() -> None:
    op.create_table(
        "agent_messages",
        sa.Column("message_id", sa.String(64), primary_key=True),
        sa.Column("trace_id", sa.String(64), nullable=False),
        sa.Column("job_id", sa.String(64), sa.ForeignKey("jobs.id")),
        sa.Column("case_id", sa.String(64), sa.ForeignKey("cases.id")),
        sa.Column("experiment_id", sa.String(64)),
        sa.Column("step", sa.String(64), nullable=False),
        sa.Column("role", sa.String(64), nullable=False),
        sa.Column("schema_version", sa.String(16), nullable=False),
        sa.Column("body", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("gate", sa.String(16), nullable=False),
        sa.Column("gate_notes", postgresql.JSONB(), nullable=False, server_default=JSONB_LIST),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.UniqueConstraint("job_id", "step", name="uq_agent_messages_job_step"),
        sa.CheckConstraint("gate IN ('accepted', 'corrected', 'rejected', 'fallback')",
                           name="ck_agent_messages_gate"),
    )
    op.create_index("ix_agent_messages_trace", "agent_messages", ["trace_id"])
    op.create_table(
        "human_reviews",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("case_id", sa.String(64), sa.ForeignKey("cases.id"), nullable=False),
        sa.Column("prediction_id", sa.String(64), sa.ForeignKey("predictions.id")),
        sa.Column("decision", sa.String(24), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("reviewer", sa.String(64), nullable=False, server_default="ürün sahibi"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint("decision IN ('approve', 'reject', 'needs_evidence')",
                           name="ck_human_reviews_decision"),
    )
    op.create_index("ix_human_reviews_case", "human_reviews", ["case_id"])
    op.drop_constraint("ck_cases_status", "cases", type_="check")
    op.create_check_constraint("ck_cases_status", "cases", f"status IN {NEW_CASE_STATUSES}")


def downgrade() -> None:
    op.execute("UPDATE cases SET status = 'analyzed' "
               "WHERE status IN ('approved', 'rejected', 'needs_evidence')")
    op.drop_constraint("ck_cases_status", "cases", type_="check")
    op.create_check_constraint("ck_cases_status", "cases", f"status IN {OLD_CASE_STATUSES}")
    op.drop_index("ix_human_reviews_case", table_name="human_reviews")
    op.drop_table("human_reviews")
    op.drop_index("ix_agent_messages_trace", table_name="agent_messages")
    op.drop_table("agent_messages")
