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
    assert len(state["agents"]) == 30  # 28 ajan + sunucu + onay masası
    assert {a["status"] for a in state["agents"]} == {"idle"}


def test_office_layout_lists_departments_agents_and_stations(client):
    layout = client.get("/api/office/layout").json()
    assert len(layout["departments"]) == 5
    assert len(layout["agents"]) == 28  # DEC-019 §4
    assert {s["kind"] for s in layout["stations"]} == {"server_rack", "review_desk"}


def test_unreachable_database_gives_503(database_url):
    settings = Settings(_env_file=None,
                        database_url="postgresql+psycopg://adapt:x@127.0.0.1:1/adapt_test")
    with TestClient(create_app(settings)) as test_client:
        health = test_client.get("/api/health")
        cases = test_client.get("/api/cases")
    assert health.status_code == 503 and health.json()["database"] == "unavailable"
    assert cases.status_code == 503 and cases.json()["error"]["code"] == "DB_UNAVAILABLE"


def test_office_state_reports_worker_offline_and_queue_size(client):
    asset = _first_asset(client)
    client.post("/api/cases", json={"asset_id": asset["id"]})
    state = client.get("/api/office/state").json()
    assert state["worker"]["online"] is False
    assert state["queue"] == {"queued": 1, "running": 0}


def test_busy_worker_with_a_live_lease_counts_as_online(client, engine, session_factory):
    from adapt_vision.storage import jobs

    asset = _first_asset(client)
    client.post("/api/cases", json={"asset_id": asset["id"]})
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "pc:worker", 120)
    with engine.begin() as connection:  # son kalp atışı 5 dk önce, ama iş kirası geçerli
        connection.execute(text(
            "INSERT INTO workers (id, status, pid, current_job_id, last_seen_at) VALUES "
            "('pc:worker', 'busy', 1, :j, clock_timestamp() - interval '5 minutes')"),
            {"j": job.id})
    assert client.get("/api/office/state").json()["worker"]["online"] is True
    with engine.begin() as connection:
        connection.execute(text("UPDATE jobs SET lease_expires_at = clock_timestamp() - "
                                "interval '1 second'"))
    assert client.get("/api/office/state").json()["worker"]["online"] is False


def test_events_can_be_filtered_by_trace(client):
    asset = _first_asset(client)
    first = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    client.post("/api/cases", json={"asset_id": asset["id"]})
    page = client.get("/api/office/events", params={"trace_id": first["id"]}).json()
    assert {e["trace_id"] for e in page["events"]} == {first["id"]}
    assert [e["event_type"] for e in page["events"]] == ["case_created", "job_queued"]


def test_analyze_does_not_queue_twice_while_a_job_is_pending(client, session_factory):
    from sqlalchemy import func, select

    from adapt_vision.storage.models import Job

    asset = _first_asset(client)
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    again = client.post(f"/api/cases/{case['id']}/analyze")
    assert again.status_code == 200 and again.json()["status"] == "queued"
    with session_scope(session_factory) as session:
        assert session.scalar(select(func.count()).select_from(Job)) == 1


def test_case_detail_shows_analysis_quality_and_agent_trail(client, session_factory):
    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs
    from tests.integration.test_pipeline import FakeTools

    asset = next(a for a in client.get("/api/assets").json() if a["is_anomaly"])
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "api:test", 60)
    CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "api:test").run(job)

    detail = client.get(f"/api/cases/{case['id']}").json()
    assert detail["status"] == "auto_decided"  # net vaka (DEC-018 §1)
    assert detail["status_label"] == "Otomatik karar (net vaka)"
    analysis = detail["analysis"]
    assert analysis["score"] == 9.5 and analysis["reference_position"] == "above"
    assert any("olasılığı değildir" in note for note in analysis["notes"])
    assert detail["quality"]["flags"] == []
    from adapt_vision.agents.pipeline import STEPS

    assert [s["step"] for s in detail["trail"]] == list(STEPS)
    overlay = client.get(analysis["overlay_url"])
    assert overlay.status_code == 200 and overlay.headers["content-type"] == "image/png"
    # DEC-019 §3: şablon açıklaması; LLM varsayılan kapalı
    explanation = detail["explanation"]
    assert explanation["source"] == "template" and explanation["decision_input"] is False
    assert "kusurlu" in explanation["text"] and explanation["llm_available"] is False
    refused = client.post(f"/api/cases/{case['id']}/explanation")
    assert refused.status_code == 409


