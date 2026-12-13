"""Vaka galerisi (sızıntısız seçim), proje özeti ve torch'suz API (PB-49)."""

import json
import subprocess
import sys
from pathlib import Path

from adapt_vision.data.fixtures import select_gallery, top_up_gallery
from adapt_vision.data.mvtec import MvtecRecord
from adapt_vision.interfaces.routes_project import project_summary
from adapt_vision.office.layout import load_layout

ROOT = Path(__file__).resolve().parents[2]


def _rec(path: str) -> MvtecRecord:
    category, split, defect = path.split("/")[:3]
    anomaly = defect != "good"
    mask = path.replace(f"test/{defect}", f"ground_truth/{defect}") if anomaly else None
    return MvtecRecord(path, category, split, defect, mask, anomaly)  # type: ignore[arg-type]


def _world():
    paths = [f"nut/train/good/{i:03}.png" for i in range(4)]
    paths += [f"nut/test/{d}/{i:03}.png" for d in ("good", "crack", "bent") for i in range(6)]
    records = [_rec(p) for p in paths]
    parts = ("dev_search", "dev_confirm", "final_test")
    split = {r.image_path: {"split": "train" if r.official_split == "train" else parts[i % 3]}
             for i, r in enumerate(records)}
    return records, split


def test_gallery_takes_only_dev_search_test_images_and_every_defect():
    records, split = _world()
    chosen = select_gallery(records, split, ("nut",), seed=3)
    assert chosen, "galeri boş olmamalı"
    assert all(split[r.image_path]["split"] == "dev_search" for r in chosen)
    assert all(r.official_split == "test" for r in chosen)  # train (banka) hiç girmez
    assert {r.defect_type for r in chosen if r.is_anomaly} == {"crack", "bent"}
    assert sum(1 for r in chosen if not r.is_anomaly) == 2


def test_gallery_is_deterministic_and_respects_exclusions():
    records, split = _world()
    first = select_gallery(records, split, ("nut",), seed=3)
    assert first == select_gallery(records, split, ("nut",), seed=3)
    excluded = {r.image_path for r in first}
    again = select_gallery(records, split, ("nut",), seed=3, exclude=excluded)
    assert not excluded & {r.image_path for r in again}


def test_top_up_only_adds_dev_search_images_and_prefers_new_defect_types():
    records, split = _world()
    base = select_gallery(records, split, ("nut",), seed=3, good_per_category=1,
                          defect_types_per_category=1)
    added = top_up_gallery(records, split, ("nut",), seed=4, already=base,
                           good_target=2, anomalous_target=3)
    assert not {r.image_path for r in base} & {r.image_path for r in added}  # yalnız ekler
    assert all(split[r.image_path]["split"] == "dev_search" for r in added)
    final = base + added
    assert sum(not r.is_anomaly for r in final) == 2
    # dev_search'te kusur başına 2 görüntü var: 3 kusurlu hedefinde iki tür de temsil edilir
    assert {r.defect_type for r in final if r.is_anomaly} == {"crack", "bent"}
    assert added == top_up_gallery(records, split, ("nut",), seed=4, already=base,
                                   good_target=2, anomalous_target=3)  # deterministik


def test_committed_gallery_is_balanced_across_all_15_products():
    gallery = json.loads((ROOT / "demo" / "gallery" / "gallery.json").read_text(encoding="utf-8"))
    from collections import Counter
    counts = Counter(f["source_path"].split("/")[0] for f in gallery["fixtures"])
    assert len(counts) == 15 and min(counts.values()) >= 6 and max(counts.values()) <= 9


def test_committed_gallery_never_touches_final_test_or_fixtures():
    gallery = json.loads((ROOT / "demo" / "gallery" / "gallery.json").read_text(encoding="utf-8"))
    split = json.loads((ROOT / "manifests" / "split_v1.json").read_text(encoding="utf-8"))
    by_path = {a["image_path"]: a["split"] for a in split["assignments"]}
    fixtures_file = ROOT / "demo" / "fixtures" / "fixtures.json"
    fixtures = json.loads(fixtures_file.read_text(encoding="utf-8"))
    fixture_sources = {f["source_path"] for f in fixtures["fixtures"]}
    assert gallery["split_sha256"] == split["assignments_sha256"]
    for entry in gallery["fixtures"]:
        assert by_path[entry["source_path"]] == "dev_search", entry["source_path"]
        assert entry["source_path"] not in fixture_sources


def test_project_summary_reads_real_files():
    summary = project_summary(ROOT, load_layout())
    assert summary["agents"]["total"] == 28  # DEC-019 §4
    assert len(summary["agents"]["departments"]) == 5
    assert summary["split"]["available"] and summary["split"]["total_images"] > 0
    assert summary["gallery"]["total"] >= 30
    assert summary["final"]["available"]
    main = next(c for c in summary["final"]["comparisons"] if c["role"] == "ana")
    assert round(main["mean_difference"], 3) == -0.039
    assert [d["id"] for d in summary["decisions"]][:2] == ["DEC-001", "DEC-002"]
    assert all(not d["title"].startswith(("—", "-", ":")) for d in summary["decisions"])


def test_project_summary_survives_missing_files(tmp_path):
    summary = project_summary(tmp_path, None)
    assert summary["split"] == {"available": False}
    assert summary["final"] == {"available": False}
    assert summary["agents"] == {"available": False}
    assert summary["gallery"]["available"] is False
    assert summary["decisions"] == []
    assert summary["metrics_extended"] == {"available": False}


def test_extended_metrics_match_the_final_records():
    """Genişletilmiş final metrikleri kayıtlı skorlardan gelir; karışıklık matrisleri final
    çalışmalarının kendi kayıtlarıyla birebir aynı olmalıdır (final yeniden açılmaz)."""
    import json

    view = project_summary(ROOT, load_layout())["metrics_extended"]
    assert view["available"] and len(view["final_image"]) == 15
    records = {}
    for name in ("final_v3_raw", "final_v4_raw", "final_v5_raw"):
        raw = json.loads((ROOT / "docs" / "results" / f"{name}.json").read_text(encoding="utf-8"))
        records.update({i["category"]: i for i in raw["items"] if i["model"] == "pc256"})
    for row in view["final_image"]:
        stored = records[row["category"]]["at_youden"]
        assert row["at_frozen_threshold"]["confusion"] == stored["confusion"]
        assert abs(row["at_frozen_threshold"]["f1"] - stored["f1"]) < 1e-9
        assert row["f1_max"]["f1_max"] >= row["at_frozen_threshold"]["f1"] - 1e-9
        caught = sum(d["caught"] for d in row["by_defect"].values())
        assert caught == row["at_frozen_threshold"]["confusion"]["tp"]  # kusur türleri TP'yi verir


def test_api_import_does_not_load_torch():
    """API imajı torch'suz kurulur; API tarafı torch'u hiç yüklememeli (PB-49)."""
    code = ("import sys; from adapt_vision.interfaces.api import create_app; "
            "import adapt_vision.interfaces.routes_project, adapt_vision.interfaces.mcp_server, "
            "adapt_vision.agents.judge, adapt_vision.domain.contracts, "
            "adapt_vision.evidence.cache, adapt_vision.interfaces.routes_a2a; "
            "adapt_vision.domain.contracts.generate(); "
            "print('torch' in sys.modules or 'torchvision' in sys.modules)")
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                            check=True, cwd=ROOT)
    assert result.stdout.strip() == "False"
