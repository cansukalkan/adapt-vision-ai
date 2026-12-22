"""Kötü niyetli / bozuk dosyalar, yapılandırılmış log ve istek sınırı."""

from __future__ import annotations

import json
import logging
from types import SimpleNamespace

from PIL import Image

from adapt_vision.agents.data_checks import check_asset
from adapt_vision.files import sha256_file
from adapt_vision.interfaces.guards import RateLimiter
from adapt_vision.logging_setup import JsonFormatter


def _asset(root, name, width=8, height=8):
    return SimpleNamespace(raw_uri=name, sha256=sha256_file(root / name), width=width,
                           height=height, category="bottle")


def test_text_file_with_image_extension_is_blocked(tmp_path):
    (tmp_path / "fake.png").write_text("<script>alert(1)</script>", encoding="utf-8")
    result = check_asset(tmp_path, _asset(tmp_path, "fake.png"))
    assert not result.ok and result.error_code == "QUALITY_BLOCKED"


def test_truncated_png_is_blocked(tmp_path):
    Image.new("RGB", (64, 64), (120, 30, 200)).save(tmp_path / "full.png")
    data = (tmp_path / "full.png").read_bytes()
    (tmp_path / "cut.png").write_bytes(data[: len(data) // 2])
    result = check_asset(tmp_path, _asset(tmp_path, "cut.png", 64, 64))
    assert not result.ok and result.error_code == "QUALITY_BLOCKED"


def test_decompression_bomb_is_blocked_without_decoding(tmp_path, monkeypatch):
    """Piksel sayısı sınırın çok üstündeyse görüntü açılmadan reddedilir (bellek saldırısı)."""
    Image.new("L", (300, 300)).save(tmp_path / "bomb.png")
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100 * 100)  # 300×300 > 2× sınır
    result = check_asset(tmp_path, _asset(tmp_path, "bomb.png", 300, 300))
    assert not result.ok and result.error_code == "QUALITY_BLOCKED"
    assert "güvenli sınır" in result.summary


def test_changed_file_is_caught_by_fingerprint(tmp_path):
    Image.new("RGB", (8, 8)).save(tmp_path / "a.png")
    asset = _asset(tmp_path, "a.png")
    Image.new("RGB", (8, 8), (255, 0, 0)).save(tmp_path / "a.png")  # sonradan değiştirildi
    result = check_asset(tmp_path, asset)
    assert not result.ok and result.error_code == "ARTIFACT_MISMATCH"


def test_json_log_line_carries_extra_fields():
    record = logging.LogRecord("adapt.api", logging.INFO, __file__, 1, "%s %s", ("GET", "/x"),
                               None)
    record.request_id = "abc"
    record.duration_ms = 1.5
    line = json.loads(JsonFormatter().format(record))
    assert line["msg"] == "GET /x" and line["level"] == "info"
    assert line["request_id"] == "abc" and line["duration_ms"] == 1.5
    assert line["logger"] == "adapt.api" and "ts" in line


def test_rate_limiter_blocks_after_limit_and_recovers():
    now = [0.0]
    limiter = RateLimiter(3, clock=lambda: now[0])
    assert [limiter.check("a") for _ in range(3)] == [None, None, None]
    assert limiter.check("a") is not None  # 4. istek aynı dakikada
    assert limiter.check("b") is None  # başka istemci etkilenmez
    now[0] = 61.0
    assert limiter.check("a") is None  # pencere geçti


def test_rate_limiter_zero_means_off():
    limiter = RateLimiter(0)
    assert all(limiter.check("a") is None for _ in range(1000))
