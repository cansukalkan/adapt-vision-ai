"""Worker kalp atışı: ajan sürecinin açık olup olmadığını ekranda göstermek için.

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-15
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "workers",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("pid", sa.Integer()),
        sa.Column("current_job_id", sa.String(64)),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("clock_timestamp()")),
        sa.CheckConstraint("status IN ('idle', 'busy', 'stopped')", name="ck_workers_status"),
    )


def downgrade() -> None:
    op.drop_table("workers")
