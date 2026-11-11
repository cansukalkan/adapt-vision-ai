import numpy as np
import pytest

from adapt_vision.evaluation.metrics import (
    average_precision,
    confusion_at,
    image_auroc,
    threshold_max_f1,
    threshold_metrics,
)


def test_auroc_hand_computed_examples():
    assert image_auroc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == pytest.approx(0.75)
    assert image_auroc([0, 1], [0.5, 0.5]) == pytest.approx(0.5)  # eşitlik yarım sayılır
    assert image_auroc([1, 1, 0], [0.9, 0.8, 0.1]) == pytest.approx(1.0)
    assert image_auroc([1, 0], [0.1, 0.9]) == pytest.approx(0.0)


def test_auroc_matches_pairwise_definition_on_random_data():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 200)
    s = np.round(rng.normal(size=200) + y, 1)  # yuvarlama: bol eşitlik
    pos, neg = s[y == 1], s[y == 0]
    pairwise = ((pos[:, None] > neg[None, :]) + 0.5 * (pos[:, None] == neg[None, :])).mean()
    assert image_auroc(y, s) == pytest.approx(pairwise)


@pytest.mark.parametrize("labels", [[0, 0, 0], [1, 1]])
def test_auroc_undefined_for_single_class(labels):
    """needs §21: tek sınıfta tanımsız değer açıkça hata verir."""
    with pytest.raises(ValueError, match="tanımsız"):
        image_auroc(labels, [0.1] * len(labels))


def test_threshold_and_confusion():
    y, s = [0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]
    t = threshold_max_f1(y, s)
    assert t == pytest.approx(0.35)
    assert confusion_at(y, s, t) == {"tp": 2, "fp": 1, "tn": 1, "fn": 0}
    with pytest.raises(ValueError):
        image_auroc([0, 2], [0.1, 0.2])
    with pytest.raises(ValueError):
        image_auroc([0, 1], [0.1, float("nan")])


def test_average_precision_matches_hand_computed_and_sklearn():
    """needs §13: AUPRC (adım fonksiyonlu AP)."""
    y = [1, 0, 1, 0, 1]
    s = [0.9, 0.8, 0.7, 0.3, 0.2]
    # sıra: 1 (P=1, R=1/3), 0, 1 (P=2/3, R=2/3), 0, 1 (P=3/5, R=1)
    expected = (1 / 3) * 1 + (1 / 3) * (2 / 3) + (1 / 3) * (3 / 5)
    assert average_precision(y, s) == pytest.approx(expected)
    sk = pytest.importorskip("sklearn.metrics")
    rng = np.random.default_rng(0)
    yy = rng.integers(0, 2, 200)
    ss = rng.random(200).round(2)  # eşit skorlar dahil
    assert average_precision(yy, ss) == pytest.approx(sk.average_precision_score(yy, ss), abs=1e-12)
    with pytest.raises(ValueError):
        average_precision([0, 0], [0.1, 0.2])


def test_threshold_metrics_reports_counts_and_rates():
    """needs §13: eşikli karar metrikleri örnek sayılarıyla."""
    m = threshold_metrics([1, 1, 0, 0], [0.9, 0.2, 0.8, 0.1], threshold=0.5)
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (1, 1, 1, 1)
    assert m["precision"] == 0.5 and m["recall"] == 0.5 and m["f1"] == 0.5 and m["fpr"] == 0.5
    none = threshold_metrics([0, 0], [0.1, 0.2], threshold=0.9)
    assert none["precision"] is None and none["recall"] is None and none["f1"] is None
    assert none["fpr"] == 0.0 and none["threshold"] == 0.9
