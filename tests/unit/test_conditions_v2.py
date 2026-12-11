"""conditions-v2 (DEC-015): gürültü, JPEG, kontrast deterministik; v1 türleri değişmedi."""

import numpy as np
from PIL import Image

from adapt_vision.experiments.conditions import apply_condition


def _img(seed=0):
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(40, 216, (64, 64, 3), dtype=np.uint8), "RGB")


def test_noise_is_deterministic_per_image_and_seed():
    image = _img()
    spec = {"kind": "noise", "sigma": 16}
    a, b = np.asarray(apply_condition(image, spec)), np.asarray(apply_condition(image, spec))
    assert np.array_equal(a, b)
    other = np.asarray(apply_condition(image, {**spec, "seed": 3}))
    assert not np.array_equal(a, other)  # farklı seed → farklı gürültü
    diff = a.astype(float) - np.asarray(image, dtype=float)
    assert 12 < diff.std() < 20  # σ ≈ 16


def test_severity_increases_degradation():
    image = _img()
    base = np.asarray(image, dtype=float)

    def err(spec):
        return np.abs(np.asarray(apply_condition(image, spec), dtype=float) - base).mean()

    assert err({"kind": "jpeg", "quality": 40}) < err({"kind": "jpeg", "quality": 10})
    assert err({"kind": "contrast", "factor": 0.6}) < err({"kind": "contrast", "factor": 0.25})
    assert err({"kind": "noise", "sigma": 8}) < err({"kind": "noise", "sigma": 32})


def test_v1_conditions_unchanged():
    image = _img()
    blur = apply_condition(image, {"kind": "blur", "sigma": 2.0})
    from PIL import ImageFilter
    assert np.array_equal(np.asarray(blur), np.asarray(image.filter(ImageFilter.GaussianBlur(2.0))))
