"""Alt grup FP/FN profili (needs §7.3). Az örnekli gruplar sayılarıyla raporlanır."""

from __future__ import annotations

import pandas as pd

PROFILE_COLUMNS = ["category", "source_label", "n", "n_positive", "fp", "fn", "fp_rate", "fn_rate"]


def error_profile(pred: pd.DataFrame, threshold: float) -> pd.DataFrame:
    positive = pred["label"] == 1
    predicted = pred["score"] >= threshold
    df = pred.assign(positive=positive, fp=predicted & ~positive, fn=~predicted & positive)
    out = df.groupby(["category", "source_label"], sort=True).agg(
        n=("label", "size"), n_positive=("positive", "sum"), fp=("fp", "sum"), fn=("fn", "sum")
    ).reset_index()
    n_negative = out.n - out.n_positive
    out["fp_rate"] = out.fp / n_negative.where(n_negative > 0)
    out["fn_rate"] = out.fn / out.n_positive.where(out.n_positive > 0)
    return out.astype({"n": int, "n_positive": int, "fp": int, "fn": int})[PROFILE_COLUMNS]
