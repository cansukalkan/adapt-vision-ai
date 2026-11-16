"""Final değerlendirme modülü — tamamen SENTETİK bir final alanıyla (gerçek final test açılmaz)."""

import json

import numpy as np
import pytest
from PIL import Image

from adapt_vision.domain.errors import AppError
from adapt_vision.evaluation import final as fe
from adapt_vision.files import sha256_file
from adapt_vision.storage.db import session_scope
from adapt_vision.storage.models import FinalRun
from adapt_vision.vision.encoder import Letterbox

CONDITIONS = {"clean": {"transform": None},
              "blur_s1": {"transform": {"kind": "blur", "sigma": 2.0}}}


class QuadrantEncoder:
    """Sahte encoder: 2×2 bölgenin ortalama parlaklığı = 4 patch, 1 özellik."""

    version = "quadrant-test-v1"

    def extract(self, image):
        a = np.asarray(image.convert("L").resize((8, 8)), dtype=np.float32) / 255.0
        quads = [a[:4, :4], a[:4, 4:], a[4:, :4], a[4:, 4:]]
        return (np.array([[q.mean()] for q in quads], dtype=np.float32),
                Letterbox(side=8, left=0, top=0, width=8, height=8))


def _image(path, level, square=False):
    rng = np.random.default_rng(abs(hash(path.name)) % 1000)
    array = np.clip(rng.normal(level, 3, (64, 64)), 0, 255).astype(np.uint8)
    if square:
        array[:32, :32] = 250
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(array).convert("RGB").save(path)


@pytest.fixture
def synthetic(tmp_path):
    raw, final = tmp_path / "raw", tmp_path / "final"
    train = []
    for i in range(12):
        p = raw / "widget/train/good" / f"{i:03d}.png"
        _image(p, 100)
        train.append(p)
    entries = []
    for i in range(4):
        rel = f"widget/test/good/{i:03d}.png"
        _image(final / "mvtec_ad" / rel, 100)
        entries.append((rel, {"is_anomaly": False, "defect_type": "good"}))
    for i in range(4):
        rel = f"widget/test/crack/{i:03d}.png"
        _image(final / "mvtec_ad" / rel, 100, square=True)
        mask = np.zeros((64, 64), dtype=np.uint8)
        mask[:32, :32] = 255
        mask_path = final / "mvtec_ad" / f"widget/ground_truth/crack/{i:03d}_mask.png"
        mask_path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray(mask).save(mask_path)
        entries.append((rel, {"is_anomaly": True, "defect_type": "crack"}))
    files = [{"path": p.relative_to(final / "mvtec_ad").as_posix(), "sha256": sha256_file(p)}
             for p in sorted((final / "mvtec_ad").rglob("*.png"))]
    manifest = {"files": files}
    scorer = fe.FinalScorer(final, lambda c: entries, lambda c: train, CONDITIONS,
                            tmp_path / "project_cache", lambda m, c: QuadrantEncoder())
    return {"final": final, "manifest": manifest, "scorer": scorer, "tmp": tmp_path}


PROTOCOL = {"protocol_id": "p", "category": "widget", "policies": ["fixed", "dbade"],
            "conditions": ["clean"], "seeds": [11],
            "frozen": {"content_sha256": "c" * 64, "split_sha256": "s" * 64}}
BASE = {"feature_layer": 9, "input_size": 224, "max_patches": 5000, "k": 1,
        "data_transform": None, "bank_augment": None}


def _campaigns():
    return [{"id": f"camp_{p}", "protocol_id": "p", "status": "completed", "policy": p,
             "condition": "clean", "seed": 11, "incumbent_config": BASE}
            for p in ("fixed", "dbade")]


def _package(tmp_path):
    package = fe.build_package({**PROTOCOL}, _campaigns(), BASE, "m" * 64, ("widget",))
    return fe.freeze_package(package, tmp_path / "final_v1.json")


def test_package_lists_everything_before_the_final_is_opened_and_is_tamper_evident(tmp_path):
    package = _package(tmp_path)
    kinds = [i["kind"] for i in package["items"]]
    assert kinds == ["baseline", "campaign", "campaign", "inspection", "inspection"]
    assert fe.load_frozen_package(tmp_path / "final_v1.json")["status"] == "frozen"
    with pytest.raises(AppError, match="zaten dondurulmuş"):
        fe.freeze_package(package, tmp_path / "final_v1.json")
    data = json.loads((tmp_path / "final_v1.json").read_text(encoding="utf-8"))
    data["items"] = data["items"][:-1]  # sonuca bakıp madde çıkarmak
    (tmp_path / "final_v1.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(AppError, match="değişmiş"):
        fe.load_frozen_package(tmp_path / "final_v1.json")


def test_incomplete_matrix_cannot_be_packaged():
    with pytest.raises(AppError, match="Matris eksik"):
        fe.build_package(PROTOCOL, _campaigns()[:1], BASE, "m" * 64, ("widget",))


def test_final_files_are_verified_against_the_manifest(synthetic):
    assert fe.verify_final_files(synthetic["final"], synthetic["manifest"], {"widget"}) == 12
    victim = synthetic["final"] / "mvtec_ad/widget/test/good/000.png"
    victim.write_bytes(victim.read_bytes() + b"x")
    with pytest.raises(AppError, match="uyuşmuyor"):
        fe.verify_final_files(synthetic["final"], synthetic["manifest"], {"widget"})


def test_scorer_measures_image_and_pixel_auroc_and_keeps_final_features_outside(synthetic):
    item = {"item_id": "inspection|mobilenet|widget", "kind": "inspection", "model": "mobilenet",
            "category": "widget", "condition": "clean", "seed": 0, "config": BASE,
            "pixel": True}
    result = synthetic["scorer"].evaluate(item)
    assert result["auroc"] == 1.0 and result["n"] == 8 and result["n_anomalous"] == 4
    assert result["pixel"]["pixel_auroc"] > 0.9
    project_features = list((synthetic["tmp"] / "project_cache").rglob("*.npy"))
    final_features = list((synthetic["final"] / "cache").rglob("*.npy"))
    assert len(final_features) == 8  # final görüntüleri yalnız final alanında
    assert len(project_features) == 12  # proje önbelleğinde yalnız train görüntüleri


def test_run_once_records_results_and_refuses_a_second_run(synthetic, session_factory):
    package = _package(synthetic["tmp"])
    report = fe.run_once(session_factory, package, synthetic["scorer"])
    assert len(report["items"]) == 5
    with session_scope(session_factory) as session:
        row = session.query(FinalRun).one()
        assert row.status == "completed" and row.package_sha256 == package["frozen"][
            "content_sha256"]
    with pytest.raises(AppError, match="zaten çalıştırıldı"):
        fe.run_once(session_factory, package, synthetic["scorer"])
    analysis = fe.analyze_final(package, report["items"], {"camp_dbade": {"gain": 0.0}})
    assert analysis["confirmatory"][0]["role"] == "ana"
    assert {c["policy"] for c in analysis["cells"]} == {"fixed", "dbade"}
    assert len(analysis["inspection"]) == 2


def test_final_report_renders_all_sections(synthetic, session_factory):
    from adapt_vision.evaluation.final_report import render_final

    package = _package(synthetic["tmp"])
    report = fe.run_once(session_factory, package, synthetic["scorer"])
    analysis = fe.analyze_final(package, report["items"], {})
    protocol = {**PROTOCOL, "frozen": {**PROTOCOL["frozen"]}}
    text = render_final(analysis, package, protocol)
    assert "## 1. Muayene modeli" in text and "| ana |" in text and "Sınırlar" in text
