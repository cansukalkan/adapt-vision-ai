import numpy as np
import pytest

from adapt_vision.analysis.quality_profile import quality_profile, quality_table
from adapt_vision.data.quality import QUALITY_FEATURES, gray_quality, image_quality


def test_gray_quality_features():
    """needs §6.1: blur/pozlama ölçümleri (ölçüm, karar değil)."""
    flat = np.full((10, 10), 128, np.uint8)
    q = gray_quality(flat)
    assert set(q) == set(QUALITY_FEATURES)
    assert q["blur_laplacian_var"] == 0.0 and q["contrast_std"] == 0.0
    assert q["clipped_fraction"] == 0.0 and q["brightness_mean"] == pytest.approx(128 / 255)
    assert image_quality(np.stack([flat] * 3, axis=2)) == q


def test_quality_profile_summarizes_per_group_and_feature():
    """needs §6.1 'Profil': kategori/koşul bazında dağılım özeti."""
    imgs = [("a", np.full((8, 8, 3), 50, np.uint8)), ("b", np.full((8, 8, 3), 150, np.uint8))]
    table = quality_table(imgs).assign(condition="clean")
    assert list(table.columns[:5]) == ["asset_id", *QUALITY_FEATURES]
    prof = quality_profile(table, ["condition"])
    assert set(prof.feature) == set(QUALITY_FEATURES) and (prof.n == 2).all()
    b = prof.set_index("feature").loc["brightness_mean"]
    assert b["mean"] == pytest.approx(100 / 255) and b["p50"] == pytest.approx(100 / 255)
    assert list(prof.columns) == ["condition", "feature", "n", "mean", "std", "p05", "p50", "p95"]
