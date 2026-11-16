import pytest
from sqlalchemy import select, text

from adapt_vision.agents.campaign_pipeline import CampaignPipeline
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.experiments.policies import load_catalog
from adapt_vision.storage import campaigns_repo, jobs
from adapt_vision.storage import sessions_repo as sessions
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.health_repo import save_health_run
from adapt_vision.storage.models import Campaign, CampaignCandidate, Event
from tests.unit.test_policies_campaign import ScriptedEvaluator

CATALOG = load_catalog()
WORKER = "test:camp"
SCORES = {((), "blur_s1"): 0.70, ((), "clean"): 0.85,
          (("input_size",), "blur_s1"): 0.75, (("input_size",), "clean"): 0.86}


def _healthy(session, allowed=True):
    save_health_run(session, {"category": "capsule", "version": "t", "issues": [],
                              "summary": {"experiments_allowed": allowed, "blocking": 0}},
                    "a" * 64)


def _pipeline(factory, evaluator):
    return CampaignPipeline(factory, CATALOG, lambda category, seed: evaluator,
                            lambda category, spec, seed: {"brightness_ratio": 1.0,
                                                    "sharpness_ratio": 0.3}, WORKER)


def _campaign(factory, policy="rule"):
    with session_scope(factory) as session:
        _healthy(session)
        sessions.start_session(session)
        campaign = campaigns_repo.create_campaign(session, policy=policy, category="capsule",
                                                  condition="blur_s1", seed=0, catalog=CATALOG)
        return campaign.id


def _claim(factory):
    with session_scope(factory) as session:
        return jobs.claim_next(session, WORKER, 300)


def test_campaign_needs_a_healthy_dataset_and_an_open_session(session_factory):
    with pytest.raises(AppError) as no_health, session_scope(session_factory) as session:
        campaigns_repo.create_campaign(session, policy="fixed", category="capsule",
                                       condition="clean", seed=0, catalog=CATALOG)
    assert no_health.value.code is ErrorCode.QUALITY_BLOCKED
    with session_scope(session_factory) as session:
        _healthy(session)
    with pytest.raises(AppError) as no_session, session_scope(session_factory) as session:
        campaigns_repo.create_campaign(session, policy="fixed", category="capsule",
                                       condition="clean", seed=0, catalog=CATALOG)
    assert no_session.value.code is ErrorCode.SESSION_REQUIRED


def test_rule_campaign_runs_agents_records_candidates_and_completes(session_factory):
    campaign_id = _campaign(session_factory)
    evaluator = ScriptedEvaluator(SCORES)
    assert _pipeline(session_factory, evaluator).run(_claim(session_factory)) == "completed"
    with session_scope(session_factory) as session:
        campaign = session.get(Campaign, campaign_id)
        rows = campaigns_repo.candidates(session, campaign_id)
        roles = {e.role_id for e in session.scalars(select(Event).where(
            Event.trace_id == campaign_id))}
    assert rows[0].action_id == "d_resolution_320"  # bulanıklık sinyali → önce çözünürlük
    assert rows[0].decision == "accepted"
    assert campaign.status == "completed" and campaign.incumbent["config"]["input_size"] == 320
    assert {"campaign_manager", "condition_designer", "lineage_keeper", "failure_analyst",
            "policy_selector", "experiment_planner", "cost_estimator", "session_manager",
            "experiment_runner", "acceptance_judge", "budget_keeper", "reporter"} <= roles
    from adapt_vision.office.layout import load_layout

    assert roles - {None} <= set(load_layout().role_ids())  # hepsi ofiste var
    assert "Aday sınırına" in campaign.stop_reason  # 1 kabul + 3 ret = 4 aday


def test_campaign_pauses_at_minute_55_and_resumes_without_repeating(session_factory, engine):
    campaign_id = _campaign(session_factory, policy="fixed")
    evaluator = ScriptedEvaluator(SCORES)
    pipeline = _pipeline(session_factory, evaluator)
    with engine.begin() as connection:  # oturum 54,5 dakikadır açık: ilk aday bile sığmaz
        connection.execute(text("UPDATE sessions SET started_at = clock_timestamp() - "
                                "interval '54 minutes 30 seconds'"))
    assert pipeline.run(_claim(session_factory)) == "paused"
    with session_scope(session_factory) as session:
        assert session.get(Campaign, campaign_id).status == "paused"
        assert session.scalars(select(CampaignCandidate)).all() == []
        open_session = sessions.open_session(session)
        sessions.close_session(session, open_session.id)
        new = sessions.start_session(session)
        session.get(Campaign, campaign_id).session_id = new.session_id
    calls_before = len(evaluator.calls)
    assert pipeline.run(_claim(session_factory)) == "completed"
    assert evaluator.calls[calls_before:calls_before + 1] != evaluator.calls[:1]  # E0 tekrar yok
    with session_scope(session_factory) as session:
        steps = [r.step_index for r in campaigns_repo.candidates(session, campaign_id)]
    assert steps == list(range(len(steps))) and len(steps) >= 1


