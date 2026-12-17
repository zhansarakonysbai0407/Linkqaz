from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect


BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "alembic.ini"


def _alembic_config(database_url: str | None = None) -> Config:
    config = Config(str(ALEMBIC_INI))
    if database_url:
        config.set_main_option("sqlalchemy.url", database_url)
    return config


def test_migration_history_is_a_single_linear_chain():
    """Every revision must be reachable from one head without broken parents."""
    script = ScriptDirectory.from_config(_alembic_config())
    revisions = list(script.walk_revisions())

    assert revisions, "Alembic migration history must not be empty"
    assert len(script.get_heads()) == 1, "Expected exactly one migration head"

    known_revisions = {revision.revision for revision in revisions}
    for revision in revisions:
        parents = revision.down_revision
        if parents is None:
            continue
        parent_revisions = parents if isinstance(parents, tuple) else (parents,)
        assert len(parent_revisions) == 1, (
            f"Unexpected merge revision {revision.revision}: {parent_revisions}"
        )
        assert parent_revisions[0] in known_revisions, (
            f"Revision {revision.revision} references missing parent "
            f"{parent_revisions[0]}"
        )


def test_all_migrations_apply_to_a_clean_sqlite_database(tmp_path, monkeypatch):
    """A brand-new database must upgrade to head and contain application tables."""
    database_path = tmp_path / "migration-check.sqlite3"
    database_url = f"sqlite:///{database_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", database_url)

    config = _alembic_config(database_url)
    command.upgrade(config, "head")

    engine = create_engine(database_url)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert "alembic_version" in tables
        assert {"creators", "creator_links", "link_clicks", "creator_leads", "ai_audit_events", "email_action_tokens"}.issubset(tables)

        link_columns = {item["name"] for item in inspector.get_columns("creator_links")}
        assert {"category", "publish_at", "expires_at"}.issubset(link_columns)
        link_indexes = {item["name"] for item in inspector.get_indexes("creator_links")}
        assert "ix_creator_links_category" in link_indexes

        creator_columns = {item["name"] for item in inspector.get_columns("creators")}
        assert {"theme", "email_verified", "social_title", "social_description", "social_image_url"}.issubset(creator_columns)

        creator_indexes = {item["name"] for item in inspector.get_indexes("creators")}
        click_indexes = {item["name"] for item in inspector.get_indexes("link_clicks")}
        lead_indexes = {item["name"] for item in inspector.get_indexes("creator_leads")}
        audit_indexes = {item["name"] for item in inspector.get_indexes("ai_audit_events")}
        assert {"ix_creators_username", "ix_creators_email"}.issubset(creator_indexes)
        assert {"ix_link_clicks_link_id", "ix_link_clicks_clicked_at"}.issubset(click_indexes)
        assert {"ix_creator_leads_creator_id", "ix_creator_leads_status"}.issubset(lead_indexes)
        assert {"ix_ai_audit_events_creator_id", "ix_ai_audit_events_status"}.issubset(audit_indexes)

        with engine.connect() as connection:
            applied_revision = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one()

        script = ScriptDirectory.from_config(config)
        assert applied_revision == script.get_current_head()
    finally:
        engine.dispose()
