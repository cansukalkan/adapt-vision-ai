from adapt_vision.experiments.dbade import (
    DbadeParams,
    Priors,
    bucket_of,
    build_priors,
    choose,
)

PARAMS = DbadeParams()
PRIORS = Priors({
    "hepsi": {"d_big": {"mu": 0.05, "sigma": 0.02}, "m_small": {"mu": 0.01, "sigma": 0.005},
              "d_bad": {"mu": -0.05, "sigma": 0.005}, "m_other": {"mu": 0.01, "sigma": 0.005}},
    "karanlık": {"d_big": {"mu": 0.15, "sigma": 0.02}},
}, {})


def _cand(action_id, family, cost):
    return {"action_id": action_id, "family": family, "nominal_seconds": cost, "label": None}


POOL = [_cand("d_big", "data", 50.0), _cand("m_small", "model", 2.0),
        _cand("d_bad", "data", 30.0), _cand("m_other", "model", 2.0)]


def test_bucket_checks_darkness_before_blur():
    assert bucket_of({"brightness_ratio": 0.4, "sharpness_ratio": 0.3}, PARAMS) == "karanlık"
    assert bucket_of({"brightness_ratio": 1.0, "sharpness_ratio": 0.2}, PARAMS) == "bulanık"
    assert bucket_of({"brightness_ratio": 1.0, "sharpness_ratio": 0.9}, PARAMS) == "normal"
    assert bucket_of(None, PARAMS) == "hepsi"


def test_cheap_candidate_wins_when_gain_per_cost_is_higher():
    decision = choose(POOL, [], PRIORS, PARAMS, "hepsi", 100.0, 0.0)
    assert decision.action_id == "m_small"  # 0,0125/0,07 > 0,06/0,55
    assert [r["verdict"] for r in decision.table][0] == "seçildi"
    assert len(decision.table) == 4 and "skoru daha düşük" in decision.table[1]["verdict"]


def test_without_cost_term_the_largest_expected_gain_wins():
    assert choose(POOL, [], PRIORS, PARAMS, "hepsi", 100.0, 0.0,
                  use_cost=False).action_id == "d_big"


def test_quality_bucket_changes_the_choice():
    decision = choose(POOL, [], PRIORS, PARAMS, "karanlık", 100.0, 0.0)
    assert decision.action_id == "d_big" and decision.bucket == "karanlık"


def test_unaffordable_candidates_are_skipped_and_marked():
    decision = choose(POOL, [], PRIORS, PARAMS, "karanlık", 100.0, 60.0)
    assert decision.action_id == "m_small"
    row = next(r for r in decision.table if r["action_id"] == "d_big")
    assert row["verdict"] == "bütçeye sığmıyor"
    assert choose(POOL, [], PRIORS, PARAMS, "hepsi", 100.0, 99.5).action_id is None


def test_family_residual_updates_remaining_candidates_of_that_family():
    history = [{"action_id": "m_small", "family": "model", "delta": -0.03}]
    remaining = [c for c in POOL if c["action_id"] != "m_small"]
    decision = choose(remaining, history, PRIORS, PARAMS, "hepsi", 100.0, 2.0)
    other = next(r for r in decision.table if r["action_id"] == "m_other")
    assert other["family_shift"] == -0.02 and other["mu"] == -0.01
    assert decision.action_id == "d_big"


def test_stop_is_a_valid_decision_when_nothing_is_promising():
    weak = [_cand("d_bad", "data", 30.0)]
    decision = choose(weak, [], PRIORS, PARAMS, "hepsi", 100.0, 0.0)
    assert decision.action_id is None and "Dur" in decision.reason


def test_priors_are_built_per_bucket_with_a_sigma_floor():
    table = build_priors([
        {"category": "tile", "bucket": "karanlık", "action_id": "a", "delta": 0.10},
        {"category": "zipper", "bucket": "karanlık", "action_id": "a", "delta": 0.20},
        {"category": "tile", "bucket": "normal", "action_id": "a", "delta": 0.0},
    ], sigma_floor=0.005)
    assert table["karanlık"]["a"] == {"mu": 0.15, "sigma": 0.07071, "n": 2}
    assert table["normal"]["a"]["sigma"] == 0.005 and table["hepsi"]["a"]["n"] == 3
