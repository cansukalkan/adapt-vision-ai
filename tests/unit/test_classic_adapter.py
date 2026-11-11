import numpy as np
import pytest

from adapt_vision.vision.classic import ClassicAdapter, ClassicConfig, classic_features

CFG = ClassicConfig(image_size=32)


def _normal(seed):
    rng = np.random.default_rng(seed)
    base = np.full((48, 80, 3), 120, dtype=np.int16)
    return np.clip(base + rng.integers(-6, 7, base.shape), 0, 255).astype(np.uint8)


def _defect(seed):
    img = _normal(seed)
    img[16:32, 50:66] = 255
    return img


@pytest.fixture
def fitted():
    model = ClassicAdapter(CFG, seed=0)
    report = model.fit([_normal(i) for i in range(12)])
    return model, report


def test_defect_scores_higher_and_map_is_constant(fitted):
    """needs §7.1: düşük maliyetli klasik kontrol; lokalizasyon üretmez."""
    model, report = fitted
    assert report.n_images == 12 and report.seconds >= 0
    normal, defect = model.predict([_normal(100), _defect(101)])
    assert defect.score > normal.score
    assert defect.anomaly_map.shape == (48, 80) and np.all(defect.anomaly_map == defect.score)
    assert model.localizes is False and model.family == "classic"


def test_features_are_fixed_length_and_deterministic():
    a = classic_features(_normal(0), CFG)
    assert a.shape == (3 * 16 + 16 + 4,) and np.array_equal(a, classic_features(_normal(0), CFG))


def test_save_load_roundtrip(fitted, tmp_path):
    model, _ = fitted
    sha = model.save(tmp_path / "classic.bin")
    loaded = ClassicAdapter.load(tmp_path / "classic.bin", seed=0)
    assert len(sha) == 64 and loaded.config == CFG
    assert loaded.predict([_defect(5)])[0].score == pytest.approx(
        model.predict([_defect(5)])[0].score)


def test_classic_validates_usage():
    with pytest.raises(ValueError):
        ClassicAdapter(CFG, seed=0).fit([_normal(0)])
    with pytest.raises(RuntimeError):
        ClassicAdapter(CFG, seed=0).predict([_normal(0)])
