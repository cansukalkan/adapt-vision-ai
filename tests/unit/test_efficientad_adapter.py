import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("anomalib")

from pydantic import ValidationError  # noqa: E402

from adapt_vision.vision.efficientad import EfficientAdAdapter, EfficientAdConfig  # noqa: E402
from tests.fixtures.synthetic import write_rgb  # noqa: E402

CFG = EfficientAdConfig(train_steps=2, batch_size=4, device="cpu")


def _normal(seed):
    rng = np.random.default_rng(seed)
    base = np.full((48, 80, 3), 120, dtype=np.int16)
    return np.clip(base + rng.integers(-6, 7, base.shape), 0, 255).astype(np.uint8)


@pytest.fixture(scope="module")
def penalty(tmp_path_factory):
    root = tmp_path_factory.mktemp("penalty")
    return [write_rgb(root / f"p{i}.png", (64, 48), 900 + i) for i in range(3)]


@pytest.fixture(scope="module")
def fitted(penalty):
    model = EfficientAdAdapter(CFG, seed=0, penalty_paths=penalty)
    before = {k: v.clone() for k, v in model._model.teacher.state_dict().items()}
    report = model.fit([_normal(i) for i in range(5)])
    return model, report, before


def test_fit_trains_student_with_frozen_teacher_and_train_quantiles(fitted):
    """ADR-010: teacher donuk; harita quantile'ları train içi ayrılmış görüntülerden."""
    model, report, before = fitted
    assert report.n_images == 5 and report.train_steps == 2 and np.isfinite(report.final_loss)
    after = model._model.teacher.state_dict()
    assert all(torch.equal(before[k], after[k]) for k in before)
    inner = model._model
    assert inner.is_set(inner.mean_std) and inner.is_set(inner.quantiles)
    assert model.localizes and model.family == "efficientad"


def test_predict_returns_scores_and_original_coordinate_maps(fitted):
    """FR-05/FR-06: skor + orijinal koordinatlı ısı haritası."""
    model, _, _ = fitted
    a, b = model.predict([_normal(100), _normal(101)[:40, :60]])
    assert a.anomaly_map.shape == (48, 80) and b.anomaly_map.shape == (40, 60)
    assert np.isfinite([a.score, b.score]).all() and a.anomaly_map.dtype == np.float32


def test_fit_is_deterministic_on_cpu_for_same_seed(penalty):
    """NFR-01: aynı seed + aynı veri → aynı skorlar (CPU)."""
    scores = []
    for _ in range(2):
        model = EfficientAdAdapter(CFG, seed=7, penalty_paths=penalty)
        model.fit([_normal(i) for i in range(4)])
        scores.append([o.score for o in model.predict([_normal(50)])])
    assert scores[0] == pytest.approx(scores[1], abs=1e-6)


def test_save_load_roundtrip_reproduces_scores(fitted, tmp_path):
    model, _, _ = fitted
    sha = model.save(tmp_path / "ead.pt")
    loaded = EfficientAdAdapter.load(tmp_path / "ead.pt", seed=0)
    img = [_normal(200)]
    assert len(sha) == 64
    assert loaded.predict(img)[0].score == pytest.approx(model.predict(img)[0].score, abs=1e-6)


def test_teacher_weights_are_loaded_and_hashed(tmp_path, penalty):
    donor = EfficientAdAdapter(CFG, seed=1)
    path = tmp_path / "pretrained_teacher_small.pth"
    torch.save(donor._model.teacher.state_dict(), path)
    model = EfficientAdAdapter(CFG, seed=2, teacher_weights=path, penalty_paths=penalty)
    w = "conv1.weight"
    assert torch.equal(model._model.teacher.state_dict()[w], donor._model.teacher.state_dict()[w])
    assert model.teacher_weights_sha256 is not None and len(model.teacher_weights_sha256) == 64
    assert not any(p.requires_grad for p in model._model.teacher.parameters())


def test_fit_requires_penalty_and_two_images(penalty):
    with pytest.raises(ValueError, match="ceza"):
        EfficientAdAdapter(CFG, seed=0).fit([_normal(0), _normal(1)])
    with pytest.raises(ValueError, match="iki"):
        EfficientAdAdapter(CFG, seed=0, penalty_paths=penalty).fit([_normal(0)])
    with pytest.raises(RuntimeError):
        EfficientAdAdapter(CFG, seed=0).predict([_normal(0)])
    with pytest.raises(ValidationError):
        EfficientAdConfig(image_size=128)
