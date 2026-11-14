import pytest

pytest.importorskip("anomalib")

from adapt_vision.domain.policy import PolicyRunSpec, QualitySignal  # noqa: E402
from adapt_vision.execution.catalog import catalog_sha256, initial_config  # noqa: E402
from adapt_vision.policies.base import PolicyState  # noqa: E402
from adapt_vision.policies.candidates import neighbors  # noqa: E402
from adapt_vision.policies.fixed import B0_ORDER  # noqa: E402
from adapt_vision.policies.rule import RuleBased, rule_order  # noqa: E402
from tests.fixtures.experiments import CATALOG  # noqa: E402


def sig(status, feats=()):
    return QualitySignal(target="lighting", status=status, drifted_features=feats, n_images=53)


def test_rule_order_maps_signal_to_actions():
    """DEC-004 §4 B6: fotometrik → ışık; keskinlik → çözünürlük/augmentasyon; yoksa → model."""
    assert rule_order(sig("drift", ("brightness_mean",)))[:2] == ("d_illum_gain",
                                                                  "d_illum_flatfield")
    assert rule_order(sig("drift", ("blur_laplacian_var",)))[:2] == ("d_resize_320",
                                                                     "d_aug_photometric")
    both = rule_order(sig("drift", ("blur_laplacian_var", "contrast_std")))
    assert both[:4] == ("d_illum_gain", "d_illum_flatfield", "d_resize_320", "d_aug_photometric")
    for status in ("no_drift", "insufficient_samples", "not_applicable"):
        order = rule_order(sig(status))
        assert order[:3] == ("m_pc_coreset_010", "m_pc_neighbors_3", "m_pc_coreset_005")
        assert sorted(order) == sorted(B0_ORDER)


def test_rule_policy_asks_for_quality_signal_first():
    spec = PolicyRunSpec(policy_id="b6", family="patchcore", category="capsule",
                         target="lighting", seed=0, catalog_sha256=catalog_sha256(CATALOG),
                         budget={"wall_seconds": 7200.0})
    init = initial_config("patchcore")
    s = PolicyState(spec=spec, catalog=CATALOG, initial=init, incumbent_q=0.8,
                    evaluated={init.key(): 0.8})
    s.candidates = neighbors(init, (), CATALOG, s.evaluated)
    p = RuleBased()
    assert p.propose(s).action_ids == ("a_quality_profile",)
    s.quality = sig("drift", ("brightness_mean",))
    assert p.propose(s).action_ids == ("d_illum_gain",)
    assert p.propose(s).action_ids == ("d_illum_flatfield",)
