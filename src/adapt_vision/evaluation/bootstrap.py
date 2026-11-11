"""Grup düzeyi bootstrap güven aralıkları (needs §13).

Tekrar grupları (DEC-002) bağımsız örnek değildir: kareler değil gruplar yeniden örneklenir.
Tek sınıflı yeniden örneklemler atlanır ve sayısı raporlanır. Çok az grup varsa aralık zayıftır
ve bu raporda açıkça yazılır.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from adapt_vision.evaluation.metrics import ArrayLike, validate_scores

Metric = Callable[[np.ndarray, np.ndarray], float]
BOOTSTRAP_VERSION = "group_bootstrap_v1"


@dataclass(frozen=True)
class BootstrapCI:
    estimate: float
    low: float
    high: float
    confidence: float
    n_groups: int
    n_resamples: int
    n_skipped: int

    def as_dict(self) -> dict[str, float | int | str]:
        return {"method": BOOTSTRAP_VERSION, "estimate": self.estimate, "low": self.low,
                "high": self.high, "confidence": self.confidence, "n_groups": self.n_groups,
                "n_resamples": self.n_resamples, "n_skipped": self.n_skipped}


@dataclass(frozen=True)
class _Part:
    y: np.ndarray
    s: np.ndarray
    members: list[np.ndarray]


def _part(labels: ArrayLike, scores: ArrayLike, groups: Sequence[str]) -> _Part:
    y, s = validate_scores(labels, scores)
    g = np.asarray(groups)
    if g.shape != y.shape:
        raise ValueError("groups, labels ile aynı uzunlukta olmalı")
    _, inverse = np.unique(g, return_inverse=True)
    members = [np.flatnonzero(inverse == i) for i in range(int(inverse.max()) + 1)]
    return _Part(y, s, members)


def macro_group_bootstrap(
    parts: Sequence[tuple[ArrayLike, ArrayLike, Sequence[str]]],
    metric: Metric,
    *,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 0,
) -> BootstrapCI:
    """Her parça (kategori) kendi grupları içinde örneklenir; metrik parçalarda ortalanır."""
    if not parts:
        raise ValueError("en az bir parça gerekli")
    if not 0.0 < confidence < 1.0:
        raise ValueError("confidence (0, 1) aralığında olmalı")
    if n_resamples < 1:
        raise ValueError("n_resamples en az 1 olmalı")
    prepared = [_part(*p) for p in parts]
    estimate = float(np.mean([metric(p.y, p.s) for p in prepared]))
    rng = np.random.default_rng(seed)
    stats: list[float] = []
    skipped = 0
    for _ in range(n_resamples):
        values = []
        for p in prepared:
            pick = rng.integers(0, len(p.members), len(p.members))
            idx = np.concatenate([p.members[i] for i in pick])
            if p.y[idx].min() == p.y[idx].max():
                break
            values.append(metric(p.y[idx], p.s[idx]))
        else:
            stats.append(float(np.mean(values)))
            continue
        skipped += 1
    if not stats:
        raise ValueError("tüm yeniden örneklemler tek sınıflı; aralık hesaplanamaz")
    alpha = (1.0 - confidence) / 2.0
    low, high = np.quantile(stats, [alpha, 1.0 - alpha])
    return BootstrapCI(estimate, float(low), float(high), confidence,
                       sum(len(p.members) for p in prepared), n_resamples, skipped)


def group_bootstrap(
    labels: ArrayLike,
    scores: ArrayLike,
    groups: Sequence[str],
    metric: Metric,
    *,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 0,
) -> BootstrapCI:
    return macro_group_bootstrap([(labels, scores, groups)], metric, n_resamples=n_resamples,
                                 confidence=confidence, seed=seed)
