import pytest
from sqlalchemy import text

from adapt_vision.domain.errors import AppError
from adapt_vision.storage import sessions_repo as sessions
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import WorkSession


def _age(engine, session_id: str, minutes: float) -> None:
    """Oturumu geçmişe kaydırır: 'şu an' oturumun başlangıcından ``minutes`` dakika sonradır."""
    with engine.begin() as connection:
        connection.execute(text("UPDATE sessions SET started_at = clock_timestamp() - "
                                "make_interval(secs => :s) WHERE id = :i"),
                           {"s": minutes * 60, "i": session_id})


def test_only_one_session_can_be_open(session_factory):
    with session_scope(session_factory) as session:
        sessions.start_session(session)
    with pytest.raises(AppError), session_scope(session_factory) as session:
        sessions.start_session(session)


def test_no_new_work_after_minute_55(session_factory, engine):
    with session_scope(session_factory) as session:
        started = sessions.start_session(session)
    gate = sessions.make_gate(session_factory, started.session_id)
    assert gate(60)[0] is True
    _age(engine, started.session_id, 54)
    allowed, why = gate(120)  # 54. dakika + 2 dk iş > 55 dk
    assert allowed is False and "55. dakikayı aşar" in why
    assert gate(30)[0] is True
    _age(engine, started.session_id, 55.5)
    allowed, why = gate(1)
    assert allowed is False and "55. dakika geçti" in why


def test_session_closes_itself_at_sixty_minutes(session_factory, engine):
    with session_scope(session_factory) as session:
        started = sessions.start_session(session)
    _age(engine, started.session_id, 60.2)
    with session_scope(session_factory) as session:
        status = sessions.get_status(session, started.session_id)
    assert status.status == "closed" and status.remaining_seconds == 0
    with session_scope(session_factory) as session:
        sessions.start_session(session)  # kapanan oturumdan sonra yenisi açılabilir


def test_paused_time_does_not_count(session_factory, engine):
    with session_scope(session_factory) as session:
        started = sessions.start_session(session)
        sessions.pause_session(session, started.session_id)
    with engine.begin() as connection:  # 30 dakika duraklatılmış gibi
        connection.execute(text("UPDATE sessions SET started_at = started_at - interval '30 min', "
                                "paused_at = paused_at - interval '30 min' WHERE id = :i"),
                           {"i": started.session_id})
    gate = sessions.make_gate(session_factory, started.session_id)
    assert gate(10)[0] is False  # duraklatılmış oturumda iş başlamaz
    with session_scope(session_factory) as session:
        resumed = sessions.resume_session(session, started.session_id)
    assert resumed.elapsed_seconds < 60 and gate(10)[0] is True


def test_late_status_read_closes_the_session_at_the_limit_not_at_read_time(session_factory, engine):
    with session_scope(session_factory) as session:
        started = sessions.start_session(session)
    with engine.begin() as connection:  # oturum 2 saat önce açılmış gibi
        connection.execute(text("UPDATE sessions SET started_at = clock_timestamp() - "
                               "interval '2 hours' WHERE id = :i"), {"i": started.session_id})
    with session_scope(session_factory) as session:
        status = sessions.get_status(session, started.session_id)
        row = session.get(WorkSession, started.session_id)
        assert status.status == "closed" and status.elapsed_seconds == 3600
        assert abs((row.ended_at - row.started_at).total_seconds() - 3600) < 1
