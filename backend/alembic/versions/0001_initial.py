"""Create initial LinkQaz schema, including creator leads.

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-17
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def _tables():
    return set(sa.inspect(op.get_bind()).get_table_names())


def _indexes(table_name):
    return {item["name"] for item in sa.inspect(op.get_bind()).get_indexes(table_name)}


def upgrade() -> None:
    tables = _tables()
    if "creators" not in tables:
        op.create_table(
            "creators",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("username", sa.String(length=40), nullable=False),
            sa.Column("email", sa.String(length=255), nullable=True),
            sa.Column("password_hash", sa.String(length=255), nullable=True),
            sa.Column("display_name", sa.String(length=100), nullable=False),
            sa.Column("bio", sa.String(length=500), nullable=False, server_default=""),
            sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.UniqueConstraint("username"),
            sa.UniqueConstraint("email"),
        )
    tables = _tables()
    if "creator_links" not in tables:
        op.create_table(
            "creator_links",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("creator_id", sa.Integer(), sa.ForeignKey("creators.id", ondelete="CASCADE"), nullable=False),
            sa.Column("title", sa.String(length=80), nullable=False),
            sa.Column("url", sa.String(length=2048), nullable=False),
            sa.Column("position", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        )
    tables = _tables()
    if "link_clicks" not in tables:
        op.create_table(
            "link_clicks",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("link_id", sa.Integer(), sa.ForeignKey("creator_links.id", ondelete="CASCADE"), nullable=False),
            sa.Column("clicked_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
    tables = _tables()
    if "creator_leads" not in tables:
        op.create_table(
            "creator_leads",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("creator_id", sa.Integer(), sa.ForeignKey("creators.id", ondelete="CASCADE"), nullable=False),
            sa.Column("name", sa.String(length=100), nullable=False),
            sa.Column("email", sa.String(length=255), nullable=False),
            sa.Column("message", sa.String(length=2000), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="new"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )

    tables = _tables()
    index_specs = {
        "ix_creators_id": ("creators", ["id"], True),
        "ix_creators_username": ("creators", ["username"], True),
        "ix_creators_email": ("creators", ["email"], True),
        "ix_creator_links_id": ("creator_links", ["id"], True),
        "ix_link_clicks_id": ("link_clicks", ["id"], True),
        "ix_link_clicks_link_id": ("link_clicks", ["link_id"], False),
        "ix_link_clicks_clicked_at": ("link_clicks", ["clicked_at"], False),
        "ix_creator_leads_id": ("creator_leads", ["id"], True),
        "ix_creator_leads_creator_id": ("creator_leads", ["creator_id"], False),
        "ix_creator_leads_status": ("creator_leads", ["status"], False),
        "ix_creator_leads_created_at": ("creator_leads", ["created_at"], False),
    }
    for index_name, (table_name, columns, unique) in index_specs.items():
        if table_name in tables and index_name not in _indexes(table_name):
            op.create_index(index_name, table_name, columns, unique=unique)


def downgrade() -> None:
    tables = _tables()
    for table_name in ("creator_leads", "link_clicks", "creator_links", "creators"):
        if table_name in tables:
            op.drop_table(table_name)
