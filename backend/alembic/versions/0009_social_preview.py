"""Add creator social preview metadata fields.

Revision ID: 0009_social_preview
Revises: 0008_email_actions
"""
from alembic import op
import sqlalchemy as sa

revision = "0009_social_preview"
down_revision = "0008_email_actions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creators" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creators")}
        if "social_title" not in columns:
            op.add_column("creators", sa.Column("social_title", sa.String(length=70), nullable=True))
        if "social_description" not in columns:
            op.add_column("creators", sa.Column("social_description", sa.String(length=200), nullable=True))
        if "social_image_url" not in columns:
            op.add_column("creators", sa.Column("social_image_url", sa.String(length=2048), nullable=True))


def downgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("creators")}
    for name in ("social_image_url", "social_description", "social_title"):
        if name in columns:
            op.drop_column("creators", name)
