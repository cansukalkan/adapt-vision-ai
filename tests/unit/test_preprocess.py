import numpy as np
import pytest

from adapt_vision.data.corruptions import CorruptionKind, apply_corruption, dev_conditions
from adapt_vision.data.preprocess import (
    PreprocessConfig,
    augment_train,
    normalize_illumination,
    preprocess_eval,
    preprocess_train,
)


def _img(seed=0, value=None, shape=(64, 128)):
    if value is not None:
        return np.full((*shape, 3), value, dtype=np.uint8)
    return np.random.default_rng(seed).integers(40, 200, (*shape, 3), dtype=np.uint8)


def _gap(a):
    return abs(a[:, -16:].mean() - a[:, :16].mean())


def test_default_config_is_identity():
    imgs = [_img(0), _img(1)]
    assert np.array_equal(preprocess_eval(imgs[0], PreprocessConfig()), imgs[0])
    out = preprocess_train(imgs, PreprocessConfig(), seed=0)
    assert len(out) == 2 and all(np.array_equal(a, b) for a, b in zip(out, imgs, strict=True))


def test_gain_normalize_targets_mid_luma():
    dark = _img(value=60)
    out = normalize_illumination(dark, "gain_normalize")
    luma = out.astype(float) @ np.array([0.299, 0.587, 0.114])
    assert luma.mean() == pytest.approx(127.5, abs=1.0)


def test_flatfield_removes_lighting_ramp():
    """needs §11.1 D eylemi: önceden izinli ışık normalizasyonu."""
    ramp = next(c for c in dev_conditions()
                if c.kind is CorruptionKind.LIGHTING and c.severity == 2)
    lit = apply_corruption(_img(value=180), ramp)
    assert _gap(normalize_illumination(lit, "flatfield")) < 0.5 * _gap(lit)
    with pytest.raises(ValueError):
        normalize_illumination(lit, "bogus")


@pytest.mark.parametrize("shape", [(64, 128), (257, 190)])
def test_flatfield_background_matches_direct_gaussian(shape):
    """FFT ile hesaplanan arka plan, doğrudan Gaussian filtresiyle aynıdır (yalnız hız farkı)."""
    from scipy import ndimage

    from adapt_vision.data.preprocess import _flatfield_background

    luma = np.random.default_rng(3).uniform(20, 230, shape)
    sigma = max(shape) / 8
    ref = ndimage.gaussian_filter(luma, sigma=sigma, mode="nearest")
    assert np.abs(_flatfield_background(luma, sigma) - ref).max() < 1e-9


def test_augmentation_adds_seeded_train_copies_only():
    imgs = [_img(0), _img(1), _img(2)]
    cfg = PreprocessConfig(augmentation="photometric", augment_copies=2)
    a = augment_train(imgs, cfg, seed=1)
    assert len(a) == 9 and all(np.array_equal(x, y) for x, y in zip(a[:3], imgs, strict=True))
    assert all(np.array_equal(x, y) for x, y in zip(a, augment_train(imgs, cfg, seed=1),
                                                     strict=True))
    assert not np.array_equal(a[3], augment_train(imgs, cfg, seed=2)[3])
    flat = augment_train([_img(value=150)], PreprocessConfig(augmentation="photometric"), seed=0)
    assert 0.79 * 150 <= flat[1].mean() <= 1.21 * 150  # kazanç 0,8–1,2


def test_preprocess_train_normalizes_after_augmentation():
    cfg = PreprocessConfig(illumination="gain_normalize", augmentation="photometric")
    out = preprocess_train([_img(value=60)], cfg, seed=0)
    lumas = [o.astype(float).mean() for o in out]
    assert all(lum == pytest.approx(127.5, abs=1.5) for lum in lumas)
