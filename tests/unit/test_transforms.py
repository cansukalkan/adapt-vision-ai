from datetime import UTC, datetime

import numpy as np
import pytest
from PIL import Image

from adapt_vision.data.transforms import (
    ResizePadSpec,
    apply_resize_pad,
    compute_pad_info,
    lineage,
    map_to_original,
    point_to_original,
    resize_pad,
)
from adapt_vision.domain.data import TransformRun

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def test_pad_info_preserves_aspect_ratio():
    info = compute_pad_info(200, 100, 64)
    assert (info.new_width, info.new_height) == (64, 32)
    assert (info.pad_left, info.pad_top) == (0, 16) and info.scale == pytest.approx(0.32)


def test_mask_roundtrip_keeps_defect_location():
    """needs §7.2: maske nearest-neighbor ile dönüşür; ısı haritası orijinal koordinata döner."""
    mask = np.zeros((100, 200), dtype=np.uint8)
    mask[40:60, 120:160] = 255
    out, info = resize_pad(Image.fromarray(mask, mode="L"), ResizePadSpec(target=128), is_mask=True)
    small = np.asarray(out)
    assert small.shape == (128, 128) and set(np.unique(small).tolist()) <= {0, 255}
    back = map_to_original(small.astype(np.float32), info, nearest=True) > 127
    truth = mask > 127
    iou = (back & truth).sum() / (back | truth).sum()
    assert back.shape == (100, 200) and iou > 0.85


def test_point_mapping_inverts_forward_transform():
    info = compute_pad_info(700, 700, 256)
    x, y = point_to_original(info.pad_left + 128.0, info.pad_top + 64.0, info)
    assert x == pytest.approx(128 / info.scale) and y == pytest.approx(64 / info.scale)


def test_apply_records_lineage(tmp_path):
    src = tmp_path / "a.png"
    Image.fromarray(np.full((10, 20, 3), 7, dtype=np.uint8)).save(src)
    run = apply_resize_pad(src, tmp_path / "out" / "a_r16.png", ResizePadSpec(target=16),
                           parent_asset_id="img_a", output_asset_id="img_a_r16", is_mask=False,
                           now=NOW)
    assert run.parent_asset_ids == ("img_a",) and run.output_asset_ids == ("img_a_r16",)
    assert run.parameters["name"] == "resize_pad_v1" and run.parameters["target"] == 16
    assert len(run.code_hash) == 64
    with Image.open(tmp_path / "out" / "a_r16.png") as img:
        assert img.size == (16, 16)
    second = TransformRun(id="tr_2", parent_asset_ids=("img_a_r16",), parameters={},
                          code_hash="x", output_asset_ids=("img_a_r16_n",), created_at=NOW)
    assert lineage("img_a_r16_n", [run, second]) == ["img_a_r16_n", "img_a_r16", "img_a"]
    loop = TransformRun(id="tr_3", parent_asset_ids=("img_a_r16_n",), parameters={},
                        code_hash="x", output_asset_ids=("img_a",), created_at=NOW)
    with pytest.raises(ValueError, match="döngü"):
        lineage("img_a_r16_n", [run, second, loop])
