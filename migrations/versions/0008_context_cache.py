"""Bağlam önbelleği (CAG, DEC-011 §5).

Kanıt sorgularının sonuçları, dizin sürümü + sorgu anahtarıyla saklanır. Dizin (koleksiyon)
değişince anahtar değişir; eski kayıt kullanılmaz.

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-17
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

NOW = sa.text("clock_timestamp()")


def upgrade() -> None:
    op.create_table(
        "context_cache",
        sa.Column("cache_key", sa.String(64), primary_key=True),
        sa.Column("index_version", sa.String(96), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("results", postgresql.JSONB(), nullable=False,
                  server_default=sa.text("'[]'::jsonb")),
        sa.Column("hits", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=NOW),
        sa.Column("last_hit_at", sa.DateTime(timezone=True)),
    )
    op.create_index("ix_context_cache_version", "context_cache", ["index_version"])


def downgrade() -> None:
    op.drop_index("ix_context_cache_version", table_name="context_cache")
    op.drop_table("context_cache")
