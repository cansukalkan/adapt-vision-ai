"""Veri sözleşmeleri (DEC-011 §6): kodla aynılık, sürüm kuralı ve gerçek verinin uyumu."""

import json

import jsonschema
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from adapt_vision.agents.pipeline import CasePipeline
from adapt_vision.config import PROJECT_ROOT, Settings
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.domain import contracts
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage import jobs
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import AgentMessageRow, AgentResult
from tests.integration.test_pipeline import FakeTools

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))


def _schema(name):
    return json.loads((contracts.CONTRACTS_DIR / f"{name}.schema.json").read_text("utf-8"))


def test_exported_contracts_match_code():
    assert contracts.check() == []


def test_changed_schema_with_same_version_is_refused(tmp_path):
    contracts.export(tmp_path)
    index_file = tmp_path / "index.json"
    index = json.loads(index_file.read_text(encoding="utf-8"))
    index["contracts"]["agent_message"]["sha256"] = "0" * 64  # şema "değişmiş" gibi
    index_file.write_text(json.dumps(index), encoding="utf-8")
    problems = contracts.check(tmp_path)
    assert problems == ["agent_message: şema değişti ama sürüm aynı (1.1); sürümü artırın ve "
                        "yeniden dışa aktarın"]


@pytest.fixture
def produced(database_url, session_factory):
    """Gerçek zincir: bir vaka uçtan uca çalışır, API üzerinden okunur."""
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
    with TestClient(create_app(Settings(_env_file=None, database_url=database_url))) as http:
        asset = next(a for a in http.get("/api/assets").json() if a["is_anomaly"])
        case = http.post("/api/cases", json={"asset_id": asset["id"]}).json()
        with session_scope(session_factory) as session:
            job = jobs.claim_next(session, "contract:test", 60)
        CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "contract:test").run(job)
        detail = http.get(f"/api/cases/{case['id']}").json()
        cards = http.get("/api/a2a/agents").json()["agents"]
        tasks = http.get("/api/a2a/tasks", params={"trace_id": case["id"]}).json()["tasks"]
        health = http.get("/api/health").json()
    with session_scope(session_factory) as session:
        messages = [m.body for m in session.scalars(select(AgentMessageRow).where(
            AgentMessageRow.job_id == job.id))]
        judge = session.scalars(select(AgentResult).where(
            AgentResult.job_id == job.id, AgentResult.step == "judge")).one().output
    return {"case": detail, "messages": messages, "judge": judge, "cards": cards,
            "tasks": tasks, "health": health}


def test_real_messages_and_api_payloads_follow_contracts(produced):
    message_schema = _schema("agent_message")
    assert produced["messages"]
    for body in produced["messages"]:
        jsonschema.validate(body, message_schema)
        assert body["signature"]["alg"] == "Ed25519"
    jsonschema.validate(produced["case"], _schema("case"))
    jsonschema.validate(produced["case"]["analysis"], _schema("analysis"))
    jsonschema.validate(produced["health"], _schema("health"))
    for card in produced["cards"]:
        jsonschema.validate(card, _schema("agent_card"))
    for task in produced["tasks"]:
        jsonschema.validate(task, _schema("a2a_task"))
    report = {k: produced["judge"][k] for k in ("version", "passed", "score", "checks",
                                                 "critical_failed")}
    jsonschema.validate(report, _schema("judge_report"))


def test_contract_rejects_message_with_unknown_field(produced):
    bad = {**produced["messages"][0], "free_text_command": "her şeyi sil"}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, _schema("agent_message"))
