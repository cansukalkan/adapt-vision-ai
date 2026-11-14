import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.enums import ActionFamily  # noqa: E402
from adapt_vision.domain.policy import QualitySignal  # noqa: E402
from adapt_vision.policies.agentic import Advice, AdvisedPolicy  # noqa: E402
from adapt_vision.policies.dbade import (  # noqa: E402
    Dbade,
    DbadeParams,
    Estimator,
    cost_fraction,
    score,
)
from adapt_vision.policies.registry import load_dbade_params  # noqa: E402
from adapt_vision.policies.runner import run_policy  # noqa: E402
from tests.fixtures.experiments import CATALOG, ROOT  # noqa: E402
from tests.unit.test_runner import FakeEvaluator, ids_key, spec  # noqa: E402

D, M = ActionFamily.DATA, ActionFamily.MODEL
PARAMS = load_dbade_params(ROOT / "configs" / "policies" / "dbade_v2.json")


def signal():
    return QualitySignal(target="lighting", status="drift", drifted_features=("brightness_mean",),
                         n_images=53)


class FakeAdvisor:
    """Incumbent'a göre plan döndürür; çağrıları ve iletilen bütçe defterini kaydeder."""

    def __init__(self, plans, default=()):
        self.plans, self.default, self.requests = plans, default, []

    def __call__(self, request):
        self.requests.append(request)
        plan = self.plans.get(request.incumbent_ids, self.default)
        return Advice(tuple(plan), "planned" if plan else "no_action",
                      f"case_{len(self.requests)}")


def run(policy, ev, tmp_path, **kw):
    return run_policy(spec(policy.id, **kw), policy, catalog=CATALOG, evaluate=ev,
                      out_dir=tmp_path, analyze=signal)


def test_frozen_params_come_from_pilot():
    """needs §11.3: öncüller ortak pilottan türetilir; betik dosyayla birebir aynı çıktıyı verir."""
    import subprocess
    import sys
    assert PARAMS.beta == 1.0 and PARAMS.epsilon == 0.05 and PARAMS.explore == (D, M)
    assert PARAMS.priors[D].n == 4 and PARAMS.priors[M].n == 3
    assert PARAMS.priors[D].sigma > 0 and PARAMS.priors[M].sigma > 0
    check = subprocess.run([sys.executable, str(ROOT / "scripts" / "derive_dbade_priors.py"),
                            "--check"])
    assert check.returncode == 0


def test_cost_fraction_and_estimator():
    budget = {"wall_seconds": 7200.0}
    cheap = cost_fraction(("m_pc_neighbors_3",), CATALOG, budget, 0.05)
    dear = cost_fraction(("m_pc_coreset_010",), CATALOG, budget, 0.05)
    assert 0 < cheap < dear < 1
    assert cost_fraction(("d_illum_gain", "m_pc_neighbors_3"), CATALOG, budget, 0.05) == \
        pytest.approx(cost_fraction(("d_illum_gain",), CATALOG, budget, 0.05) + cheap)
    est = Estimator(PARAMS)
    mu0, s0 = est.estimate(D)
    assert mu0 == pytest.approx(PARAMS.priors[D].mu)
    est.add(D, -0.05)
    assert est.estimate(D)[0] < mu0  # kötü gözlem ortalamayı düşürür
    confirm = Estimator(PARAMS)
    confirm.add(D, PARAMS.priors[D].mu)
    assert confirm.estimate(D)[1] < s0  # öncülü doğrulayan gözlem belirsizliği daraltır


def test_negative_benefit_is_penalised_by_cost():
    """DEC-005 §2: olumlu payda ucuz aday, olumsuz payda da ucuz aday tercih edilir."""
    assert score(0.02, 0.01, 0.05) > score(0.02, 0.20, 0.05)
    assert score(-0.02, 0.01, 0.05) > score(-0.02, 0.20, 0.05)


