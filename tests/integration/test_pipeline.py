import json
import shutil

import pytest
from sqlalchemy import select

from adapt_vision.agents.pipeline import STEPS, CasePipeline
from adapt_vision.config import PROJECT_ROOT
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.storage import jobs
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import AgentResult, Case, Event, Job, Prediction

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))
WORKER = "test:worker"


class FakeVision:
    """Görsel modelin yerine geçen hızlı sahte araç (gerçek model test_vision.py'de sınanır)."""

    def __init__(self, tmp_path):
        self.tmp_path = tmp_path
        self.calls = 0

    def __call__(self, image_path, category, progress):
        self.calls += 1
        progress(50, 100)
        progress(100, 100)
        out = PROJECT_ROOT / "artifacts" / "test_heatmaps"
        out.mkdir(parents=True, exist_ok=True)
        for name in ("h.png", "o.png"):
            shutil.copyfile(image_path, out / name)
        return {"score": 9.5, "normal_reference_max": 7.0, "reference_scores": [7.0],
                "heatmap_uri": "artifacts/test_heatmaps/h.png",
                "overlay_uri": "artifacts/test_heatmaps/o.png",
                "model_version": "fake-v1", "bank": {"name": category},
                "grid_max_position": [3, 4]}


@pytest.fixture
def setup(session_factory, tmp_path):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
        asset = next(a for a in repo.list_assets(session) if a.is_anomaly)
        case, _ = repo.create_case(session, asset.id, "Test vakası", None, None)
    vision = FakeVision(tmp_path)
    pipeline = CasePipeline(session_factory, PROJECT_ROOT, vision, WORKER)
    return session_factory, case, vision, pipeline


def _claim(factory):
    with session_scope(factory) as session:
        return jobs.claim_next(session, WORKER, 60)


def _live_events(factory):
    with session_scope(factory) as session:
        return [(e.event_type, e.role_id, e.target_role_id, e.status)
                for e in session.scalars(select(Event).order_by(Event.seq))]


def test_full_chain_produces_events_in_the_documented_order(setup):
    factory, case, vision, pipeline = setup
    job = _claim(factory)
    assert pipeline.run(job) == "completed"
    events = [e for e in _live_events(factory) if e[0] not in ("tool_progress",)]
    flow = [(t, r, tgt) for t, r, tgt, _ in events if t in ("handoff", "tool_started")]
    assert flow == [
        ("tool_started", "supervisor", None),
        ("handoff", "supervisor", "data_reliability"),
        ("tool_started", "data_reliability", None),
        ("handoff", "data_reliability", "vision_analyst"),
        ("tool_started", "vision_analyst", None),
        ("handoff", "vision_analyst", "validator"),
        ("tool_started", "validator", None),
        ("handoff", "validator", "supervisor"),
        ("tool_started", "supervisor", None),
    ]
    assert events[-1] == ("review_requested", "human_review", None, "waiting_human")
    assert any(t == "tool_progress" and r == "vision_analyst"
               for t, r, _, _ in _live_events(factory))


def test_case_ends_awaiting_review_with_a_prediction_and_step_results(setup):
    factory, case, vision, pipeline = setup
    pipeline.run(_claim(factory))
    with session_scope(factory) as session:
        stored = session.get(Case, case.id)
        prediction = session.scalars(select(Prediction)).one()
        steps = [r.step for r in session.scalars(select(AgentResult)
                                                  .order_by(AgentResult.created_at))]
        job = session.scalars(select(Job)).one()
    assert stored.status == "awaiting_review"
    assert prediction.score == 9.5 and prediction.case_id == case.id
    assert steps == list(STEPS)
    assert job.status == "completed"


def test_routing_decision_explains_roles_that_were_not_called(setup):
    factory, case, vision, pipeline = setup
    pipeline.run(_claim(factory))
    with session_scope(factory) as session:
        intake = session.scalars(select(AgentResult).where(AgentResult.step == "intake")).one()
    route = intake.output["route"]
    skipped = {item["role_id"]: item["reason"] for item in intake.output["not_called"]}
    assert route == ["data_reliability", "vision_analyst", "validator"]
    assert {"failure_analyst", "evidence_researcher", "dbade_decision"} <= set(skipped)
    assert "belge" in skipped["evidence_researcher"]


def test_a_broken_file_stops_the_chain_and_fails_the_case(setup, engine):
    factory, case, vision, pipeline = setup
    from sqlalchemy import text
    with engine.begin() as connection:
        connection.execute(text("UPDATE assets SET sha256 = repeat('0', 64) WHERE id = :i"),
                           {"i": case.asset_id})
    assert pipeline.run(_claim(factory)) == "failed"
    with session_scope(factory) as session:
        assert session.get(Case, case.id).status == "failed"
        assert session.scalars(select(Prediction)).all() == []
    events = _live_events(factory)
    assert ("tool_failed", "data_reliability", None, "failed") in events
    assert vision.calls == 0
    assert events[-1][0] == "chain_stopped"


def test_an_interrupted_job_does_not_repeat_completed_steps(setup):
    factory, case, vision, pipeline = setup
    job = _claim(factory)
    pipeline.run(job, stop_after="vision")  # worker vision adımından sonra kapandı gibi
    with session_scope(factory) as session:
        assert jobs.reconcile_orphaned(session, WORKER) == [job.id]
    again = _claim(factory)
    assert pipeline.run(again) == "completed"
    assert vision.calls == 1  # görsel analiz tekrar yapılmadı
    with session_scope(factory) as session:
        assert len(session.scalars(select(Prediction)).all()) == 1


def test_graceful_stop_releases_the_job_and_a_later_run_finishes_it(setup):
    factory, case, vision, pipeline = setup
    job = _claim(factory)
    assert pipeline.run(job, should_stop=lambda: True) == "paused"
    with session_scope(factory) as session:
        paused = session.get(Job, job.id)
        assert (paused.status, paused.attempts) == ("queued", 0)
    assert pipeline.run(_claim(factory)) == "completed"
    assert ("job_paused", None, None, "paused") in _live_events(factory)


def test_worker_processes_one_queued_case_end_to_end(setup, database_url, monkeypatch):
    from adapt_vision.config import Settings
    from adapt_vision.execution import worker as worker_module
    from adapt_vision.storage.models import Worker as WorkerRow

    factory, case, vision, _ = setup
    monkeypatch.setattr(worker_module, "make_vision_tool", lambda settings: vision)
    settings = Settings(_env_file=None, database_url=database_url)
    worker_module.Worker(settings, worker_id="test:w2", log=lambda m: None).run(once=True)
    with session_scope(factory) as session:
        assert session.get(Case, case.id).status == "awaiting_review"
        assert session.get(WorkerRow, "test:w2").status == "stopped"
