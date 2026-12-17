"""Add private internal notes to creator leads.

Revision ID: 0003_lead_internal_notes
Revises: 0002_creator_telegram_chat
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0003_lead_internal_notes"
down_revision = "0002_creator_telegram_chat"
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("creator_leads")}
    if "internal_notes" not in columns:
        op.add_column("creator_leads", sa.Column("internal_notes", sa.Text(), nullable=True))


def downgrade() -> None:
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("creator_leads")}
    if "internal_notes" in columns:
        op.drop_column("creator_leads", "internal_notes")
