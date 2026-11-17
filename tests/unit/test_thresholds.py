import pytest

from adapt_vision.evaluation.thresholds import (
    bootstrap_balanced_accuracy_ci,
    normal_max_threshold,
    threshold_metrics,
    youden_threshold,
)


def test_confusion_and_rates_are_correct():
    labels = [1, 1, 1, 0, 0]
    scores = [0.9, 0.8, 0.2, 0.7, 0.1]
    m = threshold_metrics(labels, scores, 0.5)
    assert m["confusion"] == {"tp": 2, "fn": 1, "fp": 1, "tn": 1}
    assert m["accuracy"] == pytest.approx(3 / 5)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["specificity"] == pytest.approx(1 / 2)
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert m["balanced_accuracy"] == pytest.approx((2 / 3 + 1 / 2) / 2)
    assert m["always_defect_accuracy"] == pytest.approx(3 / 5)


def test_always_defect_model_has_high_accuracy_but_half_balanced_accuracy():
    labels = [1] * 8 + [0] * 2
    m = threshold_metrics(labels, [1.0] * 10, 0.0)
    assert m["accuracy"] == pytest.approx(0.8)
    assert m["balanced_accuracy"] == pytest.approx(0.5)  # yanıltıcı doğruluğu ayırır


def test_youden_separates_perfectly_and_prefers_smallest_on_ties():
    labels = [0, 0, 1, 1]
    scores = [1.0, 2.0, 5.0, 6.0]
    t = youden_threshold(labels, scores)
    assert 2.0 < t < 5.0
    assert threshold_metrics(labels, scores, t)["balanced_accuracy"] == 1.0
    assert t == pytest.approx(3.5)


def test_youden_requires_two_classes_and_normal_max():
    with pytest.raises(ValueError):
        youden_threshold([1, 1], [0.1, 0.2])
    assert normal_max_threshold([0.3, 0.9, 0.5]) == 0.9


def test_bootstrap_ci_contains_point_estimate():
    labels = [1] * 20 + [0] * 8
    scores = [float(i % 7) for i in range(28)]
    t = 2.5
    point = threshold_metrics(labels, scores, t)["balanced_accuracy"]
    ci = bootstrap_balanced_accuracy_ci(labels, scores, t, resamples=500)
    assert ci["low"] <= point <= ci["high"]
