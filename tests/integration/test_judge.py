"""Hakem (DEC-011 §10): sonradan yapılan değişiklikleri kaynak kayıtlardan yakalar."""

import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from adapt_vision.agents.judge import judge_case
from adapt_vision.agents.pipeline import CasePipeline
from adapt_vision.config import PROJECT_ROOT, Settings
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage import jobs
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import AgentMessageRow, AgentResult, Case
from tests.integration.test_pipeline import FakeTools

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))


@pytest.fixture
def client(database_url, session_factory):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
    with TestClient(create_app(Settings(_env_file=None, database_url=database_url))) as c:
        yield c


def _run(client, session_factory):
    asset = next(a for a in client.get("/api/assets").json() if a["is_anomaly"])
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "judge:test", 60)
    pipeline = CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "judge:test")
    pipeline.run(job)
    return case["id"], job.id, pipeline


def _rejudge(session_factory, job_id, case_id, pipeline):
    with session_scope(session_factory) as session:
        done = {r.step: dict(r.output) for r in session.scalars(
            select(AgentResult).where(AgentResult.job_id == job_id))}
        planned = [s for s, _ in pipeline._plan(done) if s not in ("judge", "finalize")]
        return judge_case(session, job_id, case_id, planned, done, pipeline.keystore,
                          PROJECT_ROOT)


def test_clean_case_passes_dod_and_is_auto_decided(client, session_factory):
    case_id, job_id, pipeline = _run(client, session_factory)
    with session_scope(session_factory) as session:
        judged = session.scalars(select(AgentResult).where(
            AgentResult.job_id == job_id, AgentResult.step == "judge")).one()
        assert judged.output["passed"] is True and judged.role_id == "acceptance_judge"
        assert session.get(Case, case_id).status == "auto_decided"  # DEC-018 §1
    assert all(c["ok"] for c in _rejudge(session_factory, job_id, case_id, pipeline)["checks"])


def test_tampered_stored_message_fails_signature_check(client, session_factory):
    case_id, job_id, pipeline = _run(client, session_factory)
    with session_scope(session_factory) as session:
        row = session.scalars(select(AgentMessageRow).where(
            AgentMessageRow.job_id == job_id, AgentMessageRow.step == "match")).one()
        row.body = {**row.body, "proposed_action": "block_case"}  # imzadan sonra değişiklik
    report = _rejudge(session_factory, job_id, case_id, pipeline)
    assert report["passed"] is False and "signatures" in report["critical_failed"]
    sig = next(c for c in report["checks"] if c["id"] == "signatures")
    assert "match" in sig["detail"]


def test_changed_artifact_fails_lineage_check(client, session_factory):
    case_id, job_id, pipeline = _run(client, session_factory)
    with session_scope(session_factory) as session:
        lineage = session.scalars(select(AgentResult).where(
            AgentResult.job_id == job_id, AgentResult.step == "lineage")).one()
        uri = lineage.output["artifacts"][0]["uri"]
    path = PROJECT_ROOT / uri
    original = path.read_bytes()
    try:
        path.write_bytes(original + b"x")
        report = _rejudge(session_factory, job_id, case_id, pipeline)
        assert "lineage" in report["critical_failed"]
    finally:
        path.write_bytes(original)
