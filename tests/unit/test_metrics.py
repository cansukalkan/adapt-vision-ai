import numpy as np
import pytest

from adapt_vision.evaluation.metrics import confusion_at, image_auroc, threshold_max_f1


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
