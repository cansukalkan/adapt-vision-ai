"""Hedef skoru Q ve kabul kapısı (DEC-004 §2–3; needs §11.4).

Kazanım incumbent'a, koruma ölçütleri (temiz AUROC, AUPRO) E0'a göre ölçülür; böylece adım adım
birikmiş kayma önlenir. Karşılaştırmalar 1e-9 kayan nokta payıyla yapılır.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.domain.policy import Target, Tolerances

EPS = 1e-9


def target_conditions(target: Target) -> tuple[str, ...]:
    if target == "clean":
        return ("clean",)
    return tuple(c.name for c in dev_conditions() if c.kind.value == target)


@dataclass(frozen=True)
class Outcome:
    q: float | None
    clean_auroc: float | None
    aupro: float | None

    @property
    def valid(self) -> bool:
        return self.q is not None and self.clean_auroc is not None


def outcome(metrics: Mapping[str, Any], target: Target) -> Outcome:
    if metrics.get("status") != "ok":
        return Outcome(None, None, None)
    results = metrics.get("results", {})
    values = [results.get(name, {}).get("image_auroc") for name in target_conditions(target)]
    q = None if any(v is None for v in values) else sum(values) / len(values)
    clean = results.get("clean", {})
    return Outcome(q, clean.get("image_auroc"), clean.get("aupro"))


def accepts(candidate: Outcome, *, incumbent_q: float, initial: Outcome, tol: Tolerances) -> bool:
    if not candidate.valid or not initial.valid:
        return False
    if candidate.q - incumbent_q < tol.min_gain - EPS:
        return False
    if candidate.clean_auroc < initial.clean_auroc - tol.clean_regression - EPS:
        return False
    if initial.aupro is not None and (
            candidate.aupro is None or candidate.aupro < initial.aupro - tol.aupro_drop - EPS):
        return False
    return True
