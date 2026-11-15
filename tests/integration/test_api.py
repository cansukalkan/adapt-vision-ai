import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from adapt_vision.config import PROJECT_ROOT, Settings
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.interfaces.api import create_app
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import EXPECTED_REVISION, session_scope

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))


@pytest.fixture
def client(database_url, session_factory):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
    settings = Settings(_env_file=None, database_url=database_url)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _first_asset(client):
    return client.get("/api/assets").json()[0]


def test_health_reports_database_and_schema(client):
    body = client.get("/api/health").json()
    assert body == {"status": "ok", "database": "ok", "schema_revision": EXPECTED_REVISION,
                    "expected_revision": EXPECTED_REVISION}


def test_assets_are_listed_with_image_urls(client):
    assets = client.get("/api/assets").json()
    assert len(assets) == 6
    first = assets[0]
    assert first["image_url"] == f"/api/assets/{first['id']}/image"
    image = client.get(first["image_url"])
    assert image.status_code == 200 and image.headers["content-type"] == "image/png"


def test_create_list_and_get_case(client):
    asset = _first_asset(client)
    created = client.post("/api/cases", json={"asset_id": asset["id"], "title": "İlk vaka"})
    assert created.status_code == 201
    case = created.json()
    assert case["status"] == "queued"
    assert case["status_label"] == "Analiz sırasında"
    assert case["analysis"] is None
    assert case["asset"]["id"] == asset["id"]
    assert [c["id"] for c in client.get("/api/cases").json()] == [case["id"]]
    assert client.get(f"/api/cases/{case['id']}").json()["title"] == "İlk vaka"


def test_title_defaults_when_missing(client):
    asset = _first_asset(client)
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    assert case["title"].startswith(asset["category"])


def test_idempotent_retry_returns_200_and_conflict_returns_409(client):
    asset = _first_asset(client)
    body = {"asset_id": asset["id"], "title": "t", "idempotency_key": "k-1"}
    first = client.post("/api/cases", json=body)
    retry = client.post("/api/cases", json=body)
    conflict = client.post("/api/cases", json={**body, "title": "başka"})
    assert (first.status_code, retry.status_code) == (201, 200)
    assert retry.json()["id"] == first.json()["id"]
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"


def test_unknown_asset_and_case_return_structured_404(client):
    response = client.post("/api/cases", json={"asset_id": "ast_yok"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"
    assert client.get("/api/cases/case_yok").status_code == 404


def test_invalid_body_returns_invalid_schema(client):
    response = client.post("/api/cases", json={"title": "asset yok"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_SCHEMA"


def test_image_path_outside_allowed_roots_is_refused(client, engine):
    asset = _first_asset(client)
    with engine.begin() as connection:
        connection.execute(text("UPDATE assets SET raw_uri = '../../pyproject.toml' WHERE id = :i"),
                           {"i": asset["id"]})
    response = client.get(f"/api/assets/{asset['id']}/image")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FILE_NOT_ALLOWED"


def test_event_cursor_returns_only_newer_events(client):
    asset = _first_asset(client)
    for i in range(3):
        client.post("/api/cases", json={"asset_id": asset["id"], "title": f"v{i}"})
    page = client.get("/api/office/events", params={"after_seq": 1, "limit": 1}).json()
    assert [e["seq"] for e in page["events"]] == [2]
    assert page["last_seq"] == 6  # her vaka: case_created + job_queued
    assert page["events"][0]["event_type"] == "job_queued"
    assert client.get("/api/office/events", params={"limit": 501}).status_code == 422


def test_office_state_shows_idle_agents_in_live_mode(client):
    state = client.get("/api/office/state").json()
    assert state["mode"] == "live"
    assert len(state["agents"]) == 11  # 9 ajan + sunucu + onay masası
    assert {a["status"] for a in state["agents"]} == {"idle"}


def test_office_layout_lists_departments_agents_and_stations(client):
    layout = client.get("/api/office/layout").json()
    assert len(layout["departments"]) == 5
    assert len(layout["agents"]) == 9
    assert {s["kind"] for s in layout["stations"]} == {"server_rack", "review_desk"}


def test_unreachable_database_gives_503(database_url):
    settings = Settings(_env_file=None,
                        database_url="postgresql+psycopg://adapt:x@127.0.0.1:1/adapt_test")
    with TestClient(create_app(settings)) as test_client:
        health = test_client.get("/api/health")
        cases = test_client.get("/api/cases")
    assert health.status_code == 503 and health.json()["database"] == "unavailable"
    assert cases.status_code == 503 and cases.json()["error"]["code"] == "DB_UNAVAILABLE"
