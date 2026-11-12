"""Bütçe defteri: rezerv ve uzlaştırma (needs §11.2, §11.4; DEC-003 §2, DEC-004 §3).

Her sınırlı kaynak k için `spent[k] + reserved[k] + aday[k] ≤ B[k]` sağlanmadan rezerv verilmez.
Sınırı olmayan kaynaklar yalnız kaydedilir. Gerçek maliyet rezervi aşabilir (ör. önbellekteki eski
ölçüm); aşım `spent` içinde görünür ve sonraki rezervleri engeller.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from dataclasses import dataclass

from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.domain.resources import BUDGET_KEYS

_EPS = 1e-9


@dataclass(frozen=True)
class Reservation:
    id: int
    cost: dict[str, float]


def _vector(cost: Mapping[str, float]) -> dict[str, float]:
    unknown = sorted(set(cost) - set(BUDGET_KEYS))
    if unknown:
        raise ValueError(f"bilinmeyen bütçe anahtarı: {unknown}")
    if any(v < 0 for v in cost.values()):
        raise ValueError("maliyet negatif olamaz")
    return {k: float(v) for k, v in cost.items()}


class BudgetLedger:
    def __init__(self, limits: Mapping[str, float]) -> None:
        if not limits or set(limits) - set(BUDGET_KEYS):
            raise ValueError(f"geçersiz bütçe: {dict(limits)}")
        if any(v <= 0 for v in limits.values()):
            raise ValueError("bütçe sınırları pozitif olmalı")
        self.limits = {k: float(v) for k, v in limits.items()}
        self.spent = dict.fromkeys(BUDGET_KEYS, 0.0)
        self._open: dict[int, Reservation] = {}
        self._ids = itertools.count(1)

    @property
    def reserved(self) -> dict[str, float]:
        total = dict.fromkeys(BUDGET_KEYS, 0.0)
        for r in self._open.values():
            for k, v in r.cost.items():
                total[k] += v
        return total

    def fits(self, cost: Mapping[str, float]) -> bool:
        reserved = self.reserved
        return all(self.spent[k] + reserved[k] + float(cost.get(k, 0.0)) <= limit + _EPS
                   for k, limit in self.limits.items())

    def reserve(self, cost: Mapping[str, float]) -> Reservation:
        clean = _vector(cost)
        if not self.fits(clean):
            raise AdaptError(ErrorCode.BUDGET_EXCEEDED, "rezerv bütçeyi aşar",
                             {"cost": clean, "spent": dict(self.spent), "limits": self.limits})
        r = Reservation(next(self._ids), clean)
        self._open[r.id] = r
        return r

    def settle(self, reservation: Reservation, actual: Mapping[str, float]) -> None:
        if self._open.pop(reservation.id, None) is None:
            raise ValueError(f"rezerv {reservation.id} açık değil")
        for k, v in _vector(actual).items():
            self.spent[k] += v

    def remaining(self) -> dict[str, float]:
        reserved = self.reserved
        return {k: limit - self.spent[k] - reserved[k] for k, limit in self.limits.items()}
