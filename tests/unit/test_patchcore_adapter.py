import numpy as np
import pytest

pytest.importorskip("anomalib")

from adapt_vision.vision.patchcore import PatchCoreAdapter, PatchCoreConfig  # noqa: E402
from tests.fixtures.synthetic import smooth_rgb  # noqa: E402

CFG = PatchCoreConfig(backbone="resnet18", pre_trained=False, image_size=64, coreset_ratio=0.25,
                      batch_size=4, device="cpu")


def _normal(seed):
    rng = np.random.default_rng(seed)
    base = np.full((48, 80, 3), 120, dtype=np.int16)
    return np.clip(base + rng.integers(-6, 7, base.shape), 0, 255).astype(np.uint8)


def _defect(seed):
    img = _normal(seed)
    img[16:32, 50:66] = 255
    return img


@pytest.fixture(scope="module")
def fitted():
    model = PatchCoreAdapter(CFG, seed=0)
    report = model.fit([_normal(i) for i in range(8)])
    return model, report


def test_fit_builds_memory_bank(fitted):
    _, report = fitted
    assert report.n_images == 8 and report.memory_bank_size > 0 and report.seconds >= 0


def test_defect_scores_higher_and_map_is_in_original_coordinates(fitted):
    """FR-05/FR-06: skor + orijinal koordinatlı ısı haritası."""
    model, _ = fitted
    normal, defect = model.predict([_normal(100), _defect(101)])
    assert defect.score > normal.score
    assert defect.anomaly_map.shape == (48, 80) and defect.anomaly_map.dtype == np.float32
    inside = defect.anomaly_map[16:32, 50:66].mean()
    outside = defect.anomaly_map[:, :30].mean()
    assert inside > outside


def test_save_load_roundtrip_and_determinism(fitted, tmp_path):
    model, _ = fitted
    sha = model.save(tmp_path / "m.pt")
    assert len(sha) == 64
    again = PatchCoreAdapter.load(tmp_path / "m.pt", seed=0)
    imgs = [_defect(5), smooth_rgb(3, (80, 48))]
    a = [o.score for o in model.predict(imgs)]
    b = [o.score for o in again.predict(imgs)]
    assert np.allclose(a, b)
    twin = PatchCoreAdapter(CFG, seed=0)
    twin.fit([_normal(i) for i in range(8)])
    assert np.allclose([o.score for o in twin.predict(imgs)], a)


def test_predict_before_fit_fails():
    with pytest.raises(RuntimeError, match="fit"):
        PatchCoreAdapter(CFG, seed=0).predict([_normal(0)])
