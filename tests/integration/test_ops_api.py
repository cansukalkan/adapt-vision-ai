"""İşletim uçları: canlılık/hazırlık, veri tabanı kapalıyken davranış, API anahtarı,
istek sınırı ve istek kimliği."""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from adapt_vision.config import PROJECT_ROOT, Settings
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))
DEAD_DB = "postgresql+psycopg://adapt:wrong@127.0.0.1:1/adapt_test"


def _client(database_url, **overrides):
    settings = Settings(_env_file=None, database_url=database_url, **overrides)
    return TestClient(create_app(settings))


@pytest.fixture
def seeded(session_factory):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)


def test_live_and_ready_report_database_schema_and_worker(database_url, seeded):
    with _client(database_url) as client:
        assert client.get("/api/health/live").json() == {"status": "alive"}
        ready = client.get("/api/health/ready")
        body = ready.json()
        assert ready.status_code == 200 and body["status"] == "ready"
        assert body["database"] == "ok" and body["schema"] == "ok"
        assert body["worker"]["online"] is False  # testte worker çalışmıyor; açıkça görünür


def test_database_down_keeps_process_alive_but_not_ready():
    with _client(DEAD_DB) as client:
        assert client.get("/api/health/live").status_code == 200
        ready = client.get("/api/health/ready")
        assert ready.status_code == 503 and ready.json()["database"] == "unavailable"
        health = client.get("/api/health")
        assert health.status_code == 503 and health.json()["database"] == "unavailable"
        cases = client.get("/api/cases")  # veri isteyen uç anlaşılır hata döner
        assert cases.status_code == 503
        assert cases.json()["error"]["code"] == "DB_UNAVAILABLE"


def test_api_key_protects_writes_only_when_configured(database_url, seeded):
    with _client(database_url, api_key="s3cret") as client:
        asset_id = client.get("/api/assets").json()[0]["id"]  # okuma açık
        denied = client.post("/api/cases", json={"asset_id": asset_id})
        assert denied.status_code == 401
        assert denied.json()["error"]["code"] == "UNAUTHORIZED"
        wrong = client.post("/api/cases", json={"asset_id": asset_id},
                            headers={"X-API-Key": "nope"})
        assert wrong.status_code == 401
        ok = client.post("/api/cases", json={"asset_id": asset_id},
                         headers={"X-API-Key": "s3cret"})
        assert ok.status_code == 201
    with _client(database_url) as client:  # anahtar ayarlı değil: yerel demo değişmez
        asset_id = client.get("/api/assets").json()[0]["id"]
        assert client.post("/api/cases", json={"asset_id": asset_id}).status_code == 201


def test_rate_limit_returns_429_with_retry_after(database_url, seeded):
    with _client(database_url, rate_limit_per_minute=2) as client:
        asset_id = client.get("/api/assets").json()[0]["id"]
        codes = [client.post("/api/cases", json={"asset_id": asset_id}).status_code
                 for _ in range(3)]
        assert codes[:2] == [201, 201] and codes[2] == 429
        limited = client.post("/api/cases", json={"asset_id": asset_id})
        assert limited.json()["error"]["code"] == "RATE_LIMITED"
        assert int(limited.headers["Retry-After"]) >= 1
        assert client.get("/api/cases").status_code == 200  # okuma sınırlanmaz


def test_request_id_is_echoed_or_generated(database_url, seeded):
    with _client(database_url) as client:
        given = client.get("/api/health", headers={"X-Request-ID": "trace-123"})
        assert given.headers["X-Request-ID"] == "trace-123"
        assert len(client.get("/api/health").headers["X-Request-ID"]) == 16
