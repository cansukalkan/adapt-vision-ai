from pathlib import Path

from adapt_vision.data.coverage import coverage_matrix, load_mapping, render_coverage_markdown
from adapt_vision.data.mvtec import scan_mvtec

MAPPING = {
    "targets": {
        "crack": {"label_tr": "Çatlak", "defect_types": ["crack"]},
        "corrosion": {"label_tr": "Korozyon", "defect_types": [], "why_empty": "yok"},
        "deformation": {"label_tr": "Deformasyon", "defect_types": ["bent"]},
    }
}


def _touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"png")


def _fake_mvtec(root: Path) -> Path:
    _touch(root / "nut" / "train" / "good" / "000.png")
    _touch(root / "nut" / "test" / "good" / "000.png")
    _touch(root / "nut" / "test" / "crack" / "000.png")
    _touch(root / "nut" / "ground_truth" / "crack" / "000_mask.png")
    _touch(root / "nut" / "test" / "bent" / "000.png")  # maskesi kasıtlı eksik
    _touch(root / "nut" / "test" / "scratch" / "000.png")
    _touch(root / "nut" / "ground_truth" / "scratch" / "000_mask.png")
    (root / "readme.txt").write_text("x")
    return root


def test_scan_finds_images_and_matches_masks(tmp_path):
    records = scan_mvtec(_fake_mvtec(tmp_path))
    by_path = {r.image_path: r for r in records}
    assert len(records) == 5
    train = by_path["nut/train/good/000.png"]
    assert train.official_split == "train" and not train.is_anomaly and train.mask_path is None
    crack = by_path["nut/test/crack/000.png"]
    assert crack.is_anomaly and crack.mask_path == "nut/ground_truth/crack/000_mask.png"
    assert by_path["nut/test/bent/000.png"].mask_path is None
    assert by_path["nut/test/good/000.png"].defect_type == "good"


def test_scan_output_is_sorted_and_deterministic(tmp_path):
    root = _fake_mvtec(tmp_path)
    assert scan_mvtec(root) == scan_mvtec(root)
    paths = [r.image_path for r in scan_mvtec(root)]
    assert paths == sorted(paths)


def test_coverage_maps_targets_and_puts_rest_into_other(tmp_path):
    rows = coverage_matrix(scan_mvtec(_fake_mvtec(tmp_path)), MAPPING)
    as_tuple = {(r.target, r.category, r.defect_type): (r.images, r.masks) for r in rows}
    assert as_tuple[("crack", "nut", "crack")] == (1, 1)
    assert as_tuple[("deformation", "nut", "bent")] == (1, 0)
    assert as_tuple[("other", "nut", "scratch")] == (1, 1)
    assert not any(r.defect_type == "good" for r in rows)


def test_empty_target_is_reported_as_no_data(tmp_path):
    rows = coverage_matrix(scan_mvtec(_fake_mvtec(tmp_path)), MAPPING)
    text = render_coverage_markdown(rows, MAPPING)
    assert "Korozyon" in text
    assert "veri yok" in text


def test_load_mapping_reads_project_config():
    mapping = load_mapping()
    assert mapping["targets"]["corrosion"]["defect_types"] == []
