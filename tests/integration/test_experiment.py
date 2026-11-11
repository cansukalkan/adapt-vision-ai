import json

import pandas as pd
import pytest

from adapt_vision.data.corruptions import dev_conditions, heldout_conditions
from adapt_vision.data.preprocess import PreprocessConfig
from adapt_vision.domain.errors import SplitViolation
from adapt_vision.execution.catalog import ExperimentConfig
from adapt_vision.execution.experiment import image_files, run_experiment, run_or_resume
from adapt_vision.vision.classic import ClassicAdapter
from tests.fixtures.synthetic import write_rgb

CLASSIC = ExperimentConfig(family="classic", model={"image_size": 32})
PATCHCORE = ExperimentConfig(family="patchcore", model={
    "backbone": "resnet18", "pre_trained": False, "image_size": 32, "coreset_ratio": 0.5,
    "batch_size": 4, "device": "cpu"})


def test_classic_run_covers_clean_and_dev_conditions(contents, tmp_path):
    """needs §12.2/§13: temiz + dev bozulma koşulları, maliyet, kalite ve drift kaydı."""
    out = tmp_path / "run"
    conds = dev_conditions()[:2]
    m = run_experiment(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out,
                       conditions=conds, n_bootstrap=200)
    assert m["status"] == "ok" and m["split_used"] == "dev_search" and m["n_train"] == 3
    assert set(m["results"]) == {"clean", *(c.name for c in conds)}
    assert set(m["robustness_delta_auroc"]) == {c.name for c in conds}
    assert m["resources"]["device"] == "cpu" and m["resources"]["wall_seconds"] > 0
    assert set(m["drift"]["clean"]) == {"quality", "embedding"}
    assert m["drift"]["clean"]["embedding"] is None
    assert "pixel_auroc" not in m["results"]["clean"]  # klasik referans lokalize etmez
    saved = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert saved["run_id"] == m["run_id"] and saved["config_key"] == CLASSIC.key()
    runs = (out / "transform_runs.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(runs) == 2 * m["n_dev"]
    preds = pd.read_parquet(out / "conditions" / conds[0].name / "predictions.parquet")
    dev_confirm = set(contents.index[contents.index.split == "dev_confirm"].asset_id)
    assert dev_confirm.isdisjoint(preds.asset_id)  # needs §12.4
    profile = pd.read_csv(out / "quality_profile.csv")
    assert {"train_reference", "clean", conds[0].name} <= set(profile.condition)


def test_heldout_condition_is_rejected_before_any_work(contents, tmp_path):
    with pytest.raises(SplitViolation):
        run_experiment(contents, category="bottle", config=CLASSIC, seed=0,
                       out_dir=tmp_path / "x", conditions=heldout_conditions()[:1])
    assert not (tmp_path / "x").exists()
    with pytest.raises(ValueError, match="benzersiz"):
        run_experiment(contents, category="bottle", config=CLASSIC, seed=0,
                       out_dir=tmp_path / "y", conditions=(dev_conditions()[0],) * 2)


def test_failed_run_is_recorded_with_its_cost(contents, tmp_path, monkeypatch):
    """needs §11.4: başarısız koşu da gerçek maliyetiyle kaydedilir."""
    def boom(self, images):
        raise RuntimeError("fit çöktü")

    monkeypatch.setattr(ClassicAdapter, "fit", boom)
    out = tmp_path / "fail"
    with pytest.raises(RuntimeError):
        run_experiment(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out)
    saved = json.loads((out / "metrics.json").read_text(encoding="utf-8"))
    assert saved["status"] == "failed" and saved["resources"]["failed"] is True
    assert "fit çöktü" in saved["error"]


def test_augmentation_only_grows_train_set(contents, tmp_path):
    cfg = ExperimentConfig(family="classic", model={"image_size": 32},
                           preprocess=PreprocessConfig(augmentation="photometric"))
    m = run_experiment(contents, category="bottle", config=cfg, seed=0, out_dir=tmp_path / "a",
                       n_bootstrap=100)
    idx = contents.index
    n_dev = len(idx[(idx.category == "bottle") & (idx.split == "dev_search")])
    assert m["n_fit_images"] == 2 * m["n_train"] and m["n_dev"] == n_dev


def test_run_or_resume_skips_completed_runs(contents, tmp_path, monkeypatch):
    out = tmp_path / "resume"
    first = run_or_resume(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out,
                          n_bootstrap=100)
    import adapt_vision.execution.experiment as exp

    monkeypatch.setattr(exp, "run_experiment", lambda *a, **k: pytest.fail("yeniden koştu"))
    again = run_or_resume(contents, category="bottle", config=CLASSIC, seed=0, out_dir=out,
                          n_bootstrap=100)
    assert again["run_id"] == first["run_id"]


def test_patchcore_run_reports_localization_and_threshold_transfer(contents, tmp_path):
    """needs §7.2/§13: eşik temiz dev_search'te seçilir; pixel-AUROC ve AUPRO raporlanır."""
    pytest.importorskip("anomalib")
    from adapt_vision.vision.embedding import ImageEmbedder

    out = tmp_path / "pc"
    cond = dev_conditions()[2]
    m = run_experiment(contents, category="bottle", config=PATCHCORE, seed=0, out_dir=out,
                       conditions=(cond,), n_bootstrap=100,
                       embedder=ImageEmbedder(pre_trained=False, image_size=32, device="cpu"))
    clean = m["results"]["clean"]
    assert 0.0 <= clean["pixel_auroc"] <= 1.0 and 0.0 <= clean["aupro"] <= 1.0
    assert clean["n_pixel_images"] == 2  # 3 dev görüntüsünden maskesiz kusurlu olan dışarıda
    assert m["results"][cond.name]["at_threshold"]["threshold"] == m["threshold"]
    assert m["drift"]["clean"]["embedding"]["status"] in {"insufficient_samples", "no_drift",
                                                          "drift"}
    assert any((out / "maps").iterdir())


def test_image_files_lists_images_case_insensitively(tmp_path):
    write_rgb(tmp_path / "a" / "x.JPEG")
    write_rgb(tmp_path / "b.png")
    (tmp_path / "note.txt").write_text("x", encoding="utf-8")
    assert [p.name for p in image_files(tmp_path)] == ["x.JPEG", "b.png"]