def test_campaign_registers_its_condition_as_a_dataset_version(session_factory):
    from adapt_vision.storage.models import DatasetVersion

    for _ in range(2):  # ikinci kampanya aynı sürümü yeniden kullanır
        campaign_id = _campaign(session_factory)
        assert _pipeline(session_factory, ScriptedEvaluator(SCORES)).run(
            _claim(session_factory)) == "completed"
        with session_scope(session_factory) as session:
            sessions.close_session(session, sessions.open_session(session).id)
    with session_scope(session_factory) as session:
        versions = {v.kind: v for v in session.scalars(select(DatasetVersion))}
        assert set(versions) == {"split", "capsule/blur_s1"}
        child = versions["capsule/blur_s1"]
        assert child.parent_id == versions["split"].id
        assert child.params["transform"] == {"kind": "blur", "sigma": 2.0}
        assert session.get(Campaign, campaign_id).status == "completed"


def test_gate_deferred_campaign_is_not_reclaimed_in_the_same_session_and_resumes_in_the_next(
        session_factory, engine):
    campaign_id = _campaign(session_factory)
    with session_scope(session_factory) as session:
        first = sessions.open_session(session).id
    with engine.begin() as connection:  # oturum 54. dakikada: hiçbir aday 55'e sığmaz
        connection.execute(text("UPDATE sessions SET started_at = clock_timestamp() - "
                                "interval '3290 seconds' WHERE id = :i"), {"i": first})
    pipeline = _pipeline(session_factory, ScriptedEvaluator(SCORES))
    assert pipeline.run(_claim(session_factory)) == "paused"
    with session_scope(session_factory) as session:
        again = jobs.claim_next(session, WORKER, 300, (campaigns_repo.CAMPAIGN_JOB,), first)
        assert again is None  # aynı oturumda duraklat-al döngüsü yok
        sessions.close_session(session, first)
        second = sessions.start_session(session).session_id
    with session_scope(session_factory) as session:
        job = jobs.claim_next(session, WORKER, 300, (campaigns_repo.CAMPAIGN_JOB,), second)
    assert job is not None and "deferred_session_id" in job.payload
    assert pipeline.run(job) == "completed"
    with session_scope(session_factory) as session:
        campaign = session.get(Campaign, campaign_id)
        assert campaign.session_id == second
        paused = session.scalars(select(Event).where(Event.event_type == "campaign_paused")).all()
        assert len(paused) == 1


class CostedEvaluator(ScriptedEvaluator):
    """Nominal maliyet de bildiren sahte değerlendirici: özellik yenileyen eylemler pahalı."""

    def nominal_cost(self, config, condition):
        base = CATALOG.baseline
        heavy = any(getattr(config, k) != base[k] for k in ("input_size", "data_transform",
                                                            "bank_augment", "feature_layer"))
        return {"nominal_seconds": 40.0 if heavy else 2.0, "new_passes": 100 if heavy else 0}


def _dbade_pipeline(factory, evaluator, priors_table):
    from dataclasses import replace

    from adapt_vision.experiments.dbade import DbadeParams, Priors
    from adapt_vision.experiments.selector import SelectionContext

    catalog = replace(CATALOG, budget={**CATALOG.budget, "nominal_seconds": 100.0})
    signal = {"brightness_ratio": 1.0, "sharpness_ratio": 0.3}
    return CampaignPipeline(
        factory, catalog, lambda category, seed: evaluator, lambda category, spec, seed: signal,
        WORKER, lambda s: SelectionContext(signal=s, priors=Priors(priors_table, {}),
                                           params=DbadeParams()))


def _flat_priors(**overrides):
    row = {a.action_id: {"mu": 0.0, "sigma": 0.005} for a in CATALOG.actions}
    row.update(overrides)
    return {"hepsi": row}


