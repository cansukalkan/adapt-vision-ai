"""Görsel model testleri: gerçek MobileNetV3-Small ağırlıklarıyla, sentetik dokular üzerinde."""

import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from adapt_vision.data.split_lock import lock_split
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.vision.analyzer import Analyzer, AnalyzerPaths
from adapt_vision.vision.bank import BankConfig, build_bank, select_images
from adapt_vision.vision.encoder import Encoder, letterbox
from adapt_vision.vision.heatmap import to_original_coordinates

SMALL = BankConfig(n_bank=5, n_reference=2, max_patches=600, seed=1)


@pytest.fixture(scope="module")
def encoder():
    return Encoder(threads=2)


def _texture(seed: int, size=(160, 160)) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = rng.normal(128, 18, size=(size[1], size[0], 1)).clip(0, 255)
    return Image.fromarray(np.repeat(base, 3, axis=2).astype(np.uint8))


def _normals(folder, count=7):
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(count):
        path = folder / f"{i:03}.png"
        _texture(i).save(path)
        paths.append(path)
    return paths


def test_encoder_returns_14x14_patches_and_is_deterministic(encoder):
    image = _texture(0)
    first, box = encoder.extract(image)
    second, _ = encoder.extract(image)
    assert first.shape == (196, 48) and first.dtype == np.float32
    assert np.array_equal(first, second)
    assert (box.width, box.height) == (160, 160)


def test_letterbox_maps_heatmap_back_to_original_size():
    image = Image.new("RGB", (300, 120))
    square, box = letterbox(image)
    assert square.size == (300, 300) and (box.left, box.top) == (0, 90)
    restored = to_original_coordinates(np.ones((14, 14), dtype=np.float32), box)
    assert restored.shape == (120, 300)


def test_bank_split_keeps_reference_images_out_of_the_bank(tmp_path):
    paths = _normals(tmp_path / "train")
    bank_paths, ref_paths = select_images(paths, SMALL)
    assert len(bank_paths) == 5 and len(ref_paths) == 2
    assert not set(bank_paths) & set(ref_paths)


def test_second_bank_build_uses_cache_without_running_the_network(tmp_path, encoder):
    paths = _normals(tmp_path / "train")
    progress = []
    first = build_bank("doku", paths, encoder, tmp_path / "cache", SMALL,
                       lambda d, t: progress.append((d, t)))
    calls_after_first = encoder.calls
    second = build_bank("doku", paths, encoder, tmp_path / "cache", SMALL)
    assert encoder.calls == calls_after_first
    assert np.array_equal(first.patches, second.patches)
    assert len(first.patches) <= SMALL.max_patches
    assert progress[-1] == (7, 7)
    assert first.normal_reference_max > 0


def test_an_image_with_a_foreign_blob_scores_higher_than_a_normal_one(tmp_path, encoder):
    bank = build_bank("doku", _normals(tmp_path / "train"), encoder, tmp_path / "cache", SMALL)
    normal = _texture(100)
    anomalous = normal.copy()
    ImageDraw.Draw(anomalous).ellipse((50, 50, 110, 110), fill=(250, 20, 20))
    normal_score, _ = bank.score(encoder.extract(normal)[0])
    anomalous_score, grid = bank.score(encoder.extract(anomalous)[0])
    assert anomalous_score > normal_score
    row, col = divmod(int(grid.argmax()), grid.shape[1])
    assert 3 <= row <= 10 and 3 <= col <= 10  # en yüksek değer lekenin olduğu orta bölgede


def _analyzer_fixture(tmp_path, encoder):
    raw = tmp_path / "raw"
    for i in range(8):
        folder = raw / "doku" / "train" / "good"
        folder.mkdir(parents=True, exist_ok=True)
        _texture(i).save(folder / f"{i:03}.png")
    (raw / "doku" / "test" / "good").mkdir(parents=True)
    _texture(50).save(raw / "doku" / "test" / "good" / "000.png")
    _texture(51).save(raw / "doku" / "test" / "good" / "001.png")
    assignments = [{"image_path": f"doku/train/good/{i:03}.png", "group_id": f"g{i}",
                    "category": "doku", "defect_type": "good", "is_anomaly": False,
                    "split": "train"} for i in range(8)]
    assignments += [
        {"image_path": "doku/test/good/000.png", "group_id": "g50", "category": "doku",
         "defect_type": "good", "is_anomaly": False, "split": "dev_search"},
        {"image_path": "doku/test/good/001.png", "group_id": "g51", "category": "doku",
         "defect_type": "good", "is_anomaly": False, "split": "final_test"},
    ]
    draft = tmp_path / "split_draft.json"
    draft.write_text(json.dumps({"split_id": "d", "status": "draft", "assignments": assignments}))
    split = tmp_path / "split_v1.json"
    lock_split(draft, split, decision_id="test", primary_category="doku")
    fixtures = tmp_path / "fixtures.json"
    fixtures.write_text(json.dumps({"fixtures": [{"source_path": "doku/train/good/007.png"}]}))
    analyzer = Analyzer(AnalyzerPaths(tmp_path, raw, split, fixtures, tmp_path / "cache",
                                      tmp_path / "artifacts"), SMALL, encoder)
    return analyzer, raw


def test_analyzer_uses_only_train_images_and_excludes_demo_sources(tmp_path, encoder):
    analyzer, raw = _analyzer_fixture(tmp_path, encoder)
    train = analyzer.train_paths("doku")
    assert len(train) == 7
    assert all("train" in p.as_posix() for p in train)
    assert raw / "doku" / "train" / "good" / "007.png" not in train

    result = analyzer.analyze(raw / "doku" / "test" / "good" / "000.png", "doku")
    assert result["score"] >= 0 and result["normal_reference_max"] > 0
    for key in ("heatmap_uri", "overlay_uri"):
        with Image.open(tmp_path / result[key]) as produced:
            assert produced.size == (160, 160)
    assert result["bank"]["n_reference_images"] == 2


def test_analyzer_refuses_a_final_test_image(tmp_path, encoder):
    analyzer, raw = _analyzer_fixture(tmp_path, encoder)
    with pytest.raises(AppError) as info:
        analyzer.analyze(raw / "doku" / "test" / "good" / "001.png", "doku")
    assert info.value.code is ErrorCode.SPLIT_VIOLATION


def test_analyzer_refuses_an_unlocked_split(tmp_path, encoder):
    draft = tmp_path / "draft.json"
    draft.write_text(json.dumps({"status": "draft", "assignments": []}))
    with pytest.raises(AppError):
        Analyzer(AnalyzerPaths(tmp_path, tmp_path, draft, draft, tmp_path, tmp_path), SMALL,
                 encoder)
