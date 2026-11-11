import numpy as np
import pytest

from adapt_vision.evaluation.bootstrap import group_bootstrap, macro_group_bootstrap
from adapt_vision.evaluation.metrics import image_auroc


def _data(seed: int = 0, n: int = 40):
    rng = np.random.default_rng(seed)
    y = np.r_[np.ones(n // 2), np.zeros(n // 2)].astype(int)
    s = y * 0.8 + rng.normal(0, 0.5, n)
    return y, s, [f"g{seed}_{i}" for i in range(n)]


def test_bootstrap_is_deterministic_and_brackets_estimate():
    y, s, g = _data()
    a = group_bootstrap(y, s, g, image_auroc, n_resamples=300, seed=1)
    b = group_bootstrap(y, s, g, image_auroc, n_resamples=300, seed=1)
    assert a == b
    assert a.low <= a.estimate <= a.high and a.estimate == image_auroc(y, s)
    assert a.n_groups == 40 and a.n_skipped == 0 and a.as_dict()["method"] == "group_bootstrap_v1"


def test_perfect_separation_gives_degenerate_interval():
    y = [1, 1, 1, 0, 0, 0]
    s = [0.9, 0.8, 0.7, 0.3, 0.2, 0.1]
    ci = group_bootstrap(y, s, list("abcdef"), image_auroc, n_resamples=200, seed=0)
    assert (ci.low, ci.estimate, ci.high) == (1.0, 1.0, 1.0)


def test_groups_not_images_are_resampled():
    """needs §13: kareler değil gruplar yeniden örneklenir (DEC-002 tekrar grupları)."""
    y = [1, 1, 1, 0, 0, 0]
    s = [0.9, 0.8, 0.7, 0.3, 0.2, 0.1]
    groups = ["pos", "pos", "pos", "neg", "neg", "neg"]
    ci = group_bootstrap(y, s, groups, image_auroc, n_resamples=1000, seed=0)
    # iki grup: yeniden örneklemlerin ~yarısı aynı grubu iki kez seçer → tek sınıf → atlanır
    assert ci.n_groups == 2 and 350 < ci.n_skipped < 650


def test_macro_bootstrap_averages_categories():
    y1, s1, g1 = _data(0)
    y2, s2, g2 = _data(1)
    ci = macro_group_bootstrap([(y1, s1, g1), (y2, s2, g2)], image_auroc, n_resamples=200,
                               seed=0)
    assert ci.estimate == pytest.approx((image_auroc(y1, s1) + image_auroc(y2, s2)) / 2)
    assert ci.n_groups == 80 and ci.low <= ci.estimate <= ci.high


def test_bootstrap_validates_inputs_and_reports_all_skipped():
    with pytest.raises(ValueError):
        group_bootstrap([1, 0], [0.1, 0.2], ["a"], image_auroc)
    with pytest.raises(ValueError):
        group_bootstrap([1, 0], [0.1, 0.2], ["a", "b"], image_auroc, confidence=1.0)
    with pytest.raises(ValueError):
        group_bootstrap([1, 0], [0.1, 0.2], ["a", "b"], image_auroc, n_resamples=0)
    with pytest.raises(ValueError):
        macro_group_bootstrap([], image_auroc)
    outcomes = set()
    for seed in range(20):
        try:
            group_bootstrap([1, 0], [0.9, 0.1], ["pos", "neg"], image_auroc, n_resamples=1,
                            seed=seed)
            outcomes.add("ok")
        except ValueError as exc:
            assert "tek sınıflı" in str(exc)
            outcomes.add("raised")
    assert outcomes == {"ok", "raised"}
