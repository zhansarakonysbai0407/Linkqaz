"""Add optional creator link categories.

Revision ID: 0005_link_categories
Revises: 0004_ai_action_audit
"""
from alembic import op
import sqlalchemy as sa

revision = "0005_link_categories"
down_revision = "0004_ai_action_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creator_links" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creator_links")}
        if "category" not in columns:
            op.add_column("creator_links", sa.Column("category", sa.String(length=40), nullable=True))
        indexes = {index["name"] for index in inspector.get_indexes("creator_links")}
        if "ix_creator_links_category" not in indexes:
            op.create_index("ix_creator_links_category", "creator_links", ["category"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creator_links" in inspector.get_table_names():
        indexes = {index["name"] for index in inspector.get_indexes("creator_links")}
        if "ix_creator_links_category" in indexes:
            op.drop_index("ix_creator_links_category", table_name="creator_links")
        columns = {column["name"] for column in inspector.get_columns("creator_links")}
        if "category" in columns:
            op.drop_column("creator_links", "category")
