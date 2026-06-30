"""Add pgvector embeddings to legal chunks.

Revision ID: 0002_add_legal_chunk_embeddings
Revises: 0001_initial_schema
Create Date: 2026-04-26 00:00:00
"""

from collections.abc import Sequence

from alembic import op
from pgvector.sqlalchemy import Vector
import sqlalchemy as sa


revision: str = "0002_add_legal_chunk_embeddings"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column("legal_chunks", sa.Column("embedding", Vector(384), nullable=True))


def downgrade() -> None:
    op.drop_column("legal_chunks", "embedding")
