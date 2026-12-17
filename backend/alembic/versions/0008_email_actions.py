"""Add email verification and password reset tokens.

Revision ID: 0008_email_actions
Revises: 0007_link_scheduling
"""
from alembic import op
import sqlalchemy as sa

revision = "0008_email_actions"
down_revision = "0007_link_scheduling"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "creators" in inspector.get_table_names():
        columns = {column["name"] for column in inspector.get_columns("creators")}
        if "email_verified" not in columns:
            op.add_column(
                "creators",
                sa.Column("email_verified", sa.Boolean(), nullable=False, server_default=sa.true()),
            )
    if "email_action_tokens" not in inspector.get_table_names():
        op.create_table(
            "email_action_tokens",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("creator_id", sa.Integer(), sa.ForeignKey("creators.id", ondelete="CASCADE"), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False, unique=True),
            sa.Column("purpose", sa.String(length=30), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_email_action_tokens_creator_id", "email_action_tokens", ["creator_id"])
        op.create_index("ix_email_action_tokens_token_hash", "email_action_tokens", ["token_hash"], unique=True)
        op.create_index("ix_email_action_tokens_purpose", "email_action_tokens", ["purpose"])
        op.create_index("ix_email_action_tokens_expires_at", "email_action_tokens", ["expires_at"])


def downgrade() -> None:
    if "email_action_tokens" in sa.inspect(op.get_bind()).get_table_names():
        op.drop_index("ix_email_action_tokens_expires_at", table_name="email_action_tokens")
        op.drop_index("ix_email_action_tokens_purpose", table_name="email_action_tokens")
        op.drop_index("ix_email_action_tokens_token_hash", table_name="email_action_tokens")
        op.drop_index("ix_email_action_tokens_creator_id", table_name="email_action_tokens")
        op.drop_table("email_action_tokens")
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("creators")}
    if "email_verified" in columns:
        op.drop_column("creators", "email_verified")
