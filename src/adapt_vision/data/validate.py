"""Yapısal ve görsel doğrulama, karantina (FR-02, needs §6.1).

Kritik bütünlük hataları karantinaya alınır. Görsel kalite yalnız ölçülür; kalite alarmı
tek başına silme/karantina nedeni değildir (needs §6.1). Ham dosyalar değiştirilmez.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from adapt_vision.domain.data import QualityIssue
from adapt_vision.domain.enums import Disposition, Severity
from adapt_vision.storage.hashing import content_id, sha256_file

CHECK_VERSION = "integrity_v1"
ALLOWED_MODES = frozenset({"RGB", "L"})
MEASUREMENT_COLUMNS = ["asset_id", "blur_laplacian_var", "brightness_mean", "clipped_fraction"]
_DECODE_ERRORS = (OSError, SyntaxError, ValueError)


@dataclass(frozen=True)
class ValidationResult:
    issues: tuple[QualityIssue, ...]
    measurements: pd.DataFrame

    @property
    def quarantined(self) -> frozenset[str]:
        return frozenset(i.asset_id for i in self.issues if i.severity is Severity.CRITICAL)

    @property
    def flagged(self) -> frozenset[str]:
        return frozenset(i.asset_id for i in self.issues if i.severity is Severity.WARNING)


def laplacian_variance(gray: np.ndarray) -> float:
    g = gray.astype(np.float64)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def _issue(asset_id: str, issue_type: str, severity: Severity) -> QualityIssue:
    critical = severity is Severity.CRITICAL
    return QualityIssue(
        id=content_id("qi", asset_id, CHECK_VERSION, issue_type),
        asset_id=asset_id,
        check_version=CHECK_VERSION,
        issue_type=issue_type,
        severity=severity,
        disposition=Disposition.QUARANTINED if critical else Disposition.FLAGGED,
    )


def _decode(path: Path) -> Image.Image:
    with Image.open(path) as img:
        img.verify()
    img = Image.open(path)
    img.load()
    return img


def _check_mask(raw_dir: Path, row, image_size: tuple[int, int]) -> list[tuple[str, Severity]]:
    if not isinstance(row.mask_uri, str):
        return [("mask_missing", Severity.WARNING)]
    path = raw_dir / row.mask_uri
    if not path.is_file():
        return [("mask_file_missing", Severity.CRITICAL)]
    found: list[tuple[str, Severity]] = []
    if sha256_file(path) != row.mask_sha256:
        found.append(("mask_hash_mismatch", Severity.CRITICAL))
    try:
        mask = _decode(path)
    except _DECODE_ERRORS:
        return [*found, ("mask_decode_error", Severity.CRITICAL)]
    with mask:
        if mask.size != image_size:
            found.append(("mask_dimension_mismatch", Severity.CRITICAL))
        values = np.unique(np.asarray(mask.convert("L")))
    if not set(values.tolist()) <= {0, 255}:
        found.append(("mask_not_binary", Severity.CRITICAL))
    elif values.tolist() == [0]:
        found.append(("mask_empty", Severity.WARNING))
    return found


def validate_index(raw_dir: Path, index: pd.DataFrame) -> ValidationResult:
    issues: list[QualityIssue] = []
    measurements: list[dict[str, object]] = []
    for row in index.itertuples(index=False):
        path = raw_dir / row.raw_uri
        if not path.is_file():
            issues.append(_issue(row.asset_id, "file_missing", Severity.CRITICAL))
            continue
        found: list[tuple[str, Severity]] = []
        if sha256_file(path) != row.sha256:
            found.append(("hash_mismatch", Severity.CRITICAL))
        try:
            img = _decode(path)
        except _DECODE_ERRORS:
            found.append(("decode_error", Severity.CRITICAL))
            issues.extend(_issue(row.asset_id, t, s) for t, s in found)
            continue
        with img:
            if not row.registered:
                found.append(("not_registered", Severity.CRITICAL))
            if img.mode not in ALLOWED_MODES:
                found.append(("unsupported_mode", Severity.CRITICAL))
            size = img.size
            gray = np.asarray(img.convert("L"))
        measurements.append({
            "asset_id": row.asset_id,
            "blur_laplacian_var": laplacian_variance(gray),
            "brightness_mean": float(gray.mean() / 255.0),
            "clipped_fraction": float(((gray <= 2) | (gray >= 253)).mean()),
        })
        if row.top_label == "anomaly":
            found.extend(_check_mask(raw_dir, row, size))
        issues.extend(_issue(row.asset_id, t, s) for t, s in found)
    return ValidationResult(tuple(issues), pd.DataFrame(measurements, columns=MEASUREMENT_COLUMNS))
