import numpy as np
import pandas as pd
import pytest

from adapt_vision.analysis.drift import DriftConfig, drift_summary, holm, pca_features
from adapt_vision.analysis.quality_profile import quality_table
from adapt_vision.data.corruptions import CorruptionKind, apply_corruption, dev_conditions
from adapt_vision.data.quality import QUALITY_FEATURES


def _noise(seed: int) -> np.ndarray:
    return np.random.default_rng(seed).integers(0, 256, (64, 64, 3), dtype=np.uint8)


def test_holm_adjustment_known_values():
    assert holm([0.01, 0.04, 0.03]).tolist() == pytest.approx([0.03, 0.06, 0.06])


def test_same_distribution_has_no_drift():
    rng = np.random.default_rng(0)
    ref = pd.DataFrame({"x": rng.normal(0, 1, 200)})
    tgt = pd.DataFrame({"x": rng.normal(0, 1, 100)})
    rep = drift_summary(ref, tgt, ["x"])
    assert rep.status == "no_drift" and rep.drifted_features == []
    assert rep.as_dict() == {"version": "drift_v1", "status": "no_drift", "n_reference": 200,
                             "n_target": 100, "drifted_features": []}


def test_blur_corruption_is_detected_as_quality_drift():
    """needs §13 'Veri kalite aracı': enjekte edilen bulanıklık blur özelliğinde drift verir."""
    blur = next(c for c in dev_conditions() if c.kind is CorruptionKind.BLUR and c.severity == 2)
    ref = quality_table((str(i), _noise(i)) for i in range(30))
    tgt = quality_table((str(i), apply_corruption(_noise(100 + i), blur)) for i in range(30))
    rep = drift_summary(ref, tgt, QUALITY_FEATURES)
    assert rep.status == "drift" and "blur_laplacian_var" in rep.drifted_features
    assert {"p_holm", "effect", "drifted"} <= set(rep.features.columns)


def test_small_samples_are_reported_not_flagged():
    ref = pd.DataFrame({"x": np.arange(5.0)})
    tgt = pd.DataFrame({"x": np.arange(5.0) + 100})
    rep = drift_summary(ref, tgt, ["x"], DriftConfig(min_samples=20))
    assert rep.status == "insufficient_samples" and rep.drifted_features == []


def test_drift_requires_known_features():
    with pytest.raises(ValueError):
        drift_summary(pd.DataFrame({"x": [1.0]}), pd.DataFrame({"x": [1.0]}), ["y"])
    with pytest.raises(ValueError):
        drift_summary(pd.DataFrame({"x": [1.0]}), pd.DataFrame({"x": [1.0]}), [])


def test_pca_features_project_onto_reference_components():
    """needs §6.2: sabit encoder embedding'leri referansın temel bileşenlerine izdüşürülür."""
    rng = np.random.default_rng(0)
    ref = rng.normal(size=(50, 10))
    r, t = pca_features(ref, ref[:20] + 5.0, k=3)
    assert list(r.columns) == ["emb_pc1", "emb_pc2", "emb_pc3"]
    assert r.shape == (50, 3) and t.shape == (20, 3)
    assert np.allclose(r.mean().to_numpy(), 0.0, atol=1e-9)
    with pytest.raises(ValueError):
        pca_features(ref, ref[:, :5])
