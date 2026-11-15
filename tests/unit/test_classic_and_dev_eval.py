import json

import numpy as np
import pytest
from PIL import Image, ImageDraw

from adapt_vision.data.split_lock import lock_split
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.evaluation.dev_eval import evaluate_partition
from adapt_vision.vision.analyzer import Analyzer, AnalyzerPaths
from adapt_vision.vision.bank import BankConfig
from adapt_vision.vision.classic import ClassicEncoder

SMALL = BankConfig(n_bank=6, n_reference=2, max_patches=800, seed=1)


def _texture(seed: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = rng.normal(128, 18, size=(128, 128, 1)).clip(0, 255)
    return Image.fromarray(np.repeat(base, 3, axis=2).astype(np.uint8))


def _dataset(tmp_path):
    raw = tmp_path / "raw"
    assignments = []

    def add(rel, image, split, defect):
        (raw / rel).parent.mkdir(parents=True, exist_ok=True)
        image.save(raw / rel)
        assignments.append({"image_path": rel, "group_id": rel, "category": "doku",
                            "defect_type": defect, "is_anomaly": defect != "good",
                            "split": split})

    for i in range(8):
        add(f"doku/train/good/{i:03}.png", _texture(i), "train", "good")
    for i in range(3):
        add(f"doku/test/good/{i:03}.png", _texture(100 + i), "dev_search", "good")
    for i in range(3):
        image = _texture(200 + i)
        ImageDraw.Draw(image).ellipse((40, 40, 90, 90), fill=(250, 20, 20))
        add(f"doku/test/leke/{i:03}.png", image, "dev_search", "leke")
        mask = Image.new("L", (128, 128), 0)
        ImageDraw.Draw(mask).ellipse((40, 40, 90, 90), fill=255)
        (raw / "doku/ground_truth/leke").mkdir(parents=True, exist_ok=True)
        mask.save(raw / f"doku/ground_truth/leke/{i:03}_mask.png")
    add("doku/test/good/900.png", _texture(900), "final_test", "good")
    draft = tmp_path / "draft.json"
    draft.write_text(json.dumps({"status": "draft", "assignments": assignments}))
    split = tmp_path / "split_v1.json"
    lock_split(draft, split, decision_id="test", primary_category="doku")
    fixtures = tmp_path / "fixtures.json"
    fixtures.write_text(json.dumps({"fixtures": []}))
    return AnalyzerPaths(tmp_path, raw, split, fixtures, tmp_path / "cache", tmp_path / "art")


def test_classic_encoder_produces_one_feature_vector_per_cell_deterministically():
    encoder = ClassicEncoder()
    first, box = encoder.extract(_texture(1))
    second, _ = encoder.extract(_texture(1))
    assert first.shape == (196, 15)
    assert np.array_equal(first, second)
    assert np.allclose(first[:, 7:].sum(axis=1), 1.0, atol=1e-5)  # yön histogramı normalize
    assert (box.width, box.height) == (128, 128)


def test_dev_evaluation_reports_image_and_pixel_metrics_for_dev_search_only(tmp_path):
    analyzer = Analyzer(_dataset(tmp_path), SMALL, ClassicEncoder())
    report = evaluate_partition(analyzer, "doku", "classic")
    assert report["partition"] == "dev_search"
    assert report["image"]["n"] == 6 and report["image"]["n_anomalous"] == 3
    assert report["image"]["auroc"] == 1.0  # kırmızı leke klasik renk özellikleriyle bile belirgin
    assert report["pixel"]["pixel_auroc"] > 0.9
    assert set(report["by_defect_type"]) == {"leke"}
    assert all("final" not in s["defect_type"] for s in report["scores"])


def test_dev_evaluation_refuses_other_partitions(tmp_path):
    analyzer = Analyzer(_dataset(tmp_path), SMALL, ClassicEncoder())
    for partition in ("dev_confirm", "final_test"):
        with pytest.raises(AppError) as info:
            evaluate_partition(analyzer, "doku", "classic", partition)
        assert info.value.code is ErrorCode.SPLIT_VIOLATION
