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
        assert {"creators", "creator_links"}.issubset(tables)

        with engine.connect() as connection:
            applied_revision = connection.exec_driver_sql(
                "SELECT version_num FROM alembic_version"
            ).scalar_one()

        script = ScriptDirectory.from_config(config)
        assert applied_revision == script.get_current_head()
    finally:
        engine.dispose()
