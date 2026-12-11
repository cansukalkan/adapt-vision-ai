"""Ön işleme hattı (Öncelik 3): varsayılan, etkin v3 ön işlemesini bit bit üretmeli; adımlar
yapılandırmadan aç / kapa olmalı; artırma yönü önemli ürünlere uygulanmamalı."""

import numpy as np
import pytest
from PIL import Image

from adapt_vision.vision.preprocessing import (
    AUGMENTATIONS,
    PreprocessConfig,
    augmentation_policy,
    load_config,
    resized_rgb,
    to_array,
)


def _image(mode="RGB", size=(300, 300), seed=0):
    rng = np.random.default_rng(seed)
    if mode == "L":
        return Image.fromarray(rng.integers(0, 256, size, dtype=np.uint8), "L")
    return Image.fromarray(rng.integers(0, 256, (*size, 3), dtype=np.uint8), "RGB")


def _old_v3_pipeline(image, size):
    """Ön işleme modülünden ÖNCEKİ PatchCoreEncoder.extract kodunun birebir kopyası."""
    torch = pytest.importorskip("torch")
    from torchvision.models import Wide_ResNet50_2_Weights

    t = Wide_ResNet50_2_Weights.IMAGENET1K_V1.transforms()
    mean = torch.tensor(t.mean).view(1, 3, 1, 1)
    std = torch.tensor(t.std).view(1, 3, 1, 1)
    rgb = image.convert("RGB").resize((size, size), Image.BILINEAR)
    x = torch.from_numpy(np.asarray(rgb, dtype=np.float32) / 255.0).permute(2, 0, 1)[None]
    return ((x - mean) / std)[0].numpy()


@pytest.mark.parametrize("mode", ["RGB", "L"])
def test_default_is_bit_identical_to_the_active_v3_preprocessing(mode):
    image = _image(mode)
    new = to_array(image, PreprocessConfig(input_size=256))
    old = _old_v3_pipeline(image, 256)
    assert new.dtype == np.float32 and new.shape == (3, 256, 256)
    assert np.array_equal(new, old)  # bit bit aynı: önbellekteki bankalar geçerli kalır


def test_config_file_defaults_match_the_active_model():
    config = load_config("patchcore_v3")
    assert config == PreprocessConfig(input_size=256)
    assert config.suffix() == ""  # model sürüm adı değişmez
    assert load_config("patchcore_v3", input_size=448).input_size == 448


def test_steps_can_be_switched_on_and_off():
    wide = _image(size=(200, 400))  # 400 geniş × 200 yüksek
    padded = resized_rgb(wide, PreprocessConfig(input_size=64, pad_to_square=True))
    arr = np.asarray(padded)
    assert arr.shape == (64, 64, 3) and arr[0].max() == 0 and arr[-1].max() == 0  # siyah kenar
    cropped = PreprocessConfig(input_size=64, center_crop=0.5)
    assert resized_rgb(_image(), cropped).size == (64, 64)
    raw = to_array(_image(), PreprocessConfig(input_size=32, normalize=False))
    assert 0.0 <= raw.min() and raw.max() <= 1.0
    assert PreprocessConfig(input_size=32, normalize=False).suffix() == "-nonorm"
    assert PreprocessConfig(input_size=32, pad_to_square=True, center_crop=0.875).suffix() == \
        "-pad-crop0.875"


def test_augmentation_policy_skips_orientation_sensitive_products():
    policy = augmentation_policy()
    for category in ("screw", "transistor", "metal_nut", "cable", "capsule", "pill",
                     "toothbrush", "zipper"):
        assert category not in policy
    assert {"carpet", "leather", "tile", "grid", "wood", "bottle", "hazelnut"} == set(policy)
    assert "rot90" not in policy["wood"] and "rot90" not in policy["grid"]  # yönlü desen
    assert not {"hflip", "vflip"} & set(policy["hazelnut"])  # ayna görüntüsü yok


def test_augmentations_are_exact_pixel_permutations():
    image = _image(size=(8, 8))
    for name, fn in AUGMENTATIONS.items():
        out = np.asarray(fn(image))
        assert out.shape == (8, 8, 3), name
        assert sorted(out.ravel()) == sorted(np.asarray(image).ravel()), name


def test_unknown_augmentation_is_refused(tmp_path):
    bad = tmp_path / "aug.json"
    bad.write_text('{"categories": {"carpet": {"transforms": ["shear"]}}}', encoding="utf-8")
    with pytest.raises(ValueError, match="Bilinmeyen"):
        augmentation_policy(bad)
