"""Tek seferlik final değerlendirme kaydı (DEC-008 Karar 5).

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-16
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")


def upgrade() -> None:
    op.create_table(
        "final_runs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("package_id", sa.String(64), nullable=False),
        # Aynı dondurulmuş paket ikinci kez çalıştırılamaz.
        sa.Column("package_sha256", sa.String(64), nullable=False, unique=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("results", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'{}'::jsonb")),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('running', 'completed', 'failed')",
                           name="ck_final_runs_status"),
    )


def downgrade() -> None:
    op.drop_table("final_runs")
