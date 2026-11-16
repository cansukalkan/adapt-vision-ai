"""Kampanyalarda protokol kimliği ve tek seferlik dev_confirm doğrulamaları (DEC-007).

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-16
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")
JSONB_EMPTY = sa.text("'{}'::jsonb")


def upgrade() -> None:
    op.add_column("campaigns", sa.Column("protocol_id", sa.String(64)))
    op.create_index("ix_campaigns_protocol", "campaigns", ["protocol_id"])
    op.create_table(
        "confirmations",
        sa.Column("id", sa.String(64), primary_key=True),
        # Aynı doğrulama ikinci kez yazılamaz: "protokol|tür|kampanya ya da koşul:seed".
        sa.Column("confirm_key", sa.String(160), nullable=False, unique=True),
        sa.Column("protocol_id", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("campaign_id", sa.String(64), sa.ForeignKey("campaigns.id")),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("condition", sa.String(32), nullable=False),
        sa.Column("seed", sa.Integer(), nullable=False),
        sa.Column("config", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("result", postgresql.JSONB(), nullable=False, server_default=JSONB_EMPTY),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.CheckConstraint("kind IN ('baseline', 'campaign')", name="ck_confirmations_kind"),
    )


def downgrade() -> None:
    op.drop_table("confirmations")
    op.drop_index("ix_campaigns_protocol", table_name="campaigns")
    op.drop_column("campaigns", "protocol_id")
