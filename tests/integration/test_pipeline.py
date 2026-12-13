import json
import shutil

import pytest
from sqlalchemy import select

from adapt_vision.agents import pipeline as pipeline_module
from adapt_vision.agents.pipeline import STEPS, CasePipeline
from adapt_vision.agents.tools import ToolResult
from adapt_vision.config import PROJECT_ROOT
from adapt_vision.data.commands import MVTEC_SOURCE
from adapt_vision.office.layout import load_layout
from adapt_vision.storage import jobs
from adapt_vision.storage import repositories as repo
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import (
    AgentMessageRow,
    AgentResult,
    Case,
    Event,
    Job,
    Prediction,
)

FIXTURES = json.loads((PROJECT_ROOT / "demo/fixtures/fixtures.json").read_text(encoding="utf-8"))
WORKER = "test:worker"


class FakeTools:
    """Görsel modelin yerine geçen hızlı sahte araç takımı (gerçek model test_vision.py'de).

    ``score``: ana skor; ``illum_score``: ışık normalizasyonlu skor; ``classic_above``: klasik
    modelin kararı.
    """

    def __init__(self, score=9.5, reference=7.0, illum_score=9.0, classic_above=True):
        self.score, self.reference = score, reference
        self.illum_score, self.classic_above = illum_score, classic_above
        self.calls: dict[str, int] = {}

    def _count(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1

    def split_check(self, path, source_path=None):
        self._count("split")
        return {"partition": "dev_search", "demo_copy": True, "checked_path": "x"}

    def duplicates(self, path, category, calibration):
        self._count("duplicates")
        return {"checked": False, "reason": "test: ölçü yok"}

    def bank(self, category, progress):
        self._count("bank")
        progress(50, 100)
        progress(100, 100)
        return {"bank": {"name": category, "n_bank_images": 90},
                "normal_reference_max": self.reference, "reference_scores": [self.reference],
                "model_version": "fake-v1"}

    def features(self, path, category, variant):
        self._count(f"features:{variant}")
        return {"shape": [196, 48], "variant": variant, "encoder": "fake"}

    def match(self, path, category, variant):
        self._count(f"match:{variant}")
        score = self.illum_score if variant else self.score
        return {"score": score, "normal_reference_max": self.reference,
                "ratio_to_reference": round(score / self.reference, 4), "variant": variant,
                "grid_max_position": [3, 4]}

    def heatmap(self, path, category):
        self._count("heatmap")
        out = PROJECT_ROOT / "artifacts" / "test_heatmaps"
        out.mkdir(parents=True, exist_ok=True)
        for name in ("h.png", "o.png"):
            shutil.copyfile(path, out / name)
        return {"heatmap_uri": "artifacts/test_heatmaps/h.png",
                "overlay_uri": "artifacts/test_heatmaps/o.png"}

    def classic(self, path, category):
        self._count("classic")
        return {"model": "classic", "score": 5.0, "normal_reference_max": 4.0,
                "above_reference": self.classic_above, "ratio_to_reference": 1.25}

    def error_profile(self, category):
        return {"available": True, "weakest_defect_types": {"scratch": 0.69}}


def _setup(session_factory, tools):
    with session_scope(session_factory) as session:
        repo.seed_fixtures(session, FIXTURES, MVTEC_SOURCE)
        asset = next(a for a in repo.list_assets(session) if a.is_anomaly)
        case, _ = repo.create_case(session, asset.id, "Test vakası", None, None)
    return case, CasePipeline(session_factory, PROJECT_ROOT, tools, WORKER)


@pytest.fixture
def setup(session_factory):
    tools = FakeTools()
    case, pipeline = _setup(session_factory, tools)
    return session_factory, case, tools, pipeline


def _claim(factory):
    with session_scope(factory) as session:
        return jobs.claim_next(session, WORKER, 60)


def _live_events(factory):
    with session_scope(factory) as session:
        return [(e.event_type, e.role_id, e.target_role_id, e.status)
                for e in session.scalars(select(Event).order_by(Event.seq))]


def _steps(factory):
    with session_scope(factory) as session:
        return [r.step for r in session.scalars(select(AgentResult)
                                                 .order_by(AgentResult.created_at))]


def test_standard_chain_hands_off_through_every_sub_role_in_order(setup):
    factory, case, tools, pipeline = setup
    assert pipeline.run(_claim(factory)) == "completed"
    started = [r for t, r, _, _ in _live_events(factory) if t == "tool_started"]
    assert started == [
        "queue_manager", "supervisor", "router", "integrity_checker", "split_guardian",
        "quality_inspector", "duplicate_detector", "data_reliability", "bank_keeper",
        "feature_extractor", "patch_matcher", "heatmap_artist", "lineage_keeper",
        "vision_analyst", "router", "schema_gatekeeper", "permission_gatekeeper", "validator",
        "router", "evidence_researcher", "validator", "maintenance_advisor", "reporter",
            "acceptance_judge", "supervisor"]
    events = _live_events(factory)
    # DEC-018 §1: net vaka (oran sınırdan uzak, modeller aynı tarafta) otomatik karar alır
    assert events[-1] == ("auto_decided", "router", None, "completed")
    assert any(t == "tool_progress" and r == "bank_keeper" for t, r, _, _ in events)
    assert _steps(factory) == list(STEPS)


def test_every_role_that_works_exists_in_the_thirty_agent_office(setup):
    factory, case, tools, pipeline = setup
    pipeline.run(_claim(factory))
    roles = {r for _, r, _, _ in _live_events(factory) if r}
    assert roles <= set(load_layout().role_ids())


def test_clear_case_is_auto_decided_with_a_prediction(setup):
    factory, case, tools, pipeline = setup
    pipeline.run(_claim(factory))
    with session_scope(factory) as session:
        assert session.get(Case, case.id).status == "auto_decided"
        triage = session.scalars(select(AgentResult).where(
            AgentResult.step == "triage")).one()
        assert triage.role_id == "router" and triage.output["route"] == "auto"
        assert triage.output["decision"] == "defect"
        prediction = session.scalars(select(Prediction)).one()
        assert prediction.score == 9.5 and prediction.case_id == case.id
        assert session.scalars(select(Job)).one().status == "completed"


def test_messages_are_written_and_gated_for_every_step(setup):
    factory, case, tools, pipeline = setup
    pipeline.run(_claim(factory))
    with session_scope(factory) as session:
        rows = session.scalars(select(AgentMessageRow)).all()
        assert {r.step for r in rows} == set(STEPS) - {"schema", "permission"} | {
            "validate", "report", "finalize"}
        assert all(r.gate in ("accepted", "corrected") for r in rows)
        assert all(r.body["tool_result_ids"] for r in rows)


def test_clear_case_calls_no_extra_expert_and_records_why(setup):
    factory, case, tools, pipeline = setup
    pipeline.run(_claim(factory))
    with session_scope(factory) as session:
        review = session.scalars(select(AgentResult).where(
            AgentResult.step == "route_review")).one().output
    assert review["route"] == "standart" and review["optional_steps"] == []
    skipped = {n["role_id"] for n in review["not_called"]}
    assert {"failure_analyst", "dbade_decision"} <= skipped
    # İkinci görüş adımı çağrılmadı; klasik model yalnız Yönlendirme'de bir kez (çelişki denetimi)
    assert tools.calls.get("classic") == 1


def test_with_auto_routing_off_every_case_goes_to_the_human(session_factory):
    case, pipeline = _setup(session_factory, FakeTools())
    pipeline.auto_route = False
    pipeline.run(_claim(session_factory))
    with session_scope(session_factory) as session:
        assert session.get(Case, case.id).status == "awaiting_review"
        triage = session.scalars(select(AgentResult).where(
            AgentResult.step == "triage")).one().output
        assert triage["route"] == "human" and "kapalı" in triage["reasons"][0]


def test_score_near_reference_routes_to_failure_analyst_second_opinion(session_factory):
    tools = FakeTools(score=7.3, reference=7.0, classic_above=True)  # oran 1,04
    case, pipeline = _setup(session_factory, tools)
    assert pipeline.run(_claim(session_factory)) == "completed"
    steps = _steps(session_factory)
    assert steps[steps.index("permission") + 1:steps.index("validate")] == [
        "budget", "second_opinion"]
    assert tools.calls["classic"] == 1
    with session_scope(session_factory) as session:
        validate = session.scalars(select(AgentResult).where(
            AgentResult.step == "validate")).one().output
    assert validate["verdict"]["status"] == "clear"


def test_models_that_disagree_give_insufficient_evidence(session_factory):
    tools = FakeTools(score=7.3, reference=7.0, classic_above=False)
    case, pipeline = _setup(session_factory, tools)
    pipeline.run(_claim(session_factory))
    with session_scope(session_factory) as session:
        validate = session.scalars(select(AgentResult).where(
            AgentResult.step == "validate")).one().output
    assert validate["verdict"]["status"] == "insufficient_evidence"
    assert validate["proposed_action"] == "abstain"
    events = _live_events(session_factory)
    assert events[-1][0] == "review_requested"


def test_dark_image_routes_to_reanalysis_with_illumination_normalisation(
        session_factory, monkeypatch):
    def dark(root, asset):
        return ToolResult(True, "Kalite uyarısı: çok karanlık", {"measurements": {}},
                          flags=["underexposed"])

    monkeypatch.setattr(pipeline_module, "check_quality", dark)
    tools = FakeTools(score=9.5, illum_score=6.0)  # düzeltmeyle referans içine iniyor
    case, pipeline = _setup(session_factory, tools)
    pipeline.run(_claim(session_factory))
    steps = _steps(session_factory)
    assert steps[steps.index("permission") + 1:steps.index("validate")] == [
        "budget", "reanalysis_features", "reanalysis_match", "reanalysis"]
    assert tools.calls["match:illum_norm"] == 1
    with session_scope(session_factory) as session:
        validate = session.scalars(select(AgentResult).where(
            AgentResult.step == "validate")).one().output
        data = session.scalars(select(AgentResult).where(AgentResult.step == "data")).one()
    assert data.output["proposed_action"] == "request_reanalysis_illum_norm"
    assert validate["verdict"]["status"] == "insufficient_evidence"  # iki analiz çelişiyor


def test_permission_gate_blocks_an_action_outside_the_role_catalog(session_factory, monkeypatch):
    from adapt_vision.domain import messages

    original = messages.load_permissions()
    restricted = {**original, "data_reliability": ("none",)}
    monkeypatch.setattr(pipeline_module, "permission_gate",
                        lambda message, permissions=None: messages.permission_gate(
                            message, restricted))
    monkeypatch.setattr(pipeline_module, "check_quality", lambda root, asset: ToolResult(
        True, "karanlık", {}, flags=["underexposed"]))
    tools = FakeTools()
    case, pipeline = _setup(session_factory, tools)
    pipeline.run(_claim(session_factory))
    steps = _steps(session_factory)
    assert "reanalysis" not in steps and "match:illum_norm" not in tools.calls
    events = _live_events(session_factory)
    assert any(t == "tool_failed" and r == "permission_gatekeeper" for t, r, _, _ in events)


def test_a_broken_file_stops_the_chain_at_the_integrity_checker(setup, engine):
    factory, case, tools, pipeline = setup
    from sqlalchemy import text
    with engine.begin() as connection:
        connection.execute(text("UPDATE assets SET sha256 = repeat('0', 64) WHERE id = :i"),
                           {"i": case.asset_id})
    assert pipeline.run(_claim(factory)) == "failed"
    with session_scope(factory) as session:
        assert session.get(Case, case.id).status == "failed"
        assert session.scalars(select(Prediction)).all() == []
    events = _live_events(factory)
    assert ("tool_failed", "integrity_checker", None, "failed") in events
    assert "bank" not in tools.calls
    assert events[-1][0] == "chain_stopped"


def test_a_tool_error_is_retried_once(setup):
    factory, case, tools, pipeline = setup
    original = tools.heatmap
    state = {"n": 0}

    def flaky(path, category):
        state["n"] += 1
        if state["n"] == 1:
            raise RuntimeError("geçici hata")
        return original(path, category)

    tools.heatmap = flaky
    assert pipeline.run(_claim(factory)) == "completed"
    with session_scope(factory) as session:
        heat = session.scalars(select(AgentResult).where(AgentResult.step == "heatmap")).one()
    assert heat.output["retried"] is True


def test_an_interrupted_job_does_not_repeat_completed_steps(setup):
    factory, case, tools, pipeline = setup
    job = _claim(factory)
    pipeline.run(job, stop_after="vision")
    with session_scope(factory) as session:
        assert jobs.reconcile_orphaned(session, WORKER) == [job.id]
    assert pipeline.run(_claim(factory)) == "completed"
    assert tools.calls["bank"] == 1 and tools.calls["match:None"] == 1
    with session_scope(factory) as session:
        assert len(session.scalars(select(Prediction)).all()) == 1


def test_graceful_stop_releases_the_job_and_a_later_run_finishes_it(setup):
    factory, case, tools, pipeline = setup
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

    factory, case, tools, _ = setup
    monkeypatch.setattr(worker_module, "make_case_tools", lambda settings: tools)
    settings = Settings(_env_file=None, database_url=database_url)
    worker_module.Worker(settings, worker_id="test:w2", log=lambda m: None).run(once=True)
    with session_scope(factory) as session:
        assert session.get(Case, case.id).status == "auto_decided"
        assert session.get(WorkerRow, "test:w2").status == "stopped"


def test_report_claims_are_checked_against_the_evidence_collection(setup):
    factory, case, tools, pipeline = setup
    pipeline.run(_claim(factory))
    with session_scope(factory) as session:
        outputs = {r.step: r.output for r in session.scalars(select(AgentResult))}
    evidence = outputs["evidence"]
    method = next(c for c in evidence["claims"] if c["claim_id"] == "c_method")
    assert method["evidence"] and method["evidence"][0]["license"] == "CC0-1.0"
    assert outputs["claim_check"]["supported"] == outputs["claim_check"]["total"]
    assert outputs["maintenance"]["priority"] == "yüksek"  # skor referansın üstünde
    assert outputs["maintenance"]["proposed_action"] == "none"
    assert outputs["report"]["claims_total"] == outputs["claim_check"]["total"]


def test_a_claim_without_evidence_is_marked_unsupported_not_invented(session_factory):
    case, pipeline = _setup(session_factory, FakeTools())
    pipeline.evidence_search = lambda query: []  # koleksiyonda hiçbir şey bulunamasın
    pipeline.run(_claim(session_factory))
    with session_scope(session_factory) as session:
        check = session.scalars(select(AgentResult).where(
            AgentResult.step == "claim_check")).one().output
    assert check["unsupported"] == ["c_method"] and check["supported"] == 1


def test_worker_survives_a_lost_database_connection_and_resumes(setup, database_url,
                                                                monkeypatch):
    """PB-51: bağlantı kopunca süreç kapanmaz; yeniden bağlanıp vakayı bitirir."""
    import psycopg

    from adapt_vision.config import Settings
    from adapt_vision.execution import worker as worker_module

    factory, case, tools, _ = setup
    monkeypatch.setattr(worker_module, "make_case_tools", lambda settings: tools)
    settings = Settings(_env_file=None, database_url=database_url)
    logs = []
    worker = worker_module.Worker(settings, worker_id="test:w3", log=logs.append)
    worker._sleep = lambda seconds: None
    real_serve = worker._serve
    calls = {"n": 0}

    def flaky(once):
        calls["n"] += 1
        if calls["n"] < 3:
            raise psycopg.OperationalError("server closed the connection unexpectedly")
        real_serve(True)  # üçüncü denemede bağlanır ve bir iş işler

    worker._serve = flaky
    worker.run()
    assert worker.reconnects == 2
    assert sum("bağlantısı koptu" in m for m in logs) == 2
    with session_scope(factory) as session:
        assert session.get(Case, case.id).status == "auto_decided"
