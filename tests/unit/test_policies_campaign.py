from dataclasses import replace

import pytest

from adapt_vision.experiments.campaign import baseline_state, run_campaign, run_step
from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.experiments.policies import load_catalog, order_actions

CATALOG = load_catalog()


class ScriptedEvaluator:
    """Gerçek model yerine: her (yapılandırma, koşul) için önceden yazılmış AUROC."""

    def __init__(self, scores, wall=10.0):
        self.scores = scores  # {(değişiklik özeti, koşul): auroc}
        self.wall = wall
        self.calls = []

    def evaluate(self, config: ModelConfig, condition: str):
        base = ModelConfig.from_dict(CATALOG.baseline)
        changed = tuple(sorted(k for k, v in config.to_dict().items() if v != getattr(base, k)))
        self.calls.append((changed, condition))
        return {"auroc": self.scores.get((changed, condition), self.scores[((), condition)]),
                "cost": {"wall_seconds": self.wall, "cpu_seconds": self.wall}}


def test_fixed_order_is_the_catalog_order_and_random_is_seeded():
    fixed, _ = order_actions("fixed", CATALOG, seed=0)
    assert fixed == [a.action_id for a in CATALOG.actions]
    first, _ = order_actions("random", CATALOG, seed=0)
    again, _ = order_actions("random", CATALOG, seed=0)
    other, _ = order_actions("random", CATALOG, seed=1)
    assert first == again and first != other and sorted(first) == sorted(fixed)


def test_rule_policy_reacts_to_quality_signals():
    dark, why = order_actions("rule", CATALOG, 0, {"brightness_ratio": 0.4, "sharpness_ratio": 1})
    assert dark[:2] == ["d_illum_norm", "d_bank_brightness_aug"] and "aydınlatma" in why[0]
    blur, _ = order_actions("rule", CATALOG, 0, {"brightness_ratio": 1, "sharpness_ratio": 0.2})
    assert blur[0] == "d_resolution_320"
    normal, _ = order_actions("rule", CATALOG, 0, {"brightness_ratio": 1, "sharpness_ratio": 1})
    assert all(a.startswith("m_") for a in normal[:3])
    with pytest.raises(ValueError):
        order_actions("rule", CATALOG, 0, None)


def test_candidate_is_accepted_only_with_enough_gain_and_no_clean_regression():
    scores = {((), "blur_s1"): 0.70, ((), "clean"): 0.85,
              (("input_size",), "blur_s1"): 0.75, (("input_size",), "clean"): 0.86,
              (("k",), "blur_s1"): 0.702, (("k",), "clean"): 0.85,
              (("max_patches",), "blur_s1"): 0.80, (("max_patches",), "clean"): 0.82}
    evaluator = ScriptedEvaluator(scores)
    state, _ = baseline_state(CATALOG, "blur_s1", evaluator)
    accepted = run_step(state, CATALOG.action("d_resolution_320"), evaluator, CATALOG)
    assert accepted.decision == "accepted" and state.incumbent.input_size == 320
    small = run_step(state, CATALOG.action("m_knn_3"), evaluator, CATALOG)
    assert small.decision == "rejected" and "Kazanım" in small.reason  # incumbent artık 0.75
    regress = run_step(replace(state, incumbent=ModelConfig.from_dict(CATALOG.baseline),
                               incumbent_auroc=0.70, incumbent_clean=0.85, history=[]),
                       CATALOG.action("m_bank_10k"), evaluator, CATALOG)
    assert regress.decision == "rejected" and "Temiz" in regress.reason


def test_campaign_stops_after_three_rejections_and_respects_the_candidate_limit():
    evaluator = ScriptedEvaluator({((), "clean"): 0.85})  # hiçbir aday kazanç getirmiyor
    state, _ = baseline_state(CATALOG, "clean", evaluator)
    order, _ = order_actions("fixed", CATALOG, 0)
    status, reason = run_campaign(order, state, evaluator, CATALOG)
    assert status == "completed" and "Art arda 3" in reason and len(state.history) == 3


def test_budget_shortfall_skips_and_stops():
    evaluator = ScriptedEvaluator({((), "clean"): 0.85}, wall=500.0)
    state, _ = baseline_state(CATALOG, "clean", evaluator)
    order, _ = order_actions("fixed", CATALOG, 0)
    status, reason = run_campaign(order, state, evaluator, CATALOG)
    assert status == "completed" and "Bütçe yetmez" in reason
    assert state.history[-1].decision == "skipped"


def test_session_gate_pauses_the_campaign_without_losing_progress():
    evaluator = ScriptedEvaluator({((), "clean"): 0.85})
    state, _ = baseline_state(CATALOG, "clean", evaluator)
    order, _ = order_actions("fixed", CATALOG, 0)
    allow = iter([True, False])
    status, reason = run_campaign(order, state, evaluator, CATALOG,
                                  gate=lambda est: (next(allow), "test"))
    assert status == "paused" and len(state.history) == 1 and "55" in reason
    status, _ = run_campaign(order, state, evaluator, CATALOG)  # yeni oturumda devam
    assert status == "completed" and state.history[1].action_id == order[1]
