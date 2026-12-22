"""PB-48: vaka zincirinin bulanıklık kuralı v2 (ürün başına, kontrasta göre normalize)."""

import pytest
from PIL import Image, ImageEnhance, ImageFilter

from adapt_vision.agents.data_checks import (
    measure_quality,
    normalized_sharpness,
    quality_flags,
    quality_flags_v2,
)
from adapt_vision.config import PROJECT_ROOT

CAPSULE = PROJECT_ROOT / "demo/fixtures/mvtec_ad/capsule/capsule_train_good_053.png"
DARK_TILE = PROJECT_ROOT / "demo/derived/tile_test_crack_010_dark12.png"


def _rgb(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def test_normalized_measure_is_far_less_sensitive_to_brightness_than_absolute():
    rgb = _rgb(CAPSULE)
    dark = ImageEnhance.Brightness(rgb).enhance(0.5)
    bright, dim = measure_quality(rgb), measure_quality(dark)
    absolute_change = bright["laplacian_variance"] / dim["laplacian_variance"]  # ~4 kat
    normalized_change = max(normalized_sharpness(bright), normalized_sharpness(dim)) / min(
        normalized_sharpness(bright), normalized_sharpness(dim))
    assert absolute_change > 2.5          # ölçülen: 2,95 kat
    assert normalized_change < absolute_change / 2  # ölçülen: 1,36 kat
    # Çok koyu görüntüde yuvarlama gürültüsü normalize ölçüyü YÜKSELTİR ("daha keskin"):
    # bu sapma yanlış bulanıklık uyarısı üretmez, tersine ondan uzaklaştırır.
    very_dark = measure_quality(ImageEnhance.Brightness(rgb).enhance(0.12))
    assert normalized_sharpness(very_dark) > normalized_sharpness(bright)


@pytest.mark.skipif(not DARK_TILE.is_file(), reason="demo/derived yerel üretilir (git'te yok)")
def test_dark_but_sharp_image_is_not_called_blurry():
    m = measure_quality(_rgb(DARK_TILE))
    assert "blur_warning" in quality_flags(m)  # v1'in hatası (PB-48)
    flags, blur = quality_flags_v2(m, "tile")
    assert flags == ["underexposed"] and blur["checked"] is True


def test_strong_blur_is_still_flagged_and_clean_image_is_not():
    rgb = _rgb(CAPSULE)
    clean_flags, _ = quality_flags_v2(measure_quality(rgb), "capsule")
    assert clean_flags == []
    blurred = rgb.filter(ImageFilter.GaussianBlur(max(6, rgb.width // 40)))
    flags, blur = quality_flags_v2(measure_quality(blurred), "capsule")
    assert flags[0] == "blur_warning" and blur["normalized_sharpness"] < blur["threshold"]


def test_unreliable_or_unknown_category_is_not_checked_and_says_so():
    m = measure_quality(_rgb(CAPSULE))
    for category in ("grid", "bilinmeyen", None):
        flags, blur = quality_flags_v2(m, category)
        assert "blur_warning" not in flags and blur["checked"] is False
        assert "ayırt edici değil" in blur["reason"]
