"""DEC-021 §B: vaka zinciri rastgele denetimi kaydeder; garanti kartı incelemeyle güncellenir."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from adapt_vision.agents.pipeline import CasePipeline
from adapt_vision.config import PROJECT_ROOT, Settings
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import AgentResult, Case, Event
from tests.integration.test_pipeline import WORKER, FakeTools, _claim, _setup


def _run(session_factory, rate):
    case, _ = _setup(session_factory, FakeTools())
    pipeline = CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), WORKER, audit_rate=rate)
    pipeline.run(_claim(session_factory))
    return case


def test_auto_decided_case_records_audit_selection(session_factory):
    case = _run(session_factory, 1.0)
    with session_scope(session_factory) as session:
        assert session.get(Case, case.id).status == "auto_decided"
        triage = session.scalars(select(AgentResult).where(AgentResult.step == "triage")).one()
        assert triage.output["audit"] is True
        event = session.scalars(select(Event).where(Event.event_type == "auto_decided")).one()
        assert "Rastgele denetime seçildi" in event.summary


def test_no_audit_when_rate_is_zero(session_factory):
    _run(session_factory, 0.0)
    with session_scope(session_factory) as session:
        triage = session.scalars(select(AgentResult).where(AgentResult.step == "triage")).one()
        assert triage.output["audit"] is False


def test_certification_card_counts_pending_then_reviewed_audits(database_url, session_factory):
    case = _run(session_factory, 1.0)
    settings = Settings(_env_file=None, database_url=database_url)
    with TestClient(create_app(settings)) as client:
        before = client.get("/api/certification").json()
        assert before["production"] == {"n": 0, "errors": 0, "pending": 1, "evidence": 1.0}
        assert before["target"]["alpha"] == 0.01 and before["threshold"] == 20.0
        detail = client.get(f"/api/cases/{case.id}").json()
        assert detail["triage"]["audit"] is True
        assert client.post(f"/api/cases/{case.id}/review",
                           json={"decision": "approve"}).status_code == 200
        after = client.get("/api/certification").json()
        assert after["production"]["n"] == 1 and after["production"]["pending"] == 0
        assert after["evidence"] > before["evidence"]
        assert after["needed_clean_audits"] == before["needed_clean_audits"] - 1


class GuardedTools(FakeTools):
    def image_guard(self, path, category):
        return {"checked": True, "flags": ["ood"], "ood_ratio": 9.0}


class BrokenGuardTools(FakeTools):
    def image_guard(self, path, category):
        raise OSError("bozuk")


def _run_with(session_factory, tools):
    case, _ = _setup(session_factory, tools)
    pipeline = CasePipeline(session_factory, PROJECT_ROOT, tools, WORKER, audit_rate=1.0)
    pipeline.run(_claim(session_factory))
    return case


def test_image_guard_flag_routes_a_clear_case_to_the_human(session_factory):
    case = _run_with(session_factory, GuardedTools())
    with session_scope(session_factory) as session:
        assert session.get(Case, case.id).status == "awaiting_review"
        triage = session.scalars(select(AgentResult).where(AgentResult.step == "triage")).one()
        assert triage.output["route"] == "human" and triage.output["audit"] is False
        assert triage.output["guard"]["flags"] == ["ood"]


def test_broken_image_guard_fails_closed(session_factory):
    case = _run_with(session_factory, BrokenGuardTools())
    with session_scope(session_factory) as session:
        assert session.get(Case, case.id).status == "awaiting_review"
        triage = session.scalars(select(AgentResult).where(AgentResult.step == "triage")).one()
        assert triage.output["guard"]["flags"] == ["error"]