def test_optional_llm_explanation_never_changes_the_case(database_url, session_factory):
    from types import SimpleNamespace

    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs
    from tests.integration.test_pipeline import FakeTools

    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
    settings = Settings(_env_file=None, database_url=database_url, explain_llm=True)
    app = create_app(settings)
    sent = []

    def create(**kwargs):
        sent.append(kwargs)
        return SimpleNamespace(stop_reason="end_turn",
                               content=[SimpleNamespace(type="text", text="Kısa açıklama.")])

    app.state.explain_client = SimpleNamespace(beta=SimpleNamespace(
        messages=SimpleNamespace(create=create)))
    with TestClient(app) as llm_client:
        asset = next(a for a in llm_client.get("/api/assets").json() if a["is_anomaly"])
        case = llm_client.post("/api/cases", json={"asset_id": asset["id"]}).json()
        with session_scope(session_factory) as session:
            job = jobs.claim_next(session, "api:test", 60)
        CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "api:test").run(job)
        before = llm_client.get(f"/api/cases/{case['id']}").json()
        assert before["explanation"]["llm_available"] is True
        out = llm_client.post(f"/api/cases/{case['id']}/explanation").json()
        after = llm_client.get(f"/api/cases/{case['id']}").json()
    assert out["source"] == "llm" and out["text"] == "Kısa açıklama."
    assert after["status"] == before["status"] and after["triage"] == before["triage"]
    assert "image" not in str(sent[0]["messages"]) and asset["sha256"] not in str(sent)


def test_stream_sends_existing_and_newly_written_events(client, engine):
    asset = _first_asset(client)
    client.post("/api/cases", json={"asset_id": asset["id"]})  # seq 1-2
    seen = []
    with client.stream("GET", "/api/office/stream", params={"after_seq": 1}) as response:
        assert response.headers["content-type"].startswith("text/event-stream")
        lines = response.iter_lines()
        for line in lines:
            if line.startswith("id: "):
                seen.append(int(line[4:]))
                break
        with engine.begin() as connection:
            connection.execute(text(
                "INSERT INTO events (event_id, schema_version, trace_id, event_type, summary) "
                "VALUES ('evt_stream', '1.0', 't', 'tool_started', 'yeni')"))
        for line in lines:
            if line.startswith("id: "):
                seen.append(int(line[4:]))
                break
    assert seen == [2, 3]


# Ham MVTec verisi git'te yoktur (lisans ve boyut); CI'da bu testler atlanır, yerelde koşar.
NEEDS_RAW = pytest.mark.skipif(not (PROJECT_ROOT / "data/raw/mvtec_ad").is_dir(),
                               reason="yerel MVTec ham verisi gerekli (git'te yok)")


def _raw_asset(engine, image_path: str, asset_id: str) -> None:
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO assets (id, source_id, raw_uri, sha256, mime, width, height, group_id, "
            "asset_type, category) VALUES (:i, 'mvtec_ad', :u, repeat('c', 64), 'image/png', "
            "1, 1, 'g', 'image', 'capsule')"),
            {"i": asset_id, "u": f"data/raw/mvtec_ad/{image_path}"})


def _first_in(partition: str) -> str:
    split = json.loads((PROJECT_ROOT / "manifests/split_v1.json").read_text(encoding="utf-8"))
    return next(a["image_path"] for a in split["assignments"]
                if a["category"] == "capsule" and a["split"] == partition)


@NEEDS_RAW
def test_final_test_images_cannot_become_cases_or_be_served(client, engine):
    _raw_asset(engine, _first_in("final_test"), "ast_final")
    created = client.post("/api/cases", json={"asset_id": "ast_final"})
    image = client.get("/api/assets/ast_final/image")
    assert created.status_code == 403 and created.json()["error"]["code"] == "SPLIT_VIOLATION"
    assert image.status_code == 403 and image.json()["error"]["code"] == "SPLIT_VIOLATION"


@NEEDS_RAW
def test_development_images_from_raw_data_are_served(client, engine):
    _raw_asset(engine, _first_in("dev_search"), "ast_dev")
    assert client.get("/api/assets/ast_dev/image").status_code == 200


def test_model_quality_reports_dev_measurements_and_404_for_unknown(client):
    quality = client.get("/api/models/quality/capsule").json()
    assert quality["models"]["mobilenet"]["partition"] == "dev_search"
    assert 0 <= quality["models"]["mobilenet"]["image"]["auroc"] <= 1
    assert client.get("/api/models/quality/yok").status_code == 404


