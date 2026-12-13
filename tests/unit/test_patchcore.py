"""PatchCore çekirdek kümesi, banka önbelleği ve DEC-010 seçim kuralı (sahte kodlayıcıyla)."""

import numpy as np
import pytest
from PIL import Image

from adapt_vision.evaluation.model_search import choose, labelled
from adapt_vision.vision.patchcore import PatchCoreConfig, features_for, fit, greedy_coreset


def test_coreset_is_deterministic_and_keeps_outliers():
    rng = np.random.default_rng(0)
    cluster = rng.normal(0, 0.01, (500, 16)).astype(np.float32)
    outliers = np.eye(16, dtype=np.float32)[:3] * 50
    data = np.concatenate([cluster, outliers])
    first = greedy_coreset(data, 10, 8, seed=1)
    assert np.array_equal(first, greedy_coreset(data, 10, 8, seed=1))
    assert {500, 501, 502} <= set(first.tolist())  # uzak noktalar mutlaka seçilir
    assert len(set(first.tolist())) == 10
    assert np.array_equal(greedy_coreset(data, 9999, 8, seed=1), np.arange(len(data)))


class FakeEncoder:
    """Görüntünün ortalama parlaklığına göre 4×4 ızgarada 8 boyutlu özellik üretir."""

    def __init__(self):
        self.config = PatchCoreConfig(input_size=32, embed_dim=8, coreset_ratio=0.5,
                                      coreset_max=100, projection_dim=4)
        self.version = "fake-v1"
        self.calls = 0

    def extract(self, image):
        self.calls += 1
        value = np.asarray(image.convert("L"), dtype=np.float32).mean() / 255
        grid = np.full((16, 8), value, dtype=np.float32)
        grid[0] += 0.01 * np.arange(8)
        return grid


def _images(tmp_path, values):
    paths = []
    for i, v in enumerate(values):
        p = tmp_path / f"img_{i:02}.png"
        Image.new("RGB", (8, 8), (v, v, v)).save(p)
        paths.append(p)
    return paths


def test_fit_is_cached_and_reproducible(tmp_path):
    train = _images(tmp_path, [100 + i for i in range(10)])
    encoder = FakeEncoder()
    first = fit("toy", train, encoder, tmp_path / "cache")
    calls = encoder.calls
    second = fit("toy", train, encoder, tmp_path / "cache")
    assert encoder.calls == calls  # banka önbellekten geldi, ağ yeniden çalışmadı
    assert first.reference_scores == pytest.approx(second.reference_scores)
    (tmp_path / "probe").mkdir()
    probe = _images(tmp_path / "probe", [250])[0]
    feats = features_for(encoder, probe, tmp_path / "cache")
    assert first.score(feats)[0] == pytest.approx(second.score(feats)[0])
    assert first.score(feats)[0] > max(first.reference_scores)  # parlak görüntü normalden uzak
    assert first.meta["n_reference_images"] == 1 and first.meta["n_bank_images"] == 9


def test_augmented_bank_uses_its_own_key_and_more_patches(tmp_path):
    """Artırma yalnız bankaya girer: ayrı anahtar, (1 + k) kat patch; referans aynı kalır."""
    train = _images(tmp_path, [100 + i for i in range(10)])
    plain = fit("toy", train, FakeEncoder(), tmp_path / "cache")
    augmented = fit("toy", train, FakeEncoder(), tmp_path / "cache", augment=("hflip", "rot90"))
    assert augmented.meta["key"] != plain.meta["key"]
    assert augmented.meta["patches_total"] == 3 * plain.meta["patches_total"]
    assert augmented.meta["augment"] == ["hflip", "rot90"]
    assert augmented.meta["n_reference_images"] == plain.meta["n_reference_images"]


def test_extra_bank_images_join_only_the_bank_with_their_own_key(tmp_path):
    """DEC-018 §2: insan onaylı sağlam görüntü yalnız bankaya girer; boş hâlde
    anahtar değişmez; referans görüntüleri aynı kalır; benzer görüntünün skoru düşer."""
    train = _images(tmp_path, [100 + i for i in range(10)])
    (tmp_path / "extra").mkdir()
    extra = _images(tmp_path / "extra", [250])[0]
    (tmp_path / "probe").mkdir()
    probe = _images(tmp_path / "probe", [250])[0]
    encoder = FakeEncoder()
    plain = fit("toy", train, encoder, tmp_path / "cache")
    same = fit("toy", train, encoder, tmp_path / "cache", extra_bank=())
    fed = fit("toy", train, encoder, tmp_path / "cache", extra_bank=(extra,))
    assert same.meta["key"] == plain.meta["key"] and fed.meta["key"] != plain.meta["key"]
    assert fed.meta["n_bank_images"] == plain.meta["n_bank_images"] + 1
    assert fed.meta["n_extra_bank_images"] == 1
    assert fed.meta["n_reference_images"] == plain.meta["n_reference_images"]
    feats = features_for(encoder, probe, tmp_path / "cache")
    assert fed.score(feats)[0] < plain.score(feats)[0]


def _cell(candidate, category, auroc, ms):
    return {"candidate": candidate, "category": category, "dev_search": {"auroc": auroc},
            "ms_per_image": ms}


def test_choose_prefers_faster_within_margin_and_excludes_v1_and_slow():
    cells = [_cell("v1", "a", 0.99, 10), _cell("pc224", "a", 0.950, 100),
             _cell("pc256", "a", 0.953, 150), _cell("pc320", "a", 0.970, 1500)]
    result = choose(cells)
    assert result["chosen"] == "pc224"  # pc256 yalnız 0,003 iyi; pc320 1 sn sınırını aşıyor
    cells[2] = _cell("pc256", "a", 0.960, 150)
    assert choose(cells)["chosen"] == "pc256"


def test_labelled_refuses_final_test():
    with pytest.raises(ValueError):
        labelled(None, "screw", "final_test")


def test_default_backbone_keeps_v3_key_and_version():
    from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreConfig

    config = CANDIDATES["pc256"]
    assert config.key() == "fe2d3bd51305d1df"  # v3 anahtarı (DEC-016 öncesi)
    assert config.encoder_version == "wrn50_2-IMAGENET1K_V1-l2l3-avg3-d512-256-v1"
    other = PatchCoreConfig(input_size=256, backbone="densenet201")
    assert other.key() != config.key() and "densenet201" in other.encoder_version


def test_knn_score_averages_the_k_nearest_bank_patches():
    import numpy as np

    from adapt_vision.vision.patchcore import PatchCoreModel

    memory = np.array([[0.0], [1.0], [3.0], [10.0]], dtype=np.float32)
    model = PatchCoreModel(memory, [], {})
    query = np.array([[0.0]], dtype=np.float32)
    assert model.patch_distances(query, 1)[0] == 0.0
    assert np.isclose(model.patch_distances(query, 3)[0], (0 + 1 + 3) / 3)
