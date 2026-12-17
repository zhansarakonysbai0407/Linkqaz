"""Add creator-specific Telegram notification destination.

Revision ID: 0002_creator_telegram_chat
Revises: 0001_initial
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_creator_telegram_chat"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("creators")}
    if "telegram_chat_id" not in columns:
        op.add_column("creators", sa.Column("telegram_chat_id", sa.String(length=100), nullable=True))


def downgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("creators")}
    if "telegram_chat_id" in columns:
        op.drop_column("creators", "telegram_chat_id")
