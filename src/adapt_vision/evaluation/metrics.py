"""Görüntü düzeyi metrikler (needs §13). Eşik yalnız geliştirme verisinde seçilir (§7.2)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

ArrayLike = Sequence[float] | np.ndarray


def validate_scores(labels: ArrayLike, scores: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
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
    y, s = validate_scores(labels, scores)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    if n_pos == 0 or n_neg == 0:
        raise ValueError("AUROC tek sınıfta tanımsız")
    ranks = pd.Series(s).rank(method="average").to_numpy()
    u = ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2
    return float(u / (n_pos * n_neg))


def confusion_at(labels: ArrayLike, scores: ArrayLike, threshold: float) -> dict[str, int]:
    y, s = validate_scores(labels, scores)
    pred = s >= threshold
    return {"tp": int((pred & (y == 1)).sum()), "fp": int((pred & (y == 0)).sum()),
            "tn": int((~pred & (y == 0)).sum()), "fn": int((~pred & (y == 1)).sum())}


def threshold_max_f1(labels: ArrayLike, scores: ArrayLike) -> float:
    """F1'i en büyükleyen en küçük skor eşiği (yalnız dev bölmeleri için)."""
    y, s = validate_scores(labels, scores)
    best_t, best_f1 = float(np.unique(s)[0]), -1.0
    for t in np.unique(s):
        c = confusion_at(y, s, float(t))
        denom = 2 * c["tp"] + c["fp"] + c["fn"]
        f1 = 2 * c["tp"] / denom if denom else 0.0
        if f1 > best_f1:
            best_t, best_f1 = float(t), f1
    return best_t


def average_precision(labels: ArrayLike, scores: ArrayLike) -> float:
    """AUPRC: adım fonksiyonlu ortalama kesinlik (eşit skorlar tek eşik sayılır)."""
    y, s = validate_scores(labels, scores)
    n_pos = int(y.sum())
    if n_pos == 0:
        raise ValueError("AUPRC pozitif örnek olmadan tanımsız")
    order = np.argsort(-s, kind="mergesort")
    y_sorted, s_sorted = y[order], s[order]
    last = np.r_[np.flatnonzero(np.diff(s_sorted)), len(s_sorted) - 1]
    tps = np.cumsum(y_sorted)[last]
    precision = tps / (last + 1)
    recall = tps / n_pos
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))


def threshold_metrics(labels: ArrayLike, scores: ArrayLike, threshold: float) -> dict[str, Any]:
    """Sabit eşikte precision/recall/F1/FPR; tanımsız oranlar None (needs §13)."""
    c = confusion_at(labels, scores, threshold)
    tp, fp, tn, fn = c["tp"], c["fp"], c["tn"], c["fn"]

    def ratio(num: int, den: int) -> float | None:
        return num / den if den else None

    return {**c, "precision": ratio(tp, tp + fp), "recall": ratio(tp, tp + fn),
            "f1": ratio(2 * tp, 2 * tp + fp + fn), "fpr": ratio(fp, fp + tn),
            "threshold": float(threshold)}
