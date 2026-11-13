import pytest
from pydantic import ValidationError

from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal, StepRecord, Tolerances

SHA = "a" * 64


def _spec(**kw):
    base = {"policy_id": "b1", "family": "patchcore", "category": "capsule",
            "target": "lighting", "seed": 0, "catalog_sha256": SHA,
            "budget": {"gpu_seconds": 7200.0}}
    return PolicyRunSpec(**{**base, **kw})


def test_spec_defaults_follow_dec003():
    """DEC-003 §2/§5: 8 fit; toleranslar 0,005 / 0,01 / 0,02 / 3."""
    s = _spec()
    assert s.max_fits == 8
    assert s.tolerances == Tolerances(min_gain=0.005, clean_regression=0.01, aupro_drop=0.02,
                                      patience=3)


@pytest.mark.parametrize("budget", [{}, {"gpu_hours": 1.0}, {"gpu_seconds": 0.0},
                                    {"gpu_seconds": -1.0}])
def test_spec_rejects_invalid_budget(budget):
    """needs §11.2: bütçe yalnız bilinen kaynaklarda ve pozitif."""
    with pytest.raises(ValidationError):
        _spec(budget=budget)


def test_spec_rejects_unknown_policy_and_target():
    with pytest.raises(ValidationError):
        _spec(policy_id="b7")
    with pytest.raises(ValidationError):
        _spec(target="noise")


def test_step_record_requires_known_cost_keys_and_an_action():
    ok = {"step": 1, "kind": "fit", "action_ids": ("d_illum_gain",), "config_key": SHA,
          "status": "accepted", "cost": {"gpu_seconds": 10.0}, "rationale": "r",
          "incumbent_q": 0.9, "spent_after": {"gpu_seconds": 10.0}}
    StepRecord(**ok)
    with pytest.raises(ValidationError):
        StepRecord(**{**ok, "cost": {"tokens": 1.0}})
    with pytest.raises(ValidationError):
        StepRecord(**{**ok, "action_ids": ()})


def test_quality_signal_statuses():
    """DEC-004 §1: göreli drift durumları."""
    QualitySignal(target="clean", status="not_applicable", n_images=53)
    with pytest.raises(ValidationError):
        QualitySignal(target="blur", status="maybe", n_images=1)
