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


# ---- Genişletilmiş metrikler (Öncelik 1) ----------------------------------------------------
from adapt_vision.evaluation.metrics import aupro, f1_max, pixel_metrics, threshold_metrics  # noqa: E402


def test_threshold_metrics_confusion_by_hand():
    # skorlar ≥ 0,5 kusurlu: TP=2 (0,9 0,6), FN=1 (0,4), FP=1 (0,7), TN=2 (0,1 0,2)
    m = threshold_metrics([1, 1, 1, 0, 0, 0], [0.9, 0.6, 0.4, 0.7, 0.1, 0.2], 0.5)
    assert m["confusion"] == {"tp": 2, "fp": 1, "tn": 2, "fn": 1}
    assert m["precision"] == 2 / 3 and m["recall"] == 2 / 3 and m["specificity"] == 2 / 3
    assert abs(m["f1"] - 2 / 3) < 1e-12 and m["accuracy"] == 4 / 6


def test_threshold_metrics_undefined_ratios_are_none_not_zero():
    m = threshold_metrics([0, 0], [0.1, 0.2], 0.5)  # hiç pozitif yok, hiç tahmin yok
    assert m["precision"] is None and m["recall"] is None and m["f1"] is None
    assert m["specificity"] == 1.0


def test_f1_max_finds_the_best_threshold():
    r = f1_max([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8])
    # eşik 0,35: TP 2, FP 1 → F1 = 0,8 (en iyisi)
    assert abs(r["f1_max"] - 0.8) < 1e-9 and r["threshold"] == 0.35
    assert f1_max([1, 1], [0.2, 0.3])["f1_max"] is None


def _square_mask():
    mask = np.zeros((32, 32), dtype=np.uint8)
    mask[8:16, 8:16] = 1
    return mask


def test_aupro_is_one_for_a_perfect_map_and_zero_for_an_inverted_one():
    mask = _square_mask()
    rng = np.random.default_rng(0)
    perfect = mask * 10.0 + rng.random(mask.shape) * 0.01
    inverted = (1 - mask) * 10.0 + rng.random(mask.shape) * 0.01
    assert aupro([mask], [perfect]) > 0.99
    assert aupro([mask], [inverted]) < 0.01


def test_aupro_weights_regions_equally():
    # iki bölge: büyük olan bulunur, küçük olan hiç bulunmaz → PRO ≈ 0,5 (piksel oranı değil)
    mask = np.zeros((64, 64), dtype=np.uint8)
    mask[0:30, 0:30] = 1           # büyük bölge
    mask[50:52, 50:52] = 1         # küçük bölge
    heat = np.zeros((64, 64))
    heat += np.random.default_rng(1).random(heat.shape) * 0.01
    heat[0:30, 0:30] = 5.0
    heat[50:52, 50:52] = -1.0      # bütün normal piksellerin altında: hiçbir eşikte bulunmaz
    assert 0.45 < aupro([mask], [heat]) < 0.55


def test_pixel_metrics_reports_all_columns():
    mask = _square_mask()
    heat = mask * 3.0 + np.random.default_rng(2).random(mask.shape)
    r = pixel_metrics([mask], [heat])
    for key in ("pixel_auroc", "pixel_ap", "pixel_f1_max", "aupro_0_3"):
        assert 0.0 <= r[key] <= 1.0
    empty = pixel_metrics([np.zeros((4, 4))], [np.zeros((4, 4))])
    assert empty["pixel_auroc"] is None and empty["aupro_0_3"] is None
