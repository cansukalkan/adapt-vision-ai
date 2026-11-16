import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from adapt_vision.storage.db import EXPECTED_REVISION, current_revision, session_scope
from adapt_vision.storage.models import Base


def test_migration_reaches_expected_revision(engine):
    assert current_revision(engine) == EXPECTED_REVISION


def test_orm_models_match_migrated_schema(engine):
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == []


def _insert_source(connection):
    connection.execute(text(
        "INSERT INTO sources (id, name, uri, license_id, access_scope, source_version, "
        "attribution) VALUES ('s1', 'S', 'u', 'CC', 'dev', 'v1', 'a')"
    ))


def test_invalid_case_status_is_rejected(session_factory, engine):
    with engine.begin() as connection:
        _insert_source(connection)
        connection.execute(text(
            "INSERT INTO assets (id, source_id, raw_uri, sha256, mime, width, height, group_id, "
            "asset_type) VALUES ('a1', 's1', 'x.png', repeat('a', 64), 'image/png', 1, 1, 'g', "
            "'image')"
        ))
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO cases (id, asset_id, title, status) VALUES ('c1', 'a1', 't', 'uydurma')"
        ))


def test_duplicate_event_id_is_rejected(session_factory, engine):
    insert = text(
        "INSERT INTO events (event_id, schema_version, trace_id, event_type, summary) "
        "VALUES ('evt_1', '1.0', 't', 'x', 's')"
    )
    with engine.begin() as connection:
        connection.execute(insert)
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(insert)


def test_asset_requires_existing_source(session_factory, engine):
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO assets (id, source_id, raw_uri, sha256, mime, width, height, group_id, "
            "asset_type) VALUES ('a1', 'yok', 'x.png', repeat('a', 64), 'image/png', 1, 1, 'g', "
            "'image')"
        ))


def test_session_time_limit_cannot_exceed_sixty_minutes(session_factory, engine):
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO sessions (id, time_limit_seconds) VALUES ('s', 3601)"
        ))


def test_schema_can_be_rolled_back_and_reapplied_without_data_loss(database_url, engine,
                                                                   session_factory):
    """Sürüm geri dönüşü (AC-09, needs §30.5): 0006 → 0004 → 0006; eski veri korunur."""
    from alembic import command

    from adapt_vision.storage import repositories as repo
    from adapt_vision.storage.db import alembic_config
    from tests.integration.test_repositories import INDEX, SOURCE

    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, INDEX, SOURCE)
    config = alembic_config(database_url)
    command.downgrade(config, "0004")
    assert current_revision(engine) == "0004"
    with engine.connect() as connection:
        tables = set(connection.execute(text(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public'")).scalars())
        assets = connection.execute(text("SELECT count(*) FROM assets")).scalar()
    assert "confirmations" not in tables and "final_runs" not in tables
    assert assets > 0  # geri dönüş eski veriyi silmedi
    command.upgrade(config, "head")
    assert current_revision(engine) == EXPECTED_REVISION
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM assets")).scalar() == assets
