import json

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from adapt_vision.data.fault_injection import INJECTION_TYPES, build_fixture, score_fixture
from adapt_vision.data.health import run_health
from adapt_vision.data.phash import calibrate_threshold, distance, thumbnail_vector
from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split, lock_split


def _texture(seed: int, size=128) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = rng.normal(128, 40, size=(size // 8, size // 8, 1)).clip(0, 255)
    small = Image.fromarray(np.repeat(base, 3, axis=2).astype(np.uint8))
    return small.resize((size, size), Image.NEAREST)  # keskin kenarlar: gerçekten bulanık değil


def test_near_duplicate_distance_separates_copies_from_different_images(tmp_path):
    image = _texture(1)
    brighter = ImageEnhance.Brightness(image).enhance(1.1)
    assert distance(thumbnail_vector(image), thumbnail_vector(brighter)) < 0.05
    assert distance(thumbnail_vector(image), thumbnail_vector(_texture(2))) > 0.5
    paths = []
    for i in range(3):
        _texture(i).save(tmp_path / f"{i}.png")
        paths.append(tmp_path / f"{i}.png")
    calibration = calibrate_threshold(paths)
    assert calibration["threshold"] == 2 * calibration["max_copy_distance"] > 0


def _dataset(tmp_path):
    raw = tmp_path / "raw"
    assignments = []

    def add(rel, image, split, defect="good", raw_bytes=None):
        path = raw / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if raw_bytes is not None:
            path.write_bytes(raw_bytes)
        else:
            image.save(path)
        assignments.append({"image_path": rel, "group_id": rel, "category": "doku",
                            "defect_type": defect, "is_anomaly": defect != "good", "split": split})

    for i in range(6):
        add(f"doku/train/good/{i:03}.png", _texture(i), "train")
    add("doku/test/good/000.png", _texture(100), "dev_search")
    # 000 eğitim görüntüsünün hafif parlak kopyası geliştirmede: bölmeler arası yakın tekrar
    add("doku/test/good/001.png", ImageEnhance.Brightness(_texture(0)).enhance(1.05), "dev_search")
    add("doku/test/good/002.png", _texture(101).filter(ImageFilter.GaussianBlur(6)), "dev_search")
    add("doku/test/good/003.png", None, "dev_search", raw_bytes=b"\x89PNG bozuk")
    add("doku/test/good/900.png", _texture(900), "final_test")
    draft = tmp_path / "draft.json"
    draft.write_text(json.dumps({"status": "draft", "assignments": assignments}))
    split_file = tmp_path / "split_v1.json"
    lock_split(draft, split_file, decision_id="t", primary_category="doku")
    return SplitGuard(load_locked_split(split_file), raw), raw


def _by_type(report):
    out = {}
    for issue in report["issues"]:
        out.setdefault(issue["issue_type"], []).append(issue)
    return out


def test_health_flags_blur_quarantines_corrupt_files_and_blocks_split_conflicts(tmp_path):
    guard, raw = _dataset(tmp_path)
    report = run_health(guard, "doku")
    issues = _by_type(report)
    corrupt = issues["decode_error"][0]
    assert corrupt["image_path"] == "doku/test/good/003.png"
    assert (corrupt["severity"], corrupt["disposition"]) == ("blocking", "quarantined")
    assert [i["image_path"] for i in issues["blur_warning"]] == ["doku/test/good/002.png"]
    assert issues["blur_warning"][0]["disposition"] == "flagged"
    conflict = issues["split_conflict"]
    assert {c["image_path"] for c in conflict} == {"doku/train/good/000.png",
                                                    "doku/test/good/001.png"}
    assert all(c["severity"] == "blocking" for c in conflict)
    assert report["summary"]["blocking"] == 3 and report["summary"]["experiments_allowed"] is False


def test_health_never_reads_final_test_images(tmp_path):
    guard, raw = _dataset(tmp_path)
    report = run_health(guard, "doku")
    assert all("900" not in issue["image_path"] for issue in report["issues"])
    assert report["summary"]["images_checked"] == 10  # 6 train + 4 dev; final yok


def test_health_reports_reference_quality_from_clean_train_images(tmp_path):
    guard, raw = _dataset(tmp_path)
    reference = run_health(guard, "doku")["summary"]["reference"]
    assert reference["images"] == 6
    assert reference["mean_brightness"] > 0 and reference["laplacian_variance"] > 0


def test_fault_injection_fixture_is_detected_per_type(tmp_path):
    sources = []
    for i in range(4):
        path = tmp_path / "src" / f"{i}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        _texture(i).save(path)
        sources.append(path)
    fixture = build_fixture(sources, tmp_path / "fixture", seed=3)
    assert {f["injected"] for f in fixture} == set(INJECTION_TYPES) | {"clean"}
    scores = score_fixture(fixture, reference_size=(128, 128), threshold=0.05)
    for injected in INJECTION_TYPES:
        assert scores[injected]["recall"] == 1.0, injected
    assert scores["clean"]["false_alarms"] == 0


def test_near_duplicate_check_marks_itself_unreliable_when_everything_looks_alike(tmp_path):
    raw = tmp_path / "raw"
    assignments = []
    base = _texture(5)
    for i in range(8):  # hepsi neredeyse aynı: ölçü ayırt edici değil
        rel = f"doku/train/good/{i:03}.png"
        (raw / rel).parent.mkdir(parents=True, exist_ok=True)
        ImageEnhance.Brightness(base).enhance(1 + i * 0.002).save(raw / rel)
        assignments.append({"image_path": rel, "group_id": rel, "category": "doku",
                            "defect_type": "good", "is_anomaly": False,
                            "split": "train" if i < 6 else "dev_search"})
    draft = tmp_path / "draft.json"
    draft.write_text(json.dumps({"status": "draft", "assignments": assignments}))
    split_file = tmp_path / "split_v1.json"
    lock_split(draft, split_file, decision_id="t", primary_category="doku")
    report = run_health(SplitGuard(load_locked_split(split_file), raw), "doku")
    near = report["summary"]["near_duplicate"]
    assert near["reliable"] is False and near["closest_pairs"]
    assert report["summary"]["experiments_allowed"] is True
    assert not any(i["issue_type"] == "split_conflict" for i in report["issues"])