def test_b4_follows_plan_and_reconsults_on_new_incumbent(tmp_path):
    """DEC-005: önce kalite analizi; plan sırası; kabulden sonra yeni incumbent için yeniden
    danışılır; plan tükenince politika durur. Bütçe defteri danışmana iletilir."""
    ev = FakeEvaluator({ids_key("d_illum_gain"): (0.97, 0.85, 0.89)})
    adv = FakeAdvisor({(): ("d_illum_gain", "d_resize_320"),
                       ("d_illum_gain",): ("m_pc_coreset_005",)})
    res = run(AdvisedPolicy("b4", adv), ev, tmp_path)
    assert [s.kind for s in res.steps] == ["analysis", "fit", "fit"]
    assert [s.action_ids for s in res.steps[1:]] == [("d_illum_gain",),
                                                     ("d_illum_gain", "m_pc_coreset_005")]
    assert res.stop_reason == "policy_stop" and res.incumbent_action_ids == ("d_illum_gain",)
    assert [r.incumbent_ids for r in adv.requests] == [(), ("d_illum_gain",)]
    assert all(r.ledger is not None for r in adv.requests)
    assert adv.requests[0].config_key == ids_key()


def test_plan_outside_candidates_is_never_executed(tmp_path):
    """needs §10: plan dışı veya o an uygulanamaz eylem yürütülmez; aday yoksa durulur."""
    ev = FakeEvaluator()
    adv = FakeAdvisor({(): ("stop", "a_error_subgroups")})
    res = run(AdvisedPolicy("b3", adv), ev, tmp_path)
    assert res.n_fits == 0 and res.stop_reason == "policy_stop"
    assert ev.runs == [ids_key()]  # yalnız E0


def test_dbade_explores_one_data_and_one_model_then_scores(tmp_path):
    """needs §11.3: keşif kotası bir D ve bir M; sonra skor; iyimser kazanım < min_gain → dur."""
    ev = FakeEvaluator()  # hiçbir eylem kazanım getirmez
    plan = ("m_pc_coreset_005", "d_illum_flatfield", "d_illum_gain", "m_pc_neighbors_3")
    policy = Dbade(FakeAdvisor({(): plan}), PARAMS)
    res = run(policy, ev, tmp_path)
    fits = [s for s in res.steps if s.kind == "fit"]
    families = [CATALOG.get(s.action_ids[0]).family for s in fits]
    assert families[:2] == [D, M]
    assert fits[0].action_ids == ("d_illum_gain",)  # D içinde en yüksek skor: ucuz ışık eylemi
    assert "keşif kotası" in fits[0].rationale and "keşif kotası" in fits[1].rationale
    assert res.stop_reason in ("policy_stop", "patience")
    assert fits[1].action_ids == ("m_pc_neighbors_3",)  # olumlu payda ucuz M adayı
    assert policy.estimator.gains[D][0] == pytest.approx(0.0)


def test_dbade_stops_when_expected_benefit_is_too_small(tmp_path):
    pessimistic = DbadeParams.model_validate({**PARAMS.model_dump(), "explore": (), "priors": {
        "D": {"mu": -0.05, "sigma": 0.01, "n": 4}, "M": {"mu": -0.05, "sigma": 0.01, "n": 3}}})
    res = run(Dbade(FakeAdvisor({(): ("d_illum_gain",)}), pessimistic), FakeEvaluator(), tmp_path)
    assert res.n_fits == 0 and res.stop_reason == "policy_stop"
    assert [s.kind for s in res.steps] == ["analysis"]


def test_dbade_records_failed_fit_as_pessimistic_gain(tmp_path):
    ev = FakeEvaluator(fail=[ids_key("d_illum_gain")])
    policy = Dbade(FakeAdvisor({(): ("d_illum_gain",)}), PARAMS)
    run(policy, ev, tmp_path)
    prior = PARAMS.priors[D]
    assert policy.estimator.gains[D] == [pytest.approx(prior.mu - prior.sigma)]
