"""add ai planning metadata fields

Revision ID: 0003_plan_ai_fields
Revises: 0002_document_soft_delete
Create Date: 2026-02-24 00:00:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0003_plan_ai_fields"
down_revision = "0002_document_soft_delete"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "learning_plans",
        sa.Column("generation_mode", sa.String(length=30), nullable=False, server_default="manual"),
    )
    op.add_column(
        "learning_plans",
        sa.Column("review_status", sa.String(length=30), nullable=False, server_default="approved"),
    )
    op.add_column(
        "learning_plans",
        sa.Column("quality_report", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
    )
    op.add_column(
        "learning_tasks",
        sa.Column("task_metadata", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
    )


def downgrade() -> None:
    op.drop_column("learning_tasks", "task_metadata")
    op.drop_column("learning_plans", "quality_report")
    op.drop_column("learning_plans", "review_status")
    op.drop_column("learning_plans", "generation_mode")
