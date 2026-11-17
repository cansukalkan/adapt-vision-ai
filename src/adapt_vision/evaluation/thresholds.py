"""Eşik ve eşikli metrikler (DEC-010 §4).

AUROC eşik gerektirmez; "doğruluk" ise bir eşik ister: skoru eşikten büyük olan görüntü
"kusurlu" denir. Eşik, raporlandığı bölmede değil, ÖNCEDEN başka bir bölmede seçilir.

- ``youden_threshold``: dengeli doğruluğu (duyarlılık + özgüllük) / 2 en yüksek yapan skor.
- ``normal_max_threshold``: kusurlu örnek görmeden, ayrılmış normal görüntülerin en yüksek skoru.

Dikkat: kusur oranı yüksekse (MVTec geliştirme bölmelerinde ~%80) her şeye "kusurlu" demek
yüksek düz doğruluk verir. Bu yüzden dengeli doğruluk her zaman düz doğrulukla birlikte verilir.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np


def threshold_metrics(labels: Sequence[int], scores: Sequence[float],
                      threshold: float) -> dict[str, Any]:
    y = np.asarray(labels, dtype=int)
    predicted = (np.asarray(scores, dtype=float) > threshold).astype(int)
    tp = int(((predicted == 1) & (y == 1)).sum())
    tn = int(((predicted == 0) & (y == 0)).sum())
    fp = int(((predicted == 1) & (y == 0)).sum())
    fn = int(((predicted == 0) & (y == 1)).sum())

    def ratio(a: int, b: int) -> float | None:
        return a / b if b else None

    recall = ratio(tp, tp + fn)        # duyarlılık: kusurluların ne kadarı yakalandı
    specificity = ratio(tn, tn + fp)   # özgüllük: sağlamların ne kadarı sağlam dendi
    precision = ratio(tp, tp + fp)     # kesinlik: "kusurlu" denenlerin ne kadarı gerçekten kusurlu
    f1 = (2 * precision * recall / (precision + recall)
          if precision is not None and recall is not None and (precision + recall) > 0 else None)
    balanced = ((recall + specificity) / 2
                if recall is not None and specificity is not None else None)
    return {
        "threshold": float(threshold), "n": int(len(y)),
        "accuracy": ratio(tp + tn, len(y)), "balanced_accuracy": balanced,
        "precision": precision, "recall": recall, "specificity": specificity, "f1": f1,
        "confusion": {"tp": tp, "fn": fn, "fp": fp, "tn": tn},
        "always_defect_accuracy": ratio(int(y.sum()), len(y)),  # "hep kusurlu" taban çizgisi
    }


def youden_threshold(labels: Sequence[int], scores: Sequence[float]) -> float:
    """Dengeli doğruluğu en yüksek yapan eşik; eşitlikte en küçük eşik (DEC-010 §4)."""
    y = np.asarray(labels, dtype=int)
    s = np.asarray(scores, dtype=float)
    if y.min() == y.max():
        raise ValueError("Eşik seçmek için iki sınıf da gerekir.")
    # Aday eşikler: ardışık farklı skorların orta noktaları + en küçük skorun hemen altı.
    unique = np.unique(s)
    candidates = np.concatenate([[unique[0] - 1e-9], (unique[:-1] + unique[1:]) / 2])
    best, best_value = float(candidates[0]), -1.0
    for t in candidates:
        value = threshold_metrics(y, s, float(t))["balanced_accuracy"]
        if value > best_value + 1e-12:
            best, best_value = float(t), value
    return best


def normal_max_threshold(normal_scores: Sequence[float]) -> float:
    if len(normal_scores) == 0:
        raise ValueError("Normal referans skoru yok.")
    return float(np.max(normal_scores))


def bootstrap_balanced_accuracy_ci(labels: Sequence[int], scores: Sequence[float],
                                   threshold: float, resamples: int = 2000,
                                   seed: int = 20261117, level: float = 0.95) -> dict[str, Any]:
    """Sabit eşikte dengeli doğruluk için katmanlı bootstrap güven aralığı."""
    y = np.asarray(labels, dtype=int)
    predicted = np.asarray(scores, dtype=float) > threshold
    pos, neg = predicted[y == 1], predicted[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return {"low": None, "high": None, "undefined_reason": "tek sınıf"}
    rng = np.random.default_rng(seed)
    values = np.empty(resamples)
    for i in range(resamples):
        recall = rng.choice(pos, len(pos), replace=True).mean()
        specificity = 1 - rng.choice(neg, len(neg), replace=True).mean()
        values[i] = (recall + specificity) / 2
    alpha = (1 - level) / 2
    return {"low": float(np.quantile(values, alpha)), "high": float(np.quantile(values, 1 - alpha)),
            "resamples": resamples, "level": level, "undefined_reason": None}
