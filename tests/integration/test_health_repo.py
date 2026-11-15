from adapt_vision.storage.db import session_scope
from adapt_vision.storage.health_repo import latest_health, save_health_run


def _report(blocking: int):
    issues = [{"image_path": "a.png", "partition": "dev_search", "issue_type": "decode_error",
               "severity": "blocking", "disposition": "quarantined", "measurement": {}}] * blocking
    return {"category": "doku", "version": "health-v2", "issues": issues,
            "summary": {"blocking": blocking, "experiments_allowed": blocking == 0}}


def test_health_runs_are_stored_and_the_latest_one_is_returned(session_factory):
    with session_scope(session_factory) as session:
        save_health_run(session, _report(1), "a" * 64)
        save_health_run(session, _report(0), "a" * 64)
    with session_scope(session_factory) as session:
        run, issues = latest_health(session, "doku")
        assert run.summary["experiments_allowed"] is True and issues == []
        assert latest_health(session, "yok") == (None, [])
