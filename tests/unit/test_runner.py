import json

import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.enums import ActionFamily  # noqa: E402
from adapt_vision.domain.errors import ArtifactMismatch  # noqa: E402
from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal  # noqa: E402
from adapt_vision.domain.resources import ResourceUsage  # noqa: E402
from adapt_vision.execution.catalog import (  # noqa: E402
    build_catalog_v1,
    catalog_sha256,
    initial_config,
)
from adapt_vision.execution.evaluator import Evaluation  # noqa: E402
from adapt_vision.policies.candidates import compose  # noqa: E402
from adapt_vision.policies.fixed import B0_ORDER, FixedOrder, NoAdaptation  # noqa: E402
from adapt_vision.policies.random_search import RandomSearch  # noqa: E402
from adapt_vision.policies.rule import RuleBased  # noqa: E402
from adapt_vision.policies.runner import run_policy  # noqa: E402
from adapt_vision.policies.tpe import TpeSearch  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402

PC = initial_config("patchcore")
BASE = (0.97, 0.80, 0.89)  # temiz AUROC, Q(lighting), AUPRO


def ids_key(*ids):
    return compose(PC, ids, CATALOG).key()


class FakeEvaluator:
    """Yapılandırmaya göre sentetik metrik üretir; gerçek koşuları sayar, önbelleği taklit eder."""

    def __init__(self, table=None, *, q_fn=None, cost=100.0, fail=()):
        self.table, self.q_fn, self.cost = table or {}, q_fn, cost
        self.fail = set(fail)
        self.runs, self.cache = [], {}

    def __call__(self, config, *, timeout=None):
        key = config.key()
        if key in self.cache:
            return Evaluation(self.cache[key], cache_hit=True)
        self.runs.append(key)
        clean, q, aupro = self.table.get(key, BASE)
        if self.q_fn is not None and key != PC.key():
            q = self.q_fn(len(self.runs))
        status = "failed" if key in self.fail else "ok"
        metrics = {"status": status, "config_key": key, "results": {
            "clean": {"image_auroc": clean, "aupro": aupro},
            "lighting_s1": {"image_auroc": q}, "lighting_s2": {"image_auroc": q}},
            "resources": ResourceUsage(device="cuda", gpu_seconds=self.cost,
                                       wall_seconds=self.cost).model_dump(mode="json")}
        self.cache[key] = metrics
        return Evaluation(metrics, cache_hit=False)


def spec(policy_id, **kw):
    base = {"policy_id": policy_id, "family": "patchcore", "category": "capsule",
            "target": "lighting", "seed": 0, "catalog_sha256": catalog_sha256(CATALOG),
            "budget": {"gpu_seconds": 7200.0}}
    return PolicyRunSpec(**{**base, **kw})


def test_b0_accepts_gain_and_stops_on_patience(tmp_path):
    """needs §11.4 / DEC-004 §3: kabul kapısı, 3 ardışık kazanımsız deneyde durma; E0 ücretsiz."""
    ev = FakeEvaluator({ids_key("d_illum_gain"): (0.97, 0.85, 0.89)})
    res = run_policy(spec("b0"), FixedOrder("b0", B0_ORDER), catalog=CATALOG, evaluate=ev,
                     out_dir=tmp_path)
    assert [s.status for s in res.steps] == ["accepted", "rejected", "rejected", "rejected"]
    assert res.stop_reason == "patience" and res.n_fits == 4
    assert res.incumbent_action_ids == ("d_illum_gain",) and res.incumbent_q == pytest.approx(0.85)
    assert res.spent["gpu_seconds"] == 400.0 and res.initial_q == pytest.approx(0.80)
    trace = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(trace) == 5  # 4 adım + bitiş
    assert json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))["n_fits"] == 4


def test_budget_filters_candidates_and_exhausts(tmp_path):
    """DEC-004 §3: rezerve edilemeyen aday seçilemez; aday kalmazsa budget_exhausted."""
    ev = FakeEvaluator()
    res = run_policy(spec("b0", budget={"gpu_seconds": 120.0}), FixedOrder("b0", B0_ORDER),
                     catalog=CATALOG, evaluate=ev, out_dir=tmp_path)
    assert [s.action_ids for s in res.steps] == [("m_pc_coreset_001",)]  # tek uygun (115 s)
    assert res.stop_reason == "budget_exhausted" and res.n_fits == 1


def test_max_fits_and_failed_runs_are_charged(tmp_path):
    """needs §11.4: başarısız işler maliyete dahil; patience sayacını etkilemez."""
    ev = FakeEvaluator(q_fn=lambda n: 0.80 + 0.01 * n, fail={ids_key("d_illum_gain")})
    res = run_policy(spec("b0", max_fits=3), FixedOrder("b0", B0_ORDER), catalog=CATALOG,
                     evaluate=ev, out_dir=tmp_path)
    assert [s.status for s in res.steps] == ["failed", "accepted", "accepted"]
    assert res.stop_reason == "max_fits" and res.spent["gpu_seconds"] == 300.0


def test_e0_spends_nothing_and_keeps_initial(tmp_path):
    res = run_policy(spec("e0"), NoAdaptation(), catalog=CATALOG, evaluate=FakeEvaluator(),
                     out_dir=tmp_path)
    assert res.stop_reason == "policy_stop" and res.n_fits == 0 and res.steps == ()
    assert res.incumbent_config_key == PC.key() and res.spent["gpu_seconds"] == 0.0


def test_b6_analysis_step_is_charged_but_not_a_fit(tmp_path):
    """needs §11.1 A eylemi: bütçeye dahil, fit sayılmaz."""
    signal = QualitySignal(target="lighting", status="drift",
                           drifted_features=("brightness_mean",), n_images=53)
    res = run_policy(spec("b6", max_fits=1), RuleBased(), catalog=CATALOG,
                     evaluate=FakeEvaluator(), out_dir=tmp_path, analyze=lambda: signal)
    assert [s.kind for s in res.steps] == ["analysis", "fit"]
    assert res.steps[0].status == "analysis" and res.steps[1].action_ids == ("d_illum_gain",)
    assert res.n_fits == 1


def test_replay_reuses_cache_and_reproduces_decisions(tmp_path):
    """DEC-004 §3: kopmada yeniden oynatma; deney yeniden koşmaz, kararlar aynı."""
    ev = FakeEvaluator(q_fn=lambda n: 0.80 + 0.003 * n)
    families = (ActionFamily.DATA, ActionFamily.MODEL)
    first = run_policy(spec("b2"), TpeSearch("b2", families), catalog=CATALOG, evaluate=ev,
                       out_dir=tmp_path)
    n_runs = len(ev.runs)
    again = run_policy(spec("b2"), TpeSearch("b2", families), catalog=CATALOG, evaluate=ev,
                       out_dir=tmp_path)
    assert len(ev.runs) == n_runs
    assert [s.action_ids for s in again.steps] == [s.action_ids for s in first.steps]
    assert all(s.cache_hit for s in again.steps) and again.spent == first.spent
    trace = (tmp_path / "trace.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(trace) == len(again.steps) + 1  # iz yeniden yazılır, eklenmez


def test_guards_against_wrong_catalog_and_policy(tmp_path):
    with pytest.raises(ArtifactMismatch):
        run_policy(spec("b1"), RandomSearch(), catalog=build_catalog_v1(),
                   evaluate=FakeEvaluator(), out_dir=tmp_path)
    with pytest.raises(ValueError):
        run_policy(spec("b0"), RandomSearch(), catalog=CATALOG, evaluate=FakeEvaluator(),
                   out_dir=tmp_path)
