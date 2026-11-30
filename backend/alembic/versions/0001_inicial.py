"""Esquema inicial: usuarios, tokens, manuales y fragmentos (pgvector)

Revision ID: 0001
Revises:
Create Date: 2026-11-29
"""
import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("create extension if not exists vector")

    op.create_table(
        "usuarios",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("hash_contrasena", sa.Text(), nullable=False),
        sa.Column("rol", sa.Text(), nullable=False, server_default="editor"),
        sa.Column("verificado", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("rol in ('admin','editor')", name="ck_usuarios_rol"),
    )

    op.create_table(
        "tokens",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("usuarios.id", ondelete="CASCADE")),
        sa.Column("tipo", sa.Text(), nullable=False),
        sa.Column("hash_token", sa.Text(), nullable=False, unique=True),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True)),
        sa.CheckConstraint("tipo in ('verificacion','recuperacion','refresh')",
                           name="ck_tokens_tipo"),
    )

    op.create_table(
        "manuales",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("area", sa.Text(), nullable=False),
        sa.Column("objetivo", sa.Text(), nullable=False),
        sa.Column("contenido", postgresql.JSONB(), nullable=False),
        sa.Column("fuente", sa.Text(), nullable=False),
        sa.Column("transcripcion", sa.Text()),
        sa.Column("estado", sa.Text(), nullable=False, server_default="borrador"),
        sa.Column("url_google_doc", sa.Text()),
        sa.Column("autor_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("usuarios.id")),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.CheckConstraint("fuente in ('audio','texto')", name="ck_manuales_fuente"),
        sa.CheckConstraint("estado in ('borrador','publicado')", name="ck_manuales_estado"),
    )

    op.create_table(
        "fragmentos",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("manual_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("manuales.id", ondelete="CASCADE")),
        sa.Column("texto", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("fragmentos")
    op.drop_table("manuales")
    op.drop_table("tokens")
    op.drop_table("usuarios")
