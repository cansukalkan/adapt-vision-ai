"""Kalite profili (needs §6.1 'Profil', §11.1 durum bileşeni `quality_profile`)."""

from __future__ import annotations

from collections.abc import Iterable, Sequence

import numpy as np
import pandas as pd

from adapt_vision.data.quality import QUALITY_FEATURES, image_quality

PROFILE_VERSION = "quality_profile_v1"
PROFILE_COLUMNS = ["feature", "n", "mean", "std", "p05", "p50", "p95"]


def quality_table(items: Iterable[tuple[str, np.ndarray]]) -> pd.DataFrame:
    rows = [{"asset_id": asset_id, **image_quality(img)} for asset_id, img in items]
    return pd.DataFrame(rows, columns=["asset_id", *QUALITY_FEATURES])


def _q05(values: pd.Series) -> float:
    return float(values.quantile(0.05))


def _q95(values: pd.Series) -> float:
    return float(values.quantile(0.95))


def quality_profile(table: pd.DataFrame, group_cols: Sequence[str] = ()) -> pd.DataFrame:
    id_vars = [c for c in table.columns if c not in QUALITY_FEATURES]
    long = table.melt(id_vars=id_vars, value_vars=list(QUALITY_FEATURES), var_name="feature")
    out = long.groupby([*group_cols, "feature"], sort=True)["value"].agg(
        n="size", mean="mean", std="std", p05=_q05, p50="median", p95=_q95
    ).reset_index()
    return out[[*group_cols, *PROFILE_COLUMNS]]
