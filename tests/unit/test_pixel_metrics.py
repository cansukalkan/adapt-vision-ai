import numpy as np
import pytest

from adapt_vision.evaluation.metrics import image_auroc
from adapt_vision.evaluation.pixel import aupro, pixel_auroc, pro_curve, to_eval_resolution


def test_aupro_hand_computed_case():
    """needs §13 / protokol §3: AUPRO, FPR ∈ [0, 0,30], fpr_limit'e normalize."""
    maps = [np.array([[0.9, 0.1, 0.5, 0.0]])]
    masks = [np.array([[1, 1, 0, 0]])]
    # FPR=0'da PRO=0,5; 0,30'a kadar 0,5 sabit → normalize alan 0,5
    assert aupro(maps, masks) == pytest.approx(0.5)


def test_aupro_extremes():
    mask = np.zeros((8, 8), dtype=np.uint8)
    mask[2:5, 2:5] = 1
    assert aupro([mask.astype(float)], [mask]) == pytest.approx(1.0)
    assert aupro([1.0 - mask], [mask]) == pytest.approx(0.0)


def test_pro_averages_over_regions_with_eight_connectivity():
    """Bölge başına ortalama (piksel recall değil); çapraz komşular aynı bölgedir."""
    mask = np.zeros((3, 4), dtype=np.uint8)
    mask[0, 0] = mask[1, 1] = 1  # 8-komşulukla tek bölge
    mask[0, 3] = 1               # ayrı bölge
    amap = np.zeros((3, 4))
    amap[0, 0] = 1.0
    fpr, pro = pro_curve([amap], [mask], np.array([1.0]))
    assert fpr.tolist() == [0.0] and pro.tolist() == pytest.approx([0.25])  # (1/2 + 0) / 2


def test_pixel_auroc_equals_flattened_auroc():
    rng = np.random.default_rng(0)
    maps = [rng.random((6, 5)), rng.random((4, 4))]
    masks = [rng.random((6, 5)) > 0.7, rng.random((4, 4)) > 0.7]
    flat_s = np.concatenate([m.ravel() for m in maps])
    flat_y = np.concatenate([k.ravel() for k in masks]).astype(int)
    assert pixel_auroc(maps, masks) == pytest.approx(image_auroc(flat_y, flat_s))


def test_eval_resolution_keeps_aspect_and_binary_masks():
    mask = np.zeros((1000, 500), dtype=np.float32)
    mask[100:300, 50:150] = 1.0
    small = to_eval_resolution(mask, nearest=True)
    assert small.shape == (256, 128) and set(np.unique(small).tolist()) <= {0.0, 1.0}
    rnd = np.random.default_rng(0).random((64, 64))
    assert to_eval_resolution(rnd, nearest=False).shape == (256, 256)


def test_pixel_metrics_validate_inputs():
    with pytest.raises(ValueError):
        aupro([np.zeros((2, 2))], [np.zeros((2, 3))])
    with pytest.raises(ValueError):
        aupro([np.zeros((2, 2))], [np.zeros((2, 2))])  # kusur bölgesi yok
    with pytest.raises(ValueError):
        aupro([np.zeros((2, 2))], [np.ones((2, 2))], fpr_limit=0.0)
    with pytest.raises(ValueError):
        pixel_auroc([], [])
    with pytest.raises(ValueError):
        pixel_auroc([np.full((2, 2), np.nan)], [np.eye(2)])
