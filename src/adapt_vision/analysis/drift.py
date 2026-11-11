"""Etiketsiz drift özeti (needs §6.1 'İzleme', §6.2 'Drift').

Referans pencere train'dir. Özellik başına iki örneklemli KS testi ve standartlaştırılmış ortalama
farkı hesaplanır; p-değerleri Holm ile düzeltilir (çoklu test). Asgari örnek sayısı altında drift
bayrağı verilmez. Drift bir olaydır: yeniden eğitim veya fiziksel arıza kararı değildir ve etiketli
performans düşüşünden ayrı raporlanır.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
import pandas as pd
from pydantic import Field
from scipy import stats

from adapt_vision.domain.base import DomainModel

DRIFT_VERSION = "drift_v1"
DriftStatus = Literal["drift", "no_drift", "insufficient_samples"]


class DriftConfig(DomainModel):
    alpha: float = Field(default=0.01, gt=0, lt=1)
    min_effect: float = Field(default=0.5, ge=0)
    min_samples: int = Field(default=20, ge=2)


@dataclass(frozen=True)
class DriftReport:
    status: DriftStatus
    n_reference: int
    n_target: int
    features: pd.DataFrame

    @property
    def drifted_features(self) -> list[str]:
        return [str(f) for f in self.features.loc[self.features.drifted, "feature"]]

    def as_dict(self) -> dict[str, Any]:
        return {"version": DRIFT_VERSION, "status": self.status, "n_reference": self.n_reference,
                "n_target": self.n_target, "drifted_features": self.drifted_features}


def holm(pvalues: Sequence[float]) -> np.ndarray:
    p = np.asarray(pvalues, dtype=np.float64)
    order = np.argsort(p)
    m = p.size
    adjusted = np.maximum.accumulate((m - np.arange(m)) * p[order])
    out = np.empty(m)
    out[order] = np.minimum(adjusted, 1.0)
    return out


def drift_summary(
    reference: pd.DataFrame,
    target: pd.DataFrame,
    features: Sequence[str],
    config: DriftConfig | None = None,
) -> DriftReport:
    config = config or DriftConfig()
    missing = [f for f in features if f not in reference.columns or f not in target.columns]
    if not features or missing:
        raise ValueError(f"drift için bilinen özellikler gerekli; eksik: {missing}")
    rows = []
    for feature in features:
        r = reference[feature].to_numpy(dtype=np.float64)
        t = target[feature].to_numpy(dtype=np.float64)
        ks = stats.ks_2samp(r, t)
        std = r.std(ddof=1) if r.size > 1 else 0.0
        rows.append({"feature": feature, "ks_stat": float(ks.statistic),
                     "p_value": float(ks.pvalue),
                     "effect": float(abs(t.mean() - r.mean()) / (std + 1e-12)),
                     "ref_mean": float(r.mean()), "target_mean": float(t.mean())})
    table = pd.DataFrame(rows)
    table["p_holm"] = holm(table.p_value)
    enough = len(reference) >= config.min_samples and len(target) >= config.min_samples
    table["drifted"] = enough & (table.p_holm < config.alpha) & (table.effect >= config.min_effect)
    if not enough:
        status: DriftStatus = "insufficient_samples"
    else:
        status = "drift" if bool(table.drifted.any()) else "no_drift"
    return DriftReport(status, len(reference), len(target), table)


def pca_features(
    reference: np.ndarray, target: np.ndarray, *, k: int = 8, prefix: str = "emb_pc"
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sabit encoder embedding'lerini referansın ilk k temel bileşenine izdüşürür."""
    if reference.ndim != 2 or target.ndim != 2 or reference.shape[1] != target.shape[1]:
        raise ValueError("referans ve hedef aynı boyutlu (N, D) matrisler olmalı")
    mean = reference.mean(axis=0)
    _, _, vt = np.linalg.svd(reference - mean, full_matrices=False)
    k = min(k, vt.shape[0])
    columns = [f"{prefix}{i + 1}" for i in range(k)]

    def project(x: np.ndarray) -> pd.DataFrame:
        return pd.DataFrame((x - mean) @ vt[:k].T, columns=columns)

    return project(reference), project(target)
