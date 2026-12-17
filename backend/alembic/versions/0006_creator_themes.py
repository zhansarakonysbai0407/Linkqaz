"""Add selectable creator public page themes.

Revision ID: 0006_creator_themes
Revises: 0005_link_categories
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_creator_themes"
down_revision = "0005_link_categories"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creators" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creators")}
        if "theme" not in columns:
            op.add_column(
                "creators",
                sa.Column("theme", sa.String(length=20), nullable=False, server_default="classic"),
            )


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creators" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creators")}
        if "theme" in columns:
            op.drop_column("creators", "theme")
