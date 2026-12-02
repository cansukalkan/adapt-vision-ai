import math
import shutil
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageFilter

from adapt_vision.agents.data_checks import check_asset
from adapt_vision.agents.validator import validate_result
from adapt_vision.config import PROJECT_ROOT
from adapt_vision.files import sha256_file

FIXTURE = "demo/fixtures/mvtec_ad/tile/tile_train_good_219.png"


def _asset(root: Path, rel: str) -> SimpleNamespace:
    with Image.open(root / rel) as image:
        width, height = image.size
    # Ürün bilgisi: vaka zincirinin bulanıklık kuralı (v2) ürün başına kalibre edilir (PB-48).
    return SimpleNamespace(raw_uri=rel, sha256=sha256_file(root / rel), width=width, height=height,
                           category="tile")


def test_intact_fixture_passes_without_flags():
    result = check_asset(PROJECT_ROOT, _asset(PROJECT_ROOT, FIXTURE))
    assert result.ok and result.flags == []
    assert result.output["sha256_verified"] is True


def test_changed_file_is_an_artifact_mismatch(tmp_path):
    rel = "img.png"
    shutil.copyfile(PROJECT_ROOT / FIXTURE, tmp_path / rel)
    asset = _asset(tmp_path, rel)
    Image.new("RGB", (asset.width, asset.height), "white").save(tmp_path / rel)
    result = check_asset(tmp_path, asset)
    assert not result.ok and result.error_code == "ARTIFACT_MISMATCH"


def test_corrupt_file_blocks_the_chain(tmp_path):
    rel = "bozuk.png"
    (tmp_path / rel).write_bytes(b"bu bir png degil")
    asset = SimpleNamespace(raw_uri=rel, sha256=sha256_file(tmp_path / rel), width=1, height=1)
    result = check_asset(tmp_path, asset)
    assert not result.ok and result.error_code == "QUALITY_BLOCKED"


def test_blurred_image_is_flagged_but_not_blocked(tmp_path):
    rel = "bulanik.png"
    with Image.open(PROJECT_ROOT / FIXTURE) as image:
        image.filter(ImageFilter.GaussianBlur(6)).save(tmp_path / rel)
    result = check_asset(tmp_path, _asset(tmp_path, rel))
    assert result.ok and "blur_warning" in result.flags
    assert "bulanıklık" in result.summary


def test_missing_file_is_reported(tmp_path):
    asset = SimpleNamespace(raw_uri="yok.png", sha256="a" * 64, width=1, height=1)
    assert check_asset(tmp_path, asset).error_code == "ARTIFACT_MISMATCH"


def _analysis(tmp_path, **extra):
    for name in ("h.png", "o.png"):
        (tmp_path / name).write_bytes(b"x")
    return {"score": 1.5, "normal_reference_max": 1.0, "heatmap_uri": "h.png",
            "overlay_uri": "o.png", **extra}


def test_validator_accepts_a_clean_result_and_adds_limit_notes(tmp_path):
    result = validate_result(tmp_path, _analysis(tmp_path))
    assert result.ok
    assert result.output["reference_position"] == "above"
    assert any("olasılığı değildir" in n for n in result.output["notes"])


def test_validator_rejects_nan_score_and_unsupported_claims(tmp_path):
    nan = validate_result(tmp_path, _analysis(tmp_path, score=math.nan))
    claim = validate_result(tmp_path, _analysis(tmp_path, defect_label="crack"))
    assert not nan.ok and not claim.ok
    assert claim.error_code == "INVALID_SCHEMA"
    assert "defect_label" in claim.summary


def test_validator_rejects_missing_heatmap(tmp_path):
    analysis = _analysis(tmp_path)
    (tmp_path / "h.png").unlink()
    assert not validate_result(tmp_path, analysis).ok
