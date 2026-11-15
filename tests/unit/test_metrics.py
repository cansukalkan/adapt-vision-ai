"""Metrik testleri: her beklenen değer elle hesaplanmıştır."""

import numpy as np
import pytest

from adapt_vision.evaluation.metrics import image_metrics, pixel_auroc


def test_perfect_ranking_gives_auroc_one():
    # Bütün kusurlu skorlar bütün normal skorlardan büyük.
    result = image_metrics(labels=[0, 0, 1, 1], scores=[0.1, 0.2, 0.8, 0.9])
    assert result["auroc"] == 1.0 and result["auprc"] == 1.0


def test_auroc_counts_pairs_by_hand():
    # Normal: 0.1, 0.4 · kusurlu: 0.35, 0.8 → 4 çiftten 3'ünde kusurlu skor büyük → 0.75
    result = image_metrics(labels=[0, 0, 1, 1], scores=[0.1, 0.4, 0.35, 0.8])
    assert result["auroc"] == pytest.approx(0.75)


def test_ties_count_as_half():
    # Tek çift, eşit skor → 0.5
    assert image_metrics(labels=[0, 1], scores=[0.5, 0.5])["auroc"] == pytest.approx(0.5)


def test_auprc_by_hand():
    # Skor sırası (büyükten): 0.9(+) 0.6(-) 0.4(+) 0.1(-)
    # Ortalama hassasiyet = (1/2)·(1/1) + (1/2)·(2/3) = 0.8333…
    result = image_metrics(labels=[1, 0, 1, 0], scores=[0.9, 0.6, 0.4, 0.1])
    assert result["auprc"] == pytest.approx(5 / 6)


def test_single_class_is_reported_as_undefined_not_a_number():
    result = image_metrics(labels=[0, 0, 0], scores=[0.1, 0.2, 0.3])
    assert result["auroc"] is None and result["auprc"] is None
    assert "tek sınıf" in result["undefined_reason"]


def test_counts_and_prevalence_are_reported():
    result = image_metrics(labels=[0, 0, 0, 1], scores=[0.1, 0.2, 0.3, 0.9])
    assert (result["n"], result["n_anomalous"], result["n_normal"]) == (4, 1, 3)
    assert result["prevalence"] == pytest.approx(0.25)


def test_pixel_auroc_by_hand():
    # 2×2 maske: yalnız sağ alt piksel kusurlu ve en yüksek skor orada → 1.0
    masks = [np.array([[0, 0], [0, 1]])]
    maps = [np.array([[0.1, 0.2], [0.3, 0.9]])]
    assert pixel_auroc(masks, maps)["pixel_auroc"] == 1.0
    # Kusurlu piksel en düşük skoru alırsa → 0.0
    assert pixel_auroc(masks, [np.array([[0.5, 0.6], [0.7, 0.1]])])["pixel_auroc"] == 0.0


def test_pixel_auroc_rejects_mismatched_shapes():
    with pytest.raises(ValueError):
        pixel_auroc([np.zeros((2, 2))], [np.zeros((3, 3))])


def test_bootstrap_interval_contains_the_point_estimate_and_is_deterministic():
    from adapt_vision.evaluation.metrics import bootstrap_auroc_ci

    labels = [0] * 9 + [1] * 45
    rng = np.random.default_rng(0)
    scores = list(rng.normal(0, 1, 9)) + list(rng.normal(1, 1, 45))
    point = image_metrics(labels, scores)["auroc"]
    first = bootstrap_auroc_ci(labels, scores, resamples=500)
    assert first["low"] <= point <= first["high"]
    assert first == bootstrap_auroc_ci(labels, scores, resamples=500)


def test_bootstrap_is_undefined_for_a_single_class():
    from adapt_vision.evaluation.metrics import bootstrap_auroc_ci

    assert bootstrap_auroc_ci([1, 1], [0.1, 0.2])["low"] is None
