import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


def _plain(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql://")


def test_event_insert_sends_notification_after_commit(database_url, session_factory, engine):
    with psycopg.connect(_plain(database_url), autocommit=True) as listener:
        listener.execute("LISTEN adapt_events")
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO events (event_id, schema_version, trace_id, event_type, summary) "
                "VALUES ('evt_n1', '1.0', 't', 'x', 's')"
            ))
        notes = list(listener.notifies(timeout=3, stop_after=1))
    assert notes and notes[0].channel == "adapt_events"
    assert int(notes[0].payload) >= 1


def test_job_insert_wakes_workers(database_url, session_factory, engine):
    with psycopg.connect(_plain(database_url), autocommit=True) as listener:
        listener.execute("LISTEN adapt_jobs")
        with engine.begin() as connection:
            connection.execute(
                text("INSERT INTO jobs (id, kind) VALUES ('job_n1', 'case_pipeline')"))
        notes = list(listener.notifies(timeout=3, stop_after=1))
    assert notes and notes[0].payload == "job_n1"


@pytest.mark.parametrize("status", ["queued", "analyzing", "awaiting_review"])
def test_new_case_statuses_are_allowed(status, session_factory, engine):
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO sources (id, name, uri, license_id, access_scope, source_version, "
            "attribution) VALUES ('s1', 'S', 'u', 'CC', 'dev', 'v1', 'a')"
        ))
        connection.execute(text(
            "INSERT INTO assets (id, source_id, raw_uri, sha256, mime, width, height, group_id, "
            "asset_type) VALUES ('a1', 's1', 'x.png', repeat('a', 64), 'image/png', 1, 1, 'g', "
            "'image')"
        ))
        connection.execute(text(
            "INSERT INTO cases (id, asset_id, title, status) VALUES ('c1', 'a1', 't', :s)"
        ), {"s": status})


def test_a_job_step_result_is_recorded_only_once(session_factory, engine):
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO jobs (id, kind) VALUES ('j1', 'case_pipeline')"))
        connection.execute(text(
            "INSERT INTO agent_results (id, job_id, step, role_id, status, output) "
            "VALUES ('r1', 'j1', 'intake', 'supervisor', 'completed', '{}')"
        ))
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO agent_results (id, job_id, step, role_id, status, output) "
            "VALUES ('r2', 'j1', 'intake', 'supervisor', 'completed', '{}')"
        ))