def test_human_review_is_recorded_and_changes_the_case_status(client, session_factory):
    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs
    from tests.integration.test_pipeline import FakeTools

    asset = next(a for a in client.get("/api/assets").json() if a["is_anomaly"])
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    early = client.post(f"/api/cases/{case['id']}/review", json={"decision": "approve"})
    assert early.status_code == 409  # analiz bitmeden karar verilmez
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "api:test", 60)
    CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "api:test").run(job)

    detail = client.get(f"/api/cases/{case['id']}").json()
    assert detail["route"]["route"] == "standart" and detail["verdict"]["status"] == "clear"
    more = client.post(f"/api/cases/{case['id']}/review",
                       json={"decision": "needs_evidence", "note": "Yakın çekim gerekli"}).json()
    assert more["status"] == "needs_evidence"
    done = client.post(f"/api/cases/{case['id']}/review", json={"decision": "approve"}).json()
    assert done["status"] == "approved" and done["status_label"] == "İnsan onayladı"
    assert [r["decision"] for r in done["reviews"]] == ["approve", "needs_evidence"]
    assert client.post(f"/api/cases/{case['id']}/review",
                       json={"decision": "reject"}).status_code == 409
    assert client.post(f"/api/cases/{case['id']}/review",
                       json={"decision": "maybe"}).status_code == 422
    events = client.get("/api/office/events", params={"trace_id": case["id"],
                                                       "limit": 500}).json()["events"]
    assert events[-1]["event_type"] == "review_completed"
    assert events[-1]["role_id"] == "human_review"


class FakeConsistencyTools:
    def consistency_evidence(self, path, category):
        from tests.integration.test_pipeline import FakeTools

        FakeTools().heatmap(path, category)  # artifacts/test_heatmaps/o.png
        views = [{"name": n, "label": n, "score": s, "ratio": s, "defect": s > 1.0,
                  "overlay_uri": "artifacts/test_heatmaps/o.png"}
                 for n, s in (("original", 1.2), ("rot+5", 0.9))]
        return {"version": "tta_v1", "views": views, "consistent": False, "agreement": 0.5,
                "verdict_text": "Tutarsız: 2 kopyanın 1'i kusurlu, 1'i sağlam diyor."}


def test_asking_for_more_evidence_queues_the_consistency_check(client, session_factory):
    from adapt_vision.agents.consistency_runner import ConsistencyRunner
    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs
    from tests.integration.test_pipeline import FakeTools

    asset = next(a for a in client.get("/api/assets").json() if a["is_anomaly"])
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "api:test", 60)
    CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "api:test").run(job)
    assert client.get(f"/api/cases/{case['id']}").json()["consistency"] is None

    client.post(f"/api/cases/{case['id']}/review", json={"decision": "needs_evidence"})
    with session_scope(session_factory) as session:
        evidence_job = jobs.claim_next(session, "api:test", 60, (jobs.CASE_EVIDENCE,))
    assert evidence_job is not None and evidence_job.case_id == case["id"]
    runner = ConsistencyRunner(session_factory, PROJECT_ROOT, FakeConsistencyTools(),
                               "api:test", "heatmap_specialist")
    assert runner.run(evidence_job) == "completed"

    detail = client.get(f"/api/cases/{case['id']}").json()
    assert detail["status"] == "needs_evidence"  # karar yine insanın
    found = detail["consistency"]
    assert found["status"] == "completed" and found["consistent"] is False
    assert [v["image_url"] for v in found["views"]] == [
        f"/api/cases/{case['id']}/consistency/0", f"/api/cases/{case['id']}/consistency/1"]
    assert all("overlay_uri" not in v for v in found["views"])  # dosya yolu dışarı verilmez
    assert client.get(found["views"][1]["image_url"]).status_code == 200
    assert client.get(f"/api/cases/{case['id']}/consistency/5").status_code == 404
    done = client.post(f"/api/cases/{case['id']}/review", json={"decision": "approve"}).json()
    assert done["status"] == "approved"


GALLERY = json.loads((PROJECT_ROOT / "demo/gallery/gallery.json").read_text(encoding="utf-8"))


def test_gallery_images_are_served_and_seeded_without_duplicates(client, session_factory):
    with session_scope(session_factory) as session:
        first = repo.seed_fixtures(session, GALLERY, MVTEC_SOURCE)
    with session_scope(session_factory) as session:
        again = repo.seed_fixtures(session, GALLERY, MVTEC_SOURCE)
    assert first.inserted == len(GALLERY["fixtures"]) and again.inserted == 0
    assets = client.get("/api/assets").json()
    assert len(assets) == len(FIXTURES["fixtures"]) + len(GALLERY["fixtures"])
    gallery_asset = next(a for a in assets if a["category"] == "zipper")
    assert client.get(gallery_asset["image_url"]).status_code == 200


