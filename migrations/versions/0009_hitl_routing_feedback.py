"""İnsan döngüde (DEC-018): otomatik karar durumu ve bellek bankası aday kuyruğu.

- ``cases.status``: "auto_decided" eklenir (net vaka otomatik karar alır).
- ``bank_candidates``: insanın "reddet: aslında sağlam" dediği görüntüler. İkinci bir insan
  onayından sonra bellek bankasına eklenir (banka güncelleme işi).

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")
OLD = ("created", "queued", "analyzing", "awaiting_review", "analyzed", "failed", "cancelled",
       "approved", "rejected", "needs_evidence")
NEW = (*OLD, "auto_decided")


def _in(values) -> str:
    return "status IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def upgrade() -> None:
    op.drop_constraint("ck_cases_status", "cases", type_="check")
    op.create_check_constraint("ck_cases_status", "cases", _in(NEW))
    op.create_table(
        "bank_candidates",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("case_id", sa.String(64), sa.ForeignKey("cases.id", ondelete="CASCADE"),
                  nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("image_path", sa.Text(), nullable=False),
        sa.Column("partition", sa.String(32)),
        sa.Column("score", sa.Float()),
        sa.Column("threshold", sa.Float()),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("note", sa.Text()),
        sa.Column("result", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(_in(("pending", "approved", "declined", "applied", "failed")),
                           name="ck_bank_candidates_status"),
        sa.UniqueConstraint("case_id", name="uq_bank_candidates_case"),
    )
    op.create_index("ix_bank_candidates_status", "bank_candidates", ["status"])


def downgrade() -> None:
    op.drop_index("ix_bank_candidates_status", table_name="bank_candidates")
    op.drop_table("bank_candidates")
    op.execute("UPDATE cases SET status = 'awaiting_review' WHERE status = 'auto_decided'")
    op.drop_constraint("ck_cases_status", "cases", type_="check")
    op.create_check_constraint("ck_cases_status", "cases", _in(OLD))
