"""Görüntü düzeyi metrikler (needs §13). Eşik yalnız geliştirme verisinde seçilir (§7.2)."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd

ArrayLike = Sequence[float] | np.ndarray


def _validate(labels: ArrayLike, scores: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    y = np.asarray(labels)
    s = np.asarray(scores, dtype=float)
    if y.shape != s.shape or y.ndim != 1:
        raise ValueError("labels ve scores aynı uzunlukta tek boyutlu olmalı")
    if not set(np.unique(y).tolist()) <= {0, 1}:
        raise ValueError("labels yalnız 0/1 içermeli")
    if not np.isfinite(s).all():
        raise ValueError("scores sonlu olmalı")
    return y.astype(int), s


def image_auroc(labels: ArrayLike, scores: ArrayLike) -> float:
    """Mann–Whitney U ile AUROC; eşit skorlar yarım sayılır."""
    y, s = _validate(labels, scores)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    if n_pos == 0 or n_neg == 0:
        raise ValueError("AUROC tek sınıfta tanımsız")
    ranks = pd.Series(s).rank(method="average").to_numpy()
    u = ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2
    return float(u / (n_pos * n_neg))


def confusion_at(labels: ArrayLike, scores: ArrayLike, threshold: float) -> dict[str, int]:
    y, s = _validate(labels, scores)
    pred = s >= threshold
    return {"tp": int((pred & (y == 1)).sum()), "fp": int((pred & (y == 0)).sum()),
            "tn": int((~pred & (y == 0)).sum()), "fn": int((~pred & (y == 1)).sum())}


def threshold_max_f1(labels: ArrayLike, scores: ArrayLike) -> float:
    """F1'i en büyükleyen en küçük skor eşiği (yalnız dev bölmeleri için)."""
    y, s = _validate(labels, scores)
    best_t, best_f1 = float(np.unique(s)[0]), -1.0
    for t in np.unique(s):
        c = confusion_at(y, s, float(t))
        denom = 2 * c["tp"] + c["fp"] + c["fn"]
        f1 = 2 * c["tp"] / denom if denom else 0.0
        if f1 > best_f1:
            best_t, best_f1 = float(t), f1
    return best_t
