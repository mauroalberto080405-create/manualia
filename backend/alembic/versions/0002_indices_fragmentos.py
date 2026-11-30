"""Índices de la base de conocimiento: HNSW (coseno) sobre los embeddings y manual_id

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-30
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_fragmentos_embedding_hnsw",
        "fragmentos",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_ops={"embedding": "vector_cosine_ops"},
    )
    op.create_index("ix_fragmentos_manual_id", "fragmentos", ["manual_id"])


def downgrade() -> None:
    op.drop_index("ix_fragmentos_manual_id", table_name="fragmentos")
    op.drop_index("ix_fragmentos_embedding_hnsw", table_name="fragmentos")
