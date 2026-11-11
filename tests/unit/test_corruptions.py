from datetime import UTC, datetime

import numpy as np
import pytest

from adapt_vision.data.corruptions import (
    CATALOG,
    CorruptionKind,
    apply_corruption,
    catalog_sha256,
    corruption_asset_id,
    corruption_run,
    dev_conditions,
    heldout_conditions,
)
from adapt_vision.data.transforms import lineage
from adapt_vision.data.validate import laplacian_variance

NOW = datetime(2026, 11, 10, tzinfo=UTC)


def _textured(size=(256, 256), seed=0):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, (size[1], size[0], 3), dtype=np.uint8)


def _gray(a):
    return a.astype(np.float64).mean(axis=2)


def test_catalog_has_two_dev_severities_and_one_heldout_per_kind():
    """needs §12.2: her bozulma için 2 şiddet + geliştirmede görülmeyen şiddet."""
    dev, held = dev_conditions(), heldout_conditions()
    assert len(dev) == 6 and len(held) == 3
    assert {c.kind for c in held} == set(CorruptionKind) and all(c.severity == 3 for c in held)
    assert len({c.name for c in CATALOG}) == 9 and dev[0].name == "lighting_s1"
    assert catalog_sha256() == catalog_sha256() and len(catalog_sha256()) == 64


def test_corruptions_preserve_shape_dtype_and_are_deterministic():
    img = _textured((200, 120))
    for spec in CATALOG:
        out = apply_corruption(img, spec)
        assert out.shape == img.shape and out.dtype == np.uint8
        assert np.array_equal(out, apply_corruption(img, spec))
    with pytest.raises(ValueError):
        apply_corruption(img[..., 0], CATALOG[0])


def test_lighting_ramp_darkens_left_more_and_grows_with_severity():
    img = np.full((64, 128, 3), 200, dtype=np.uint8)
    s1, s2 = (apply_corruption(img, c) for c in dev_conditions()
              if c.kind is CorruptionKind.LIGHTING)
    assert s1[:, :8].mean() < s1[:, -8:].mean()
    assert s2.mean() < s1.mean() < img.mean()


@pytest.mark.parametrize("kind", [CorruptionKind.BLUR, CorruptionKind.RESOLUTION])
def test_blur_and_resolution_remove_detail_monotonically(kind):
    img = _textured()
    levels = sorted((c for c in CATALOG if c.kind is kind), key=lambda c: c.severity)
    sharp = [laplacian_variance(_gray(apply_corruption(img, c))) for c in levels]
    assert laplacian_variance(_gray(img)) > sharp[0] > sharp[1] > sharp[2]


def test_resolution_is_noop_when_image_is_already_smaller():
    img = _textured((32, 32))
    s3 = next(c for c in heldout_conditions() if c.kind is CorruptionKind.RESOLUTION)
    assert np.array_equal(apply_corruption(img, s3), img)


def test_corruption_run_records_lineage_to_parent():
    """needs §6.2 lineage; FR-04: parametre ve kod hash'i kaydedilir."""
    spec = dev_conditions()[2]
    run = corruption_run("img_parent", spec, now=NOW)
    child = corruption_asset_id("img_parent", spec)
    assert run.output_asset_ids == (child,) and run.parameters["severity"] == spec.severity
    assert run.parameters["name"] == "corruptions_v1" and run.code_hash
    assert lineage(child, [run]) == [child, "img_parent"]
    assert corruption_run("img_parent", spec, now=NOW).id == run.id
