"""Deneyler API'si: veri sağlığı, oturum ve kampanya uçları (gerçek PostgreSQL)."""

import pytest
from fastapi.testclient import TestClient

from adapt_vision.agents.campaign_pipeline import CampaignPipeline
from adapt_vision.config import Settings
from adapt_vision.experiments.policies import load_catalog
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage import jobs
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.health_repo import save_health_run
from tests.integration.test_campaign_pipeline import SCORES
from tests.unit.test_policies_campaign import ScriptedEvaluator


@pytest.fixture
def client(database_url):
    settings = Settings(_env_file=None, database_url=database_url)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _healthy(factory, allowed=True):
    with session_scope(factory) as session:
        save_health_run(session, {
            "category": "capsule", "version": "t",
            "issues": [{"image_path": "capsule/train/good/000.png", "partition": "train",
                        "issue_type": "too_dark", "severity": "warning",
                        "disposition": "flagged", "measurement": {"brightness": 20}}],
            "summary": {"experiments_allowed": allowed, "blocking": 0}}, "a" * 64)


def test_catalog_lists_policies_conditions_and_guardrails(client):
    body = client.get("/api/experiments/catalog").json()
    assert {"fixed", "random", "rule", "fixed_data", "fixed_model", "dbade"} <= {
        p["id"] for p in body["policies"]}
    assert {c["id"] for c in body["conditions"]} == {"clean", "illumination_s1", "blur_s1"}
    assert body["guardrails"]["min_gain"] == 0.005


def test_data_health_shows_latest_run_with_issues(client, session_factory):
    _healthy(session_factory)
    reports = {r["category"]: r for r in client.get("/api/data-health").json()["reports"]}
    assert reports["capsule"]["issue_counts"] == {"too_dark": 1}
    assert reports["capsule"]["summary"]["experiments_allowed"] is True
    assert reports["tile"]["run_id"] is None


def test_session_lifecycle_over_http(client):
    assert client.get("/api/sessions/current").json() == {"session": None}
    started = client.post("/api/sessions", json={"note": "deneme"})
    assert started.status_code == 201
    assert started.json()["session"]["can_start_new_work"] is True
    assert client.post("/api/sessions", json={}).status_code == 409  # tek açık oturum
    paused = client.post("/api/sessions/current/pause").json()["session"]
    assert paused["status"] == "paused" and paused["can_start_new_work"] is False
    assert client.post("/api/sessions/current/resume").json()["session"]["status"] == "active"
    assert client.post("/api/sessions/current/close").json()["session"]["status"] == "closed"
    assert client.post("/api/sessions/current/pause").status_code == 404


def test_campaign_is_refused_without_session_then_runs_and_shows_candidates(
        client, session_factory):
    _healthy(session_factory)
    payload = {"policy": "rule", "condition": "blur_s1", "seed": 0, "category": "capsule"}
    refused = client.post("/api/campaigns", json=payload)
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "SESSION_REQUIRED"
    client.post("/api/sessions", json={})
    created = client.post("/api/campaigns", json=payload)
    assert created.status_code == 201
    campaign_id = created.json()["campaign"]["id"]

    evaluator = ScriptedEvaluator(SCORES)
    pipeline = CampaignPipeline(session_factory, load_catalog(), lambda c, seed: evaluator,
                                lambda c, s, seed: {"brightness_ratio": 1.0,
                                                    "sharpness_ratio": 0.3},
                                "test:api")
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "test:api", 300)
    assert pipeline.run(job) == "completed"

    detail = client.get(f"/api/campaigns/{campaign_id}").json()["campaign"]
    assert detail["status"] == "completed"
    assert detail["baseline_auroc"] == 0.70
    assert detail["candidates"] and detail["candidates"][0]["label"]
    assert [s["step"] for s in detail["steps"]][:2] == ["c_intake", "c_quality"]
    listed = client.get("/api/campaigns").json()["campaigns"]
    assert listed[0]["id"] == campaign_id and "candidates" not in listed[0]


def test_invalid_policy_is_rejected(client):
    response = client.post("/api/campaigns", json={"policy": "llm", "condition": "clean"})
    assert response.status_code == 422


def test_matrix_endpoint_reports_the_protocol_and_progress(client):
    body = client.get("/api/experiments/matrix").json()
    assert body["protocol"]["protocol_id"] == "protocol_v1"
    assert "dbade" in body["protocol"]["policies"]
    assert body["progress"] == {}  # test veri tabanında protokol kampanyası yok