def test_project_summary_endpoint(client):
    body = client.get("/api/project/summary").json()
    assert body["agents"]["total"] == 28
    assert body["final"]["available"] is True
    assert {"split", "gallery", "models", "decisions", "current_sprint"} <= body.keys()


def test_architecture_endpoint_reports_all_ten_components(client):
    body = client.get("/api/project/architecture").json()
    components = {c["id"]: c for c in body["components"]}
    assert set(components) == {str(i) for i in range(1, 11)}
    assert components["3"]["ok"] is None  # LLM kapsam dışı
    for key in ("1", "4", "6", "8", "9"):
        assert components[key]["ok"] is True, components[key]
    assert body["case_graph"]["nodes"][0] == {"step": "claim", "requires": "queue.claim",
                                              "role": "supervisor", "optional": False}


class FakeFeedbackTools:
    def __init__(self):
        self.applied = []

    def apply_feedback(self, category, image):
        self.applied.append((category, image))
        return {"version": "v3.2-gb1", "promoted": True, "category": category,
                "summary": "v3.2-gb1 kaydedildi ve etkinleştirildi."}


def test_reject_on_a_defect_verdict_feeds_the_candidate_queue_and_the_bank(client,
                                                                             session_factory):
    """DEC-018 §2: "reddet: aslında sağlam" → aday kuyruğu → ikinci insan onayı → banka işi."""
    from adapt_vision.agents.bank_update_runner import BankUpdateRunner
    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs
    from tests.integration.test_pipeline import FakeTools

    asset = next(a for a in client.get("/api/assets").json() if a["is_anomaly"])
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "api:test", 60)
    CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "api:test").run(job)
    assert client.get("/api/bank-candidates").json() == []

    # otomatik karar alan vaka da insan tarafından düzeltilebilir
    done = client.post(f"/api/cases/{case['id']}/review",
                       json={"decision": "reject", "note": "aslında sağlam"}).json()
    assert done["status"] == "rejected"
    queue = client.get("/api/bank-candidates").json()
    assert len(queue) == 1 and queue[0]["status"] == "pending"
    assert queue[0]["case_id"] == case["id"] and queue[0]["score"] == 9.5

    decided = client.post(f"/api/bank-candidates/{queue[0]['id']}/decision",
                          json={"decision": "approve"}).json()
    assert decided["status"] == "approved"
    again = client.post(f"/api/bank-candidates/{queue[0]['id']}/decision",
                        json={"decision": "approve"})
    assert again.status_code == 409  # tek karar
    with session_scope(session_factory) as session:
        update = jobs.claim_next(session, "api:test", 60, (jobs.BANK_UPDATE,))
    assert update is not None and update.payload["candidate_id"] == queue[0]["id"]
    tools = FakeFeedbackTools()
    runner = BankUpdateRunner(session_factory, PROJECT_ROOT, tools, "api:test", "bank_keeper")
    assert runner.run(update) == "completed"
    assert len(tools.applied) == 1 and tools.applied[0][0] == asset["category"]
    final = client.get("/api/bank-candidates").json()[0]
    assert final["status"] == "applied" and final["result"]["version"] == "v3.2-gb1"


def test_declined_candidate_queues_no_bank_update(client, session_factory):
    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs
    from tests.integration.test_pipeline import FakeTools

    asset = next(a for a in client.get("/api/assets").json() if a["is_anomaly"])
    case = client.post("/api/cases", json={"asset_id": asset["id"]}).json()
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, "api:test", 60)
    CasePipeline(session_factory, PROJECT_ROOT, FakeTools(), "api:test").run(job)
    client.post(f"/api/cases/{case['id']}/review", json={"decision": "reject"})
    candidate = client.get("/api/bank-candidates").json()[0]
    out = client.post(f"/api/bank-candidates/{candidate['id']}/decision",
                      json={"decision": "decline"}).json()
    assert out["status"] == "declined"
    with session_scope(session_factory) as session:
        assert jobs.claim_next(session, "api:test", 60, (jobs.BANK_UPDATE,)) is None
    bad = client.post(f"/api/bank-candidates/{candidate['id']}/decision", json={"decision": "x"})
    assert bad.status_code == 422
