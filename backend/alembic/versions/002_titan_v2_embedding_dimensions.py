"""Align document embeddings with Titan Text Embeddings V2.

Revision ID: 002_titan_v2_embedding_dimensions
Revises: 001_initial
"""

from alembic import op
import sqlalchemy as sa


revision = "002_titan_v2_embedding_dimensions"
down_revision = "001_initial"
branch_labels = None
depends_on = None


def _ensure_empty_chunks() -> None:
    count = op.get_bind().execute(sa.text("SELECT count(*) FROM document_chunks")).scalar_one()
    if count:
        raise RuntimeError(
            "Cannot change embedding dimensions while document chunks exist. "
            "Re-embed the documents with Titan Text Embeddings V2 first."
        )


def upgrade() -> None:
    _ensure_empty_chunks()
    op.execute(
        "ALTER TABLE document_chunks "
        "ALTER COLUMN embedding TYPE vector(1024) USING embedding::vector(1024)"
    )


def downgrade() -> None:
    _ensure_empty_chunks()
    op.execute(
        "ALTER TABLE document_chunks "
        "ALTER COLUMN embedding TYPE vector(1536) USING embedding::vector(1536)"
    )
