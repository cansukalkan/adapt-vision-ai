from datetime import timedelta

import pytest
from sqlalchemy import select, text

from adapt_vision.domain.errors import AppError
from adapt_vision.storage import jobs
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import Event, Job
from tests.integration.test_repositories import INDEX, SOURCE

ASSET = "ast_" + "a" * 16


@pytest.fixture
def seeded(session_factory):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, INDEX, SOURCE)
    return session_factory


def _new_case(factory):
    with session_scope(factory) as session:
        case, _ = repo.create_case(session, ASSET, "t", None, None)
    return case


def test_creating_a_case_queues_its_pipeline_in_the_same_transaction(seeded):
    case = _new_case(seeded)
    with session_scope(seeded) as session:
        queued = session.scalars(select(Job).where(Job.case_id == case.id)).all()
        types = [e.event_type for e in repo.list_events_after(session, 0, 10)]
    assert case.status == "queued"
    assert [(j.kind, j.status) for j in queued] == [("case_pipeline", "queued")]
    assert types == ["case_created", "job_queued"]


def test_same_dedupe_key_does_not_open_a_second_job(seeded):
    case = _new_case(seeded)
    with session_scope(seeded) as session:
        again, created = jobs.enqueue(session, "case_pipeline", case.id, {},
                                      dedupe_key=f"case_pipeline:{case.id}:1")
    assert not created
    with session_scope(seeded) as session:
        assert len(session.scalars(select(Job)).all()) == 1


def test_two_workers_never_claim_the_same_job(seeded):
    _new_case(seeded)
    first_session = seeded()
    second_session = seeded()
    try:
        first = jobs.claim_next(first_session, "w1", lease_seconds=30)
        second = jobs.claim_next(second_session, "w2", lease_seconds=30)
        assert first is not None and second is None
        first_session.commit()
        second_session.commit()
    finally:
        first_session.close()
        second_session.close()
    with session_scope(seeded) as session:
        job = session.scalars(select(Job)).one()
    assert (job.status, job.lease_owner, job.attempts) == ("running", "w1", 1)


def test_only_the_lease_owner_can_finish_a_job(seeded):
    _new_case(seeded)
    with session_scope(seeded) as session:
        job = jobs.claim_next(session, "w1", 30)
    with pytest.raises(AppError), session_scope(seeded) as session:
        jobs.finish(session, job.id, "baskasi", "completed")
    with session_scope(seeded) as session:
        jobs.finish(session, job.id, "w1", "completed")
        assert session.get(Job, job.id).status == "completed"


def test_expired_lease_is_reconciled_back_to_the_queue(seeded, engine):
    _new_case(seeded)
    with session_scope(seeded) as session:
        job = jobs.claim_next(session, "w1", 30)
    with engine.begin() as connection:
        connection.execute(text("UPDATE jobs SET lease_expires_at = clock_timestamp() - "
                                "interval '1 second' WHERE id = :i"), {"i": job.id})
    with session_scope(seeded) as session:
        reconciled = jobs.reconcile_expired(session)
        events = [e.event_type for e in session.scalars(select(Event).order_by(Event.seq))]
    assert reconciled == [job.id]
    assert events[-1] == "job_interrupted"
    with session_scope(seeded) as session:
        again = jobs.claim_next(session, "w2", 30)
    assert again.id == job.id and again.attempts == 2


def test_a_worker_restart_requeues_its_own_running_jobs_immediately(seeded):
    _new_case(seeded)
    with session_scope(seeded) as session:
        job = jobs.claim_next(session, "pc:worker", 600)
    with session_scope(seeded) as session:
        assert jobs.reconcile_orphaned(session, "pc:worker") == [job.id]
        assert session.get(Job, job.id).status == "queued"


def test_job_failing_too_often_is_marked_failed(seeded, engine):
    _new_case(seeded)
    for _ in range(jobs.MAX_ATTEMPTS):
        with session_scope(seeded) as session:
            job = jobs.claim_next(session, "w", 30)
        with engine.begin() as connection:
            connection.execute(text("UPDATE jobs SET lease_expires_at = clock_timestamp() - "
                                    "interval '1 second'"))
        with session_scope(seeded) as session:
            jobs.reconcile_expired(session)
    with session_scope(seeded) as session:
        final = session.get(Job, job.id)
        assert (final.status, final.error_code) == ("failed", "TOO_MANY_ATTEMPTS")
        assert jobs.claim_next(session, "w", 30) is None


def test_lease_time_is_relative_to_database_clock(seeded):
    _new_case(seeded)
    with session_scope(seeded) as session:
        job = jobs.claim_next(session, "w1", 30)
        remaining = session.scalar(text("SELECT lease_expires_at - clock_timestamp() FROM jobs"))
    assert timedelta(seconds=25) < remaining <= timedelta(seconds=30)
    assert job.lease_expires_at is not None


def test_claim_can_be_restricted_to_job_kinds(seeded):
    _new_case(seeded)
    with session_scope(seeded) as session:
        jobs.enqueue(session, "experiment_campaign", None, {}, dedupe_key="c1")
    with session_scope(seeded) as session:
        only_campaigns = jobs.claim_next(session, "w", 30, ("experiment_campaign",))
    assert only_campaigns.kind == "experiment_campaign"
    with session_scope(seeded) as session:
        assert jobs.claim_next(session, "w", 30, ("nothing",)) is None
