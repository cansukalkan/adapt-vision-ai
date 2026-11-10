import pytest

from adapt_vision.data.mvtec_scan import (
    coverage_markdown,
    coverage_table,
    scan_mvtec,
    suggest_ontology,
)
from adapt_vision.domain.enums import DefectLabel


def test_scan_counts_images_defects_and_masks(mvtec_root):
    stats = {s.category: s for s in scan_mvtec(mvtec_root)}
    assert sorted(stats) == ["bottle", "metal_nut"]  # 'license' kategori değil
    bottle = stats["bottle"]
    assert (bottle.n_train_good, bottle.n_test_good, bottle.n_test_anomalous) == (3, 2, 3)
    defects = {d.name: d for d in bottle.defect_types}
    assert (defects["broken_large"].n_images, defects["broken_large"].n_masks) == (2, 2)
    assert (defects["crack"].n_images, defects["crack"].n_masks) == (1, 0)
    assert bottle.mask_coverage == pytest.approx(2 / 3)
    assert bottle.image_size == (20, 10)
    assert stats["metal_nut"].mask_coverage == pytest.approx(0.5)


def test_ontology_is_only_a_keyword_candidate():
    assert suggest_ontology("crack") is DefectLabel.CRACK
    assert suggest_ontology("Bent_Lead") is DefectLabel.DEFORMATION
    assert suggest_ontology("scratch_neck") is DefectLabel.SCRATCH
    assert suggest_ontology("color") is DefectLabel.UNKNOWN_ANOMALY  # korozyon varsayılmaz


def test_scan_rejects_root_without_categories(tmp_path):
    with pytest.raises(FileNotFoundError):
        scan_mvtec(tmp_path)


def test_coverage_table_and_markdown(mvtec_root):
    stats = scan_mvtec(mvtec_root)
    table = coverage_table(stats)
    assert list(table["category"]) == ["bottle", "metal_nut"]
    assert table.loc[0, "ontology_candidates"] == "crack"
    md = coverage_markdown(stats)
    assert md.splitlines()[0].startswith("| category |")
    assert "| bottle |" in md and "doğrulanmamış" in md
