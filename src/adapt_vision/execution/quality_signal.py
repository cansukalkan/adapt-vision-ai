"""Göreli kalite sinyali (DEC-004 §1; needs §11.1 A eylemi `a_quality_profile`).

Hedef koşulun dev_search görüntüleri, aynı görüntülerin temiz hâliyle karşılaştırılır. Mutlak
(train → dev) drift kusur bileşimini de yakaladığı için politikalara verilmez (S3 bulgusu). Aynı
görüntüler iki kez kullanıldığından örnekler eşleştirilmiştir; KS burada yalnız tarama amaçlıdır.
"""

from __future__ import annotations

from collections.abc import Mapping

from adapt_vision.analysis.drift import DriftConfig, DriftReport, drift_summary
from adapt_vision.analysis.quality_profile import quality_table
from adapt_vision.data.bundle import BundleContents
from adapt_vision.data.corruptions import apply_corruption, dev_conditions
from adapt_vision.data.quality import QUALITY_FEATURES
from adapt_vision.domain.enums import Split
from adapt_vision.domain.policy import QualitySignal, SignalStatus, Target
from adapt_vision.vision.base import load_rgb


def combine(target: Target, reports: Mapping[str, DriftReport], n_images: int) -> QualitySignal:
    statuses: dict[str, SignalStatus] = {name: r.status for name, r in reports.items()}
    features = sorted({f for r in reports.values() for f in r.drifted_features})
    status: SignalStatus = "no_drift"
    if "drift" in statuses.values():
        status = "drift"
    elif "insufficient_samples" in statuses.values():
        status = "insufficient_samples"
    return QualitySignal(target=target, status=status, drifted_features=tuple(features),
                         per_condition=statuses, n_images=n_images)


def quality_signal(
    contents: BundleContents, *, category: str, target: Target, config: DriftConfig | None = None
) -> QualitySignal:
    idx = contents.index
    dev = idx[(idx.category == category) & (idx.split == Split.DEV_SEARCH.value)]
    dev = dev.sort_values("asset_id")
    if dev.empty:
        raise ValueError(f"{category}: dev_search boş")
    if target == "clean":
        return QualitySignal(target="clean", status="not_applicable", n_images=len(dev))
    images = [load_rgb(contents.root / u) for u in dev.raw_uri]
    clean = quality_table(zip(dev.asset_id, images, strict=True))
    reports = {}
    for spec in dev_conditions():
        if spec.kind.value != target:
            continue
        corrupted = quality_table(
            zip(dev.asset_id, (apply_corruption(im, spec) for im in images), strict=True))
        reports[spec.name] = drift_summary(clean, corrupted, QUALITY_FEATURES,
                                           config or DriftConfig())
    return combine(target, reports, len(dev))
