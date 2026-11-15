"""Split kilidi ve final test kapısı (needs §5.3, FR-14, AC-14).

Bu testler, araştırma tarafındaki hiçbir kodun (ajanlar, model, API) final test
görüntülerine erişemediğini gösterir.
"""

import json
from pathlib import Path

import pytest

from adapt_vision.data.final_export import export_final_test
from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.data.split_lock import load_locked_split, lock_split
from adapt_vision.domain.errors import AppError, ErrorCode


def _draft(tmp_path: Path) -> Path:
    assignments = [
        {"image_path": "nut/train/good/000.png", "group_id": "g0", "category": "nut",
         "defect_type": "good", "is_anomaly": False, "split": "train"},
        {"image_path": "nut/test/crack/000.png", "group_id": "g1", "category": "nut",
         "defect_type": "crack", "is_anomaly": True, "split": "dev_search"},
        {"image_path": "nut/test/crack/001.png", "group_id": "g2", "category": "nut",
         "defect_type": "crack", "is_anomaly": True, "split": "final_test"},
        {"image_path": "nut/test/good/000.png", "group_id": "g3", "category": "nut",
         "defect_type": "good", "is_anomaly": False, "split": "final_test"},
    ]
    path = tmp_path / "split_draft_v0.json"
    path.write_text(json.dumps({"split_id": "split_draft_v0", "status": "draft", "seed": 1,
                                "rules_version": "r1", "assignments": assignments}),
                    encoding="utf-8")
    return path


def _raw(tmp_path: Path) -> Path:
    raw = tmp_path / "raw"
    for rel in ("nut/train/good/000.png", "nut/test/crack/000.png", "nut/test/crack/001.png",
                "nut/test/good/000.png", "nut/ground_truth/crack/001_mask.png"):
        (raw / rel).parent.mkdir(parents=True, exist_ok=True)
        (raw / rel).write_bytes(rel.encode())
    return raw


def test_locking_writes_a_locked_split_with_a_verifiable_hash(tmp_path):
    out = tmp_path / "split_v1.json"
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    locked = load_locked_split(out)
    assert locked.status == "locked" and locked.split_id == "split_v1"
    assert locked.primary_category == "nut"
    assert locked.partition_of("nut/test/crack/001.png") == "final_test"


def test_editing_a_locked_split_is_detected(tmp_path):
    out = tmp_path / "split_v1.json"
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    data = json.loads(out.read_text(encoding="utf-8"))
    data["assignments"][2]["split"] = "dev_search"  # final test örneğini geliştirmeye kaydırma
    out.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(AppError) as info:
        load_locked_split(out)
    assert info.value.code is ErrorCode.ARTIFACT_MISMATCH


def test_locking_twice_refuses_to_overwrite(tmp_path):
    out = tmp_path / "split_v1.json"
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    with pytest.raises(AppError):
        lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")


def test_guard_refuses_final_test_images_for_research_code(tmp_path):
    out = tmp_path / "split_v1.json"
    raw = _raw(tmp_path)
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    guard = SplitGuard(load_locked_split(out), raw)
    guard.assert_research_access(raw / "nut" / "test" / "crack" / "000.png")  # dev: izinli
    for forbidden in (raw / "nut/test/crack/001.png", raw / "nut/test/good/000.png",
                      raw / "nut/ground_truth/crack/001_mask.png"):
        with pytest.raises(AppError) as info:
            guard.assert_research_access(forbidden)
        assert info.value.code is ErrorCode.SPLIT_VIOLATION and info.value.http_status == 403


def test_guard_lists_only_allowed_partitions(tmp_path):
    out = tmp_path / "split_v1.json"
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    guard = SplitGuard(load_locked_split(out), _raw(tmp_path))
    paths = guard.research_paths("nut", partitions=("dev_search", "final_test"))
    assert [p.name for p in paths] == ["000.png"]  # final test listeye hiç girmez


def test_final_export_copies_only_final_images_and_masks_outside_the_project(tmp_path):
    out = tmp_path / "split_v1.json"
    raw = _raw(tmp_path)
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    final_root = tmp_path / "final"
    manifest = export_final_test(load_locked_split(out), raw, final_root,
                                 project_root=tmp_path / "proje")
    copied = sorted(p.relative_to(final_root).as_posix() for p in final_root.rglob("*.png"))
    assert copied == ["mvtec_ad/nut/ground_truth/crack/001_mask.png",
                      "mvtec_ad/nut/test/crack/001.png", "mvtec_ad/nut/test/good/000.png"]
    assert manifest["file_count"] == 3 and (final_root / "final_manifest.json").is_file()


def test_final_export_refuses_a_target_inside_the_project(tmp_path):
    out = tmp_path / "split_v1.json"
    lock_split(_draft(tmp_path), out, decision_id="DEC-003", primary_category="nut")
    with pytest.raises(AppError) as info:
        export_final_test(load_locked_split(out), _raw(tmp_path), tmp_path / "final",
                          project_root=tmp_path)
    assert info.value.code is ErrorCode.SPLIT_VIOLATION
