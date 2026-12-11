"""Eylem kataloğu ve seçiciler (DEC-004): B0 sabit, B1 rastgele, B6 kural.

Bir seçici yalnız **sırayı** belirler. Hangi adayın kabul edileceğine kampanya yürütücüsü,
önceden yazılmış kabul kapısıyla karar verir. Her seçici aynı kataloğa, aynı bütçeye ve aynı
başlangıç yapılandırmasına sahiptir; fark yalnız sıralama mantığıdır (needs §12.1).
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from statistics import mean
from typing import Any

from PIL import Image

from adapt_vision.agents.data_checks import measure_quality
from adapt_vision.config import PROJECT_ROOT
from adapt_vision.data.split_guard import SplitGuard
from adapt_vision.experiments.conditions import apply_condition

CATALOG_PATH = PROJECT_ROOT / "configs" / "actions" / "catalog_v1.json"
POLICIES = {
    "fixed": "B0 sabit sıra", "random": "B1 rastgele", "rule": "B6 kural",
    "fixed_data": "E1 yalnız veri", "fixed_model": "E2 yalnız model",
    "dbade": "B5 D-BADE", "dbade_noq": "D-BADE (kalite sinyalsiz)",
    "dbade_nocost": "D-BADE (maliyet terimsiz)",
}
PROTOCOL_FILE = PROJECT_ROOT / "configs" / "protocol" / "protocol_v1.json"


@dataclass(frozen=True)
class Action:
    action_id: str
    family: str
    label_tr: str
    changes: dict[str, Any]
    prior_cost_seconds: float


@dataclass(frozen=True)
class Catalog:
    catalog_id: str
    baseline: dict[str, Any]
    actions: tuple[Action, ...]
    conditions: dict[str, Any]
    guardrails: dict[str, float]
    budget: dict[str, float]
    rule_policy: dict[str, float]

    def action(self, action_id: str) -> Action:
        for action in self.actions:
            if action.action_id == action_id:
                return action
        raise KeyError(action_id)


def load_catalog(path: Path = CATALOG_PATH, protocol_file: Path = PROTOCOL_FILE) -> Catalog:
    data = json.loads(path.read_text(encoding="utf-8"))
    budget = dict(data["budget"])
    if protocol_file.is_file():  # nominal bütçe protokolden gelir (DEC-007); yoksa süre bütçesi
        protocol = json.loads(protocol_file.read_text(encoding="utf-8"))
        nominal = protocol.get("budget", {}).get("nominal_budget_seconds")
        if nominal:
            budget["nominal_seconds"] = float(nominal)
    data = {**data, "budget": budget}
    return Catalog(
        catalog_id=data["catalog_id"], baseline=data["baseline"],
        actions=tuple(Action(**a) for a in data["actions"]), conditions=data["conditions"],
        guardrails=data["guardrails"], budget=data["budget"], rule_policy=data["rule_policy"],
    )


def quality_signal(guard: SplitGuard, category: str, condition_spec: dict[str, Any] | None,
                   reference: dict[str, float], sample: int = 20, seed: int = 0) -> dict[str, Any]:
    """Veri Uzmanı'nın kalite sinyali: geliştirme görüntülerinin (koşul uygulanmış hâli)
    parlaklık ve keskinliği, temiz eğitim referansına oranla."""
    paths = guard.research_paths(category, ("dev_search",))
    chosen = random.Random(seed).sample(paths, min(sample, len(paths)))
    measured = []
    for path in chosen:
        with Image.open(path) as image:
            measured.append(measure_quality(apply_condition(image, condition_spec)))
    brightness = mean(m["mean_brightness"] for m in measured)
    sharpness = mean(m["laplacian_variance"] for m in measured)
    return {
        "images": len(measured),
        "brightness_ratio": round(brightness / reference["mean_brightness"], 4),
        "sharpness_ratio": round(sharpness / reference["laplacian_variance"], 4),
    }


def order_actions(policy: str, catalog: Catalog, seed: int,
                  signal: dict[str, Any] | None = None) -> tuple[list[str], list[str]]:
    """Dönüş: (aday sırası, sıralama gerekçeleri)."""
    ids = [a.action_id for a in catalog.actions]
    if policy == "fixed":
        return ids, ["Katalog sırası (B0)."]
    if policy in ("fixed_data", "fixed_model"):
        family = "data" if policy == "fixed_data" else "model"
        return ([a.action_id for a in catalog.actions if a.family == family],
                [f"Yalnız {'veri' if family == 'data' else 'model'} eylemleri, katalog sırası."])
    if policy.startswith("dbade"):
        return ids, ["Aday havuzu: bütün katalog. Sıra her adımda D-BADE skoruyla belirlenir."]
    if policy == "random":
        shuffled = ids[:]
        random.Random(seed).shuffle(shuffled)
        return shuffled, [f"random.Random({seed}) ile karıştırıldı (B1)."]
    if policy == "rule":
        if signal is None:
            raise ValueError("Kural seçicisi kalite sinyali ister.")
        rules = catalog.rule_policy
        first: list[str] = []
        reasons = []
        if signal["brightness_ratio"] < rules["dark_ratio"]:
            first += ["d_illum_norm", "d_bank_brightness_aug"]
            reasons.append(f"Parlaklık referansın {signal['brightness_ratio']:.2f} katı "
                           f"(< {rules['dark_ratio']}): önce aydınlatma eylemleri.")
        if signal["sharpness_ratio"] < rules["blur_ratio"]:
            first += ["d_resolution_320"]
            reasons.append(f"Keskinlik referansın {signal['sharpness_ratio']:.2f} katı "
                           f"(< {rules['blur_ratio']}): önce çözünürlük.")
        if not first:
            first = [a.action_id for a in catalog.actions if a.family == "model"]
            reasons.append("Kalite sinyali normal: önce model eylemleri.")
        rest = [i for i in ids if i not in first]
        return first + rest, reasons
    raise ValueError(f"Bilinmeyen seçici: {policy}")