def test_dbade_campaign_chooses_by_score_and_stores_the_decision_trace(session_factory):
    campaign_id = _campaign(session_factory, policy="dbade")
    priors = _flat_priors(d_resolution_320={"mu": 0.05, "sigma": 0.01},
                          m_bank_10k={"mu": 0.01, "sigma": 0.005})
    pipeline = _dbade_pipeline(session_factory, CostedEvaluator(SCORES), priors)
    assert pipeline.run(_claim(session_factory)) == "completed"
    with session_scope(session_factory) as session:
        rows = session.scalars(select(CampaignCandidate).order_by(
            CampaignCandidate.step_index)).all()
        campaign = session.get(Campaign, campaign_id)
        roles = {e.role_id for e in session.scalars(select(Event))}
        # ucuz model eylemi önce (0,0125/0,07), sonra pahalı ama kazançlı çözünürlük
        assert [r.action_id for r in rows[:2]] == ["m_bank_10k", "d_resolution_320"]
        trace = rows[0].cost["decision"]
        assert trace["selector"] == "dbade" and trace["bucket"] == "bulanık"  # keskinlik 0,3
        assert len(trace["table"]) == len(CATALOG.actions)
        assert sum(r["verdict"] == "seçildi" for r in trace["table"]) == 1
        assert "dbade_decision" in roles
        assert campaign.spent["nominal_seconds"] == sum(
            r.cost.get("nominal_seconds", 0) for r in rows)


def test_dbade_stops_without_spending_the_budget_when_nothing_is_promising(session_factory):
    campaign_id = _campaign(session_factory, policy="dbade")
    pipeline = _dbade_pipeline(session_factory, CostedEvaluator(SCORES), _flat_priors())
    assert pipeline.run(_claim(session_factory)) == "completed"
    with session_scope(session_factory) as session:
        campaign = session.get(Campaign, campaign_id)
        assert session.scalars(select(CampaignCandidate)).all() == []
        assert "Dur" in campaign.stop_reason and campaign.spent["nominal_seconds"] == 0
        assert campaign.spent["final_decision"]["chosen"] is None


def test_candidates_over_the_nominal_budget_are_skipped_for_fixed_policies(session_factory):
    from dataclasses import replace

    campaign_id = _campaign(session_factory, policy="fixed")
    catalog = replace(CATALOG, budget={**CATALOG.budget, "nominal_seconds": 50.0})
    evaluator = CostedEvaluator(SCORES)
    pipeline = CampaignPipeline(session_factory, catalog, lambda c, seed: evaluator,
                                lambda c, s, seed: {"brightness_ratio": 1.0,
                                                    "sharpness_ratio": 0.3}, WORKER)
    assert pipeline.run(_claim(session_factory)) == "completed"
    with session_scope(session_factory) as session:
        rows = session.scalars(select(CampaignCandidate).order_by(
            CampaignCandidate.step_index)).all()
        # bütçe 50: bir pahalı (40) aday sığar; sonraki pahalılar atlanır, ucuzlar denenir.
        # Üç ret üst üste gelince sabır kuralı kampanyayı durdurur.
        assert [r.action_id for r in rows] == ["d_illum_norm", "m_bank_10k", "m_knn_3"]
        assert rows[1].cost["decision"]["table"][0]["verdict"] == "bütçeye sığmıyor"
        assert session.get(Campaign, campaign_id).spent["nominal_seconds"] <= 50.0


def test_dev_confirm_runs_once_after_the_matrix_and_is_refused_a_second_time(session_factory):
    from adapt_vision.experiments.confirm import confirmation_view, run_confirmation

    protocol = {"protocol_id": "p_test", "category": "capsule", "policies": ["rule"],
                "conditions": ["blur_s1"], "seeds": [0]}

    class Confirming(ScriptedEvaluator):
        def evaluate(self, config, condition, partition="dev_search"):
            result = super().evaluate(config, condition)
            bonus = 0.01 if partition == "dev_confirm" else 0.0
            return {**result, "auroc": result["auroc"] + bonus, "auroc_ci95": None, "n": 26,
                    "n_anomalous": 20, "partition": partition}

    evaluator = Confirming(SCORES)
    with session_scope(session_factory) as session:
        with pytest.raises(AppError, match="Matris bitmeden"):
            run_confirmation(session, protocol, CATALOG.baseline, lambda c, s: evaluator)
    campaign_id = _campaign(session_factory)
    with session_scope(session_factory) as session:
        session.get(Campaign, campaign_id).protocol_id = "p_test"
    assert _pipeline(session_factory, evaluator).run(_claim(session_factory)) == "completed"
    with session_scope(session_factory) as session:
        rows = run_confirmation(session, protocol, CATALOG.baseline, lambda c, s: evaluator)
        assert [r.kind for r in rows] == ["baseline", "campaign"]
        view = confirmation_view(session, "p_test")
        assert round(view["campaigns"][campaign_id]["confirm_gain"], 4) == 0.05  # 0,76 − 0,71
    with pytest.raises(AppError, match="zaten kullanıldı"), \
            session_scope(session_factory) as session:
        run_confirmation(session, protocol, CATALOG.baseline, lambda c, s: evaluator)
