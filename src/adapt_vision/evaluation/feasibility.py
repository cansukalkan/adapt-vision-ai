"""Deney matrisi fizibilitesi (needs §12.2, §22 S3 çıkış kapısı).

Pilot maliyetinden önbelleksiz (naive) GPU-saat üst tahmini ve politika koşusu başına bütçe
uyumu hesaplanır. Ortak cache yöntemler arasında eşit uygulanır; bütçeden düşülen sanal
maliyeti değiştirmez (needs §11.4). Bu yüzden bütçe uyumu cache'siz maliyetle sınanır.
Deney maliyeti = bir `run_experiment` (fit + tüm dev koşullarında değerlendirme).
"""

from __future__ import annotations

import math

import pandas as pd
from pydantic import Field

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.vision import ModelFamily


class MatrixSpec(DomainModel):
    categories: int = Field(default=3, ge=1)
    seeds: int = Field(default=3, ge=1)
    target_conditions: int = Field(default=4, ge=1)  # temiz + 3 bozulma türü
    policies: int = Field(default=10, ge=1)  # E0–E4 + B1, B2, B3, B4, B6 (E3≡B0, E4≡B5)
    fits_per_run: int = Field(default=8, ge=1)
    families: tuple[ModelFamily, ...] = ("patchcore", "efficientad")
    gpu_budget_seconds_per_run: float = Field(default=7200.0, gt=0)
    safety: float = Field(default=1.5, ge=1)


def _experiment_upper(pilot: pd.DataFrame, family: str, safety: float) -> float:
    rows = pilot[(pilot.family == family) & ~pilot.action_id.str.startswith("ead_steps_")]
    if rows.empty:
        raise ValueError(f"pilot tablosunda {family} satırı yok")
    cost = rows.gpu_seconds.where(rows.gpu_seconds > 0, rows.wall_seconds)
    return float(cost.max()) * safety


def estimate_matrix(pilot: pd.DataFrame, spec: MatrixSpec) -> pd.DataFrame:
    runs = spec.policies * spec.target_conditions * spec.seeds
    rows = []
    for family in spec.families:
        upper = _experiment_upper(pilot, family, spec.safety)
        run_upper = spec.fits_per_run * spec.categories * upper
        rows.append({
            "family": family, "experiment_upper_s": upper, "run_upper_gpu_h": run_upper / 3600,
            "budget_gpu_h": spec.gpu_budget_seconds_per_run / 3600,
            "within_budget": run_upper <= spec.gpu_budget_seconds_per_run,
            "max_fits_within_budget": math.floor(
                spec.gpu_budget_seconds_per_run / (spec.categories * upper)),
            "runs": runs, "naive_total_gpu_h": runs * run_upper / 3600,
        })
    return pd.DataFrame(rows)
