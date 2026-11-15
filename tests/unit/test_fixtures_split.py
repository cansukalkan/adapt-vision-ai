import hashlib
from pathlib import Path

from adapt_vision.data.fixtures import copy_fixtures, select_fixtures
from adapt_vision.data.mvtec import MvtecRecord, scan_mvtec
from adapt_vision.data.split import check_no_group_overlap, draft_split
from adapt_vision.files import sha256_file


def _rec(path: str, split: str, defect: str) -> MvtecRecord:
    category = path.split("/")[0]
    mask = None if defect == "good" else path.replace(f"test/{defect}", f"ground_truth/{defect}")
    return MvtecRecord(path, category, split, defect, mask, defect != "good")  # type: ignore[arg-type]


def _records() -> list[MvtecRecord]:
    recs = [_rec(f"nut/train/good/{i:03}.png", "train", "good") for i in range(5)]
    recs += [_rec(f"nut/test/good/{i:03}.png", "test", "good") for i in range(6)]
    recs += [_rec(f"nut/test/crack/{i:03}.png", "test", "crack") for i in range(6)]
    return sorted(recs)


def _unique_shas(records):
    return {r.image_path: hashlib.sha256(r.image_path.encode()).hexdigest() for r in records}


def test_train_good_goes_to_train_and_test_is_stratified():
    recs = _records()
    split = draft_split(recs, _unique_shas(recs), seed=1, forced_dev=set())
    by_path = {a["image_path"]: a["split"] for a in split["assignments"]}
    assert all(by_path[r.image_path] == "train" for r in recs if r.official_split == "train")
    for defect in ("good", "crack"):
        parts = [by_path[r.image_path] for r in recs if r.official_split == "test"
                 and r.defect_type == defect]
        assert {"dev_search", "dev_confirm", "final_test"} <= set(parts)
    assert split["status"] == "draft"


def test_same_seed_gives_identical_split_and_other_seed_differs():
    recs = _records()
    shas = _unique_shas(recs)
    assert draft_split(recs, shas, 7, set()) == draft_split(recs, shas, 7, set())
    first = draft_split(recs, shas, 7, set())["assignments"]
    second = draft_split(recs, shas, 8, set())["assignments"]
    assert first != second


def test_identical_content_stays_in_one_partition():
    recs = _records()
    shas = _unique_shas(recs)
    twin_a, twin_b = "nut/test/crack/000.png", "nut/test/good/005.png"
    shas[twin_b] = shas[twin_a]
    split = draft_split(recs, shas, 3, set())
    by_path = {a["image_path"]: a for a in split["assignments"]}
    assert by_path[twin_a]["group_id"] == by_path[twin_b]["group_id"]
    assert by_path[twin_a]["split"] == by_path[twin_b]["split"]
    assert check_no_group_overlap(split) == []


def test_duplicate_of_a_train_image_is_pulled_into_train():
    recs = _records()
    shas = _unique_shas(recs)
    shas["nut/test/good/000.png"] = shas["nut/train/good/000.png"]
    split = draft_split(recs, shas, 3, set())
    by_path = {a["image_path"]: a["split"] for a in split["assignments"]}
    assert by_path["nut/test/good/000.png"] == "train"


def test_forced_demo_images_never_reach_final_test():
    recs = _records()
    forced = {r.image_path for r in recs if r.official_split == "test"}
    split = draft_split(recs, _unique_shas(recs), 5, forced_dev=forced)
    assert all(a["split"] != "final_test" for a in split["assignments"])


def test_overlap_checker_detects_a_group_in_two_partitions():
    split = {"assignments": [
        {"image_path": "a", "group_id": "g1", "split": "train"},
        {"image_path": "b", "group_id": "g1", "split": "final_test"},
    ]}
    assert check_no_group_overlap(split) == ["g1"]


def _write_png(path: Path, color: int) -> None:
    from PIL import Image

    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (8, 6), (color, color, color)).save(path)


def test_select_and_copy_fixtures_keep_raw_bytes(tmp_path):
    raw = tmp_path / "raw"
    _write_png(raw / "nut/train/good/000.png", 10)
    _write_png(raw / "nut/train/good/001.png", 20)
    _write_png(raw / "nut/test/crack/000.png", 30)
    _write_png(raw / "nut/ground_truth/crack/000_mask.png", 255)
    records = scan_mvtec(raw)
    chosen = select_fixtures(records, ["nut"], seed=1, preferred_defects={"nut": "crack"})
    assert [c.is_anomaly for c in chosen] == [False, True]
    entries = copy_fixtures(chosen, raw, tmp_path / "out")
    assert len(entries) == 2
    for entry in entries:
        copied = tmp_path / "out" / entry["path"]
        assert sha256_file(copied) == sha256_file(raw / entry["source_path"]) == entry["sha256"]
        assert (entry["width"], entry["height"]) == (8, 6)
    anomaly = entries[1]
    assert anomaly["mask_path"] and (tmp_path / "out" / anomaly["mask_path"]).is_file()
