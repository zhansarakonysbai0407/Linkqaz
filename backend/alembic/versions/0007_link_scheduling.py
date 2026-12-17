"""Add timezone-aware creator link scheduling windows.

Revision ID: 0007_link_scheduling
Revises: 0006_creator_themes
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_link_scheduling"
down_revision = "0006_creator_themes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creator_links" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creator_links")}
        if "publish_at" not in columns:
            op.add_column("creator_links", sa.Column("publish_at", sa.DateTime(timezone=True), nullable=True))
        if "expires_at" not in columns:
            op.add_column("creator_links", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creator_links" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creator_links")}
        if "expires_at" in columns:
            op.drop_column("creator_links", "expires_at")
        if "publish_at" in columns:
            op.drop_column("creator_links", "publish_at")
