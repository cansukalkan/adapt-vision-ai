"""D-BADE: Data-Aware Budgeted Adaptive Diagnostic Experimentation (needs §11, DEC-007).

Her adımda, denenmemiş ve bütçeye sığan adaylar arasından skoru en yüksek olanı seçer::

    cost_fraction(a) = nominal_maliyet(a) / nominal_bütçe
    score(a)         = [mu(a) + beta * sigma(a)] / [epsilon + cost_fraction(a)]

- ``mu0``, ``sigma0``: pilot kategorilerden (ana kategori hariç) ölçülmüş ön bilgi; Veri
  Uzmanı'nın kalite sinyalinden türetilen **kovaya** (karanlık / bulanık / normal) göre.
- Kampanya içi güncelleme: aynı ailedeki denenmiş adayların "gözlenen − beklenen" farkının
  ortalaması, ``w`` ağırlığıyla aynı ailenin kalan adaylarına eklenir.
- **Dur** geçerli bir karardır: en iyimser kazanım eşiğin altındaysa bütçe tüketilmez.

Bu bir sezgiseldir; optimal politika veya nedensel teşhis iddiası yoktur. LLM kullanılmaz.
Her kararın bütün adayları kapsayan skor tablosu döndürülür (karar izi).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Any

DBADE_VERSION = "dbade-v1"
BUCKETS = ("karanlık", "bulanık", "normal")
POOLED = "hepsi"


@dataclass(frozen=True)
class DbadeParams:
    beta: float = 0.5
    epsilon: float = 0.05
    family_update_weight: float = 0.5
    sigma_floor: float = 0.005
    stop_optimistic_gain_below: float = 0.005
    dark_brightness_ratio_below: float = 0.7
    blurry_sharpness_ratio_below: float = 0.5

    @classmethod
    def from_protocol(cls, data: dict[str, Any]) -> DbadeParams:
        buckets = data.get("buckets", {})
        return cls(beta=data["beta"], epsilon=data["epsilon"],
                   family_update_weight=data["family_update_weight"],
                   sigma_floor=data["sigma_floor"],
                   stop_optimistic_gain_below=data["stop_optimistic_gain_below"],
                   dark_brightness_ratio_below=buckets.get("dark_brightness_ratio_below", 0.7),
                   blurry_sharpness_ratio_below=buckets.get("blurry_sharpness_ratio_below", 0.5))


def bucket_of(signal: dict[str, Any] | None, params: DbadeParams) -> str:
    """Kalite sinyalinden kova. Karanlık görüntü keskinliği de düşürdüğü için önce o sınanır."""
    if signal is None:
        return POOLED
    if signal["brightness_ratio"] < params.dark_brightness_ratio_below:
        return "karanlık"
    if signal["sharpness_ratio"] < params.blurry_sharpness_ratio_below:
        return "bulanık"
    return "normal"


@dataclass(frozen=True)
class Priors:
    """``table[kova][eylem] = {"mu": …, "sigma": …, "n": …}``; "hepsi" kovası kovasız ortalama."""

    table: dict[str, dict[str, dict[str, float]]]
    source: dict[str, Any]

    @classmethod
    def load(cls, path: Path) -> Priors:
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(data["table"], data.get("source", {}))

    def get(self, bucket: str, action_id: str) -> tuple[float, float]:
        row = self.table.get(bucket, {}).get(action_id) or self.table[POOLED][action_id]
        return float(row["mu"]), float(row["sigma"])


def build_priors(observations: list[dict[str, Any]], sigma_floor: float) -> dict[str, Any]:
    """Pilot ölçümlerinden prior tablosu.

    ``observations``: {"category", "bucket", "action_id", "delta"} listesi. ``mu`` ortalama,
    ``sigma`` örneklem standart sapması (tek gözlemde veya çok küçükse ``sigma_floor``).
    """
    def stats(values: list[float]) -> dict[str, float]:
        mu = mean(values)
        sigma = (sum((v - mu) ** 2 for v in values) / (len(values) - 1)) ** 0.5 \
            if len(values) > 1 else 0.0
        return {"mu": round(mu, 5), "sigma": round(max(sigma, sigma_floor), 5),
                "n": len(values)}

    table: dict[str, dict[str, dict[str, float]]] = {}
    actions = sorted({o["action_id"] for o in observations})
    for bucket in (*BUCKETS, POOLED):
        rows = {}
        for action in actions:
            values = [o["delta"] for o in observations if o["action_id"] == action
                      and (bucket == POOLED or o["bucket"] == bucket)]
            if values:
                rows[action] = stats(values)
        if rows:
            table[bucket] = rows
    return table


@dataclass
class Decision:
    action_id: str | None          # None = dur
    reason: str
    table: list[dict[str, Any]]    # bütün adayların skor satırları (karar izi)
    bucket: str | None = None
    selector: str = DBADE_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {"selector": self.selector, "chosen": self.action_id, "reason": self.reason,
                "bucket": self.bucket, "table": self.table}


def choose(candidates: list[dict[str, Any]], history: list[dict[str, Any]], priors: Priors,
           params: DbadeParams, bucket: str, nominal_budget: float, spent_nominal: float,
           use_cost: bool = True) -> Decision:
    """Bir sonraki adayı seçer.

    ``candidates``: {"action_id", "family", "nominal_seconds", "label"} (denenmemişler).
    ``history``: {"action_id", "family", "delta"} (bu kampanyada ölçülmüş adaylar).
    """
    residuals: dict[str, list[float]] = {}
    for done in history:
        if done.get("delta") is None:
            continue
        expected, _ = priors.get(bucket, done["action_id"])
        residuals.setdefault(done["family"], []).append(done["delta"] - expected)
    shift = {family: params.family_update_weight * mean(values)
             for family, values in residuals.items()}

    remaining = max(nominal_budget - spent_nominal, 0.0)
    rows = []
    for candidate in candidates:
        mu0, sigma = priors.get(bucket, candidate["action_id"])
        mu = mu0 + shift.get(candidate["family"], 0.0)
        cost = float(candidate["nominal_seconds"])
        fraction = cost / max(nominal_budget, 1e-9)
        optimistic = mu + params.beta * sigma
        score = optimistic / (params.epsilon + fraction) if use_cost else optimistic
        rows.append({"action_id": candidate["action_id"], "label": candidate.get("label"),
                     "family": candidate["family"], "mu0": round(mu0, 5),
                     "family_shift": round(shift.get(candidate["family"], 0.0), 5),
                     "mu": round(mu, 5), "sigma": round(sigma, 5),
                     "optimistic_gain": round(optimistic, 5),
                     "nominal_seconds": round(cost, 3), "cost_fraction": round(fraction, 4),
                     "score": round(score, 5), "affordable": cost <= remaining + 1e-9})
    rows.sort(key=lambda r: -r["score"])  # kararlı sıralama: eşitlikte katalog sırası
    affordable = [r for r in rows if r["affordable"]]
    if not affordable:
        for row in rows:
            row["verdict"] = "bütçeye sığmıyor"
        return Decision(None, f"Bütçeye sığan aday kalmadı (kalan {remaining:.1f} sn).", rows,
                        bucket)
    best = affordable[0]
    for row in rows:
        if not row["affordable"]:
            row["verdict"] = "bütçeye sığmıyor"
        elif row is best:
            row["verdict"] = "seçildi"
        else:
            row["verdict"] = f"skoru daha düşük ({row['score']:.4f} < {best['score']:.4f})"
    if max(r["optimistic_gain"] for r in affordable) < params.stop_optimistic_gain_below:
        best["verdict"] = "en iyi aday; ama iyimser kazanım eşiğin altında"
        return Decision(None, "Dur: umut veren aday yok (en yüksek iyimser kazanım "
                        f"{max(r['optimistic_gain'] for r in affordable):+.4f} < "
                        f"{params.stop_optimistic_gain_below}). Bütçe tüketilmedi.", rows, bucket)
    reason = (f"{best['label'] or best['action_id']}: beklenen kazanım {best['mu']:+.4f} "
              f"(± {best['sigma']:.4f}), nominal maliyet {best['nominal_seconds']:.1f} sn "
              f"(bütçenin %{best['cost_fraction'] * 100:.0f}'i), skor {best['score']:.4f}.")
    return Decision(best["action_id"], reason, rows, bucket)
