"""Create privacy-safe AI action audit events.

Revision ID: 0004_ai_action_audit
Revises: 0003_lead_internal_notes
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_ai_action_audit"
down_revision = "0003_lead_internal_notes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "ai_audit_events" not in inspector.get_table_names():
        op.create_table(
            "ai_audit_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("creator_id", sa.Integer(), sa.ForeignKey("creators.id", ondelete="CASCADE"), nullable=False),
            sa.Column("action_name", sa.String(length=80), nullable=False),
            sa.Column("prompt_version", sa.String(length=40), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="started"),
            sa.Column("confirmation_required", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_ai_audit_events_creator_id", "ai_audit_events", ["creator_id"])
        op.create_index("ix_ai_audit_events_status", "ai_audit_events", ["status"])
        op.create_index("ix_ai_audit_events_created_at", "ai_audit_events", ["created_at"])


def downgrade() -> None:
    if "ai_audit_events" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_index("ix_ai_audit_events_created_at", table_name="ai_audit_events")
        op.drop_index("ix_ai_audit_events_status", table_name="ai_audit_events")
        op.drop_index("ix_ai_audit_events_creator_id", table_name="ai_audit_events")
        op.drop_table("ai_audit_events")
