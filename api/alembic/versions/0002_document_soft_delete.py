"""add document soft delete and ingest cancel flags

Revision ID: 0002_document_soft_delete
Revises: 0001_initial
Create Date: 2026-02-18 00:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_document_soft_delete"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("documents", sa.Column("ingest_cancel_requested", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("documents", sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("documents", sa.Column("deleted_at", sa.DateTime(), nullable=True))
    op.add_column("documents", sa.Column("deleted_by", sa.Integer(), nullable=True))
    op.add_column("documents", sa.Column("delete_reason", sa.Text(), nullable=True))

    op.create_index(op.f("ix_documents_is_deleted"), "documents", ["is_deleted"], unique=False)
    op.create_foreign_key("fk_documents_deleted_by_users", "documents", "users", ["deleted_by"], ["id"])


def downgrade() -> None:
    op.drop_constraint("fk_documents_deleted_by_users", "documents", type_="foreignkey")
    op.drop_index(op.f("ix_documents_is_deleted"), table_name="documents")

    op.drop_column("documents", "delete_reason")
    op.drop_column("documents", "deleted_by")
    op.drop_column("documents", "deleted_at")
    op.drop_column("documents", "is_deleted")
    op.drop_column("documents", "ingest_cancel_requested")
