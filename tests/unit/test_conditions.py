import numpy as np
from PIL import Image

from adapt_vision.experiments.conditions import apply_condition, brightness_variants, illum_norm


def _image(seed=0):
    rng = np.random.default_rng(seed)
    return Image.fromarray(rng.integers(60, 200, size=(64, 64, 3), dtype=np.uint8))


def _mean(image):
    return float(np.asarray(image, dtype=np.float32).mean())


def test_conditions_are_deterministic_and_change_the_image_as_described():
    image = _image()
    spec = {"kind": "illumination", "brightness": 0.55, "gamma": 1.4}
    dark_a, dark_b = apply_condition(image, spec), apply_condition(image, spec)
    assert np.array_equal(np.asarray(dark_a), np.asarray(dark_b))
    assert _mean(dark_a) < 0.55 * _mean(image)
    blurred = apply_condition(image, {"kind": "blur", "sigma": 2.0})
    assert np.asarray(blurred, dtype=np.float32).std() < np.asarray(image, dtype=np.float32).std()
    assert np.array_equal(np.asarray(apply_condition(image, None)), np.asarray(image))


def test_illumination_normalization_brings_a_darkened_image_back_closer():
    image = _image()
    dark = apply_condition(image, {"kind": "illumination", "brightness": 0.55, "gamma": 1.4})
    restored = illum_norm(dark)
    assert abs(_mean(restored) - _mean(illum_norm(image))) < abs(_mean(dark) - _mean(image))


def test_brightness_variants_are_two_labelled_copies():
    variants = brightness_variants(_image())
    assert [tag for tag, _ in variants] == ["b070", "b130"]
    assert _mean(variants[0][1]) < _mean(variants[1][1])
