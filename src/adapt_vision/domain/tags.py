"""Yetenek etiketleri ve görev dağıtım grafı (TAG, DEC-011 §8).

``configs/agents/capabilities.json``:
- ``roles``: rol → yetenek etiketleri;
- ``graphs``: zincir → adımlar. Her adım bir etiket ister (``requires``), önceki adımları
  (``after``) ve isteğe bağlı olup olmadığını (``optional``) söyler.

Dağıtım kuralı: bir adımı, istediği etiketi taşıyan **tek** rol alır. Etiketi taşıyan rol yoksa
ya da birden fazlaysa graf geçersizdir (``validate``). Vaka zinciri rol atamasını çalışırken
``allocation("case")`` ile buradan yapar.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from adapt_vision.config import PROJECT_ROOT

CAPABILITIES_PATH = PROJECT_ROOT / "configs" / "agents" / "capabilities.json"


@lru_cache(maxsize=4)
def load(path: Path = CAPABILITIES_PATH) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def holders(tag: str, data: dict[str, Any] | None = None) -> list[str]:
    data = data or load()
    return sorted(role for role, tags in data["roles"].items() if tag in tags)


def allocate(step: str, chain: str = "case", data: dict[str, Any] | None = None) -> str:
    data = data or load()
    node = next((n for n in data["graphs"][chain] if n["step"] == step), None)
    if node is None:
        raise KeyError(f"{chain}: grafta adım yok: {step}")
    found = holders(node["requires"], data)
    if len(found) != 1:
        raise ValueError(f"{chain}/{step}: '{node['requires']}' etiketini taşıyan rol sayısı "
                         f"{len(found)} (tam 1 olmalı): {found}")
    return found[0]


def allocation(chain: str = "case", data: dict[str, Any] | None = None) -> dict[str, str]:
    data = data or load()
    return {n["step"]: allocate(n["step"], chain, data) for n in data["graphs"][chain]}


def validate(data: dict[str, Any] | None = None,
             known_roles: set[str] | None = None) -> list[str]:
    """Grafın tutarlılığı. Dönüş: sorun listesi (boşsa geçerli)."""
    data = data or load()
    problems = []
    roles = set(data["roles"])
    if known_roles is not None:
        problems += [f"tanımsız rol: {r}" for r in sorted(roles - known_roles)]
        problems += [f"etiketsiz rol: {r}" for r in sorted(known_roles - roles)]
    problems += [f"etiketi boş rol: {r}" for r, tags in data["roles"].items() if not tags]
    for chain, nodes in data["graphs"].items():
        steps = [n["step"] for n in nodes]
        if len(steps) != len(set(steps)):
            problems.append(f"{chain}: tekrarlanan adım")
        seen: set[str] = set()
        for node in nodes:
            for previous in node.get("after", []):
                if previous not in seen:
                    problems.append(f"{chain}/{node['step']}: önceki adım '{previous}' daha önce "
                                    "tanımlı değil (graf döngüsüz ve sıralı olmalı)")
            seen.add(node["step"])
            count = len(holders(node["requires"], data))
            if count != 1:
                problems.append(f"{chain}/{node['step']}: '{node['requires']}' etiketini "
                                f"{count} rol taşıyor (tam 1 olmalı)")
    used = {n["requires"] for nodes in data["graphs"].values() for n in nodes}
    declared = {t for tags in data["roles"].values() for t in tags}
    problems += [f"hiçbir adımın istemediği etiket: {t}" for t in sorted(declared - used)]
    return problems


def graph_view(chain: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    data = data or load()
    nodes = [{**n, "role": allocate(n["step"], chain, data),
              "optional": bool(n.get("optional"))} for n in data["graphs"][chain]]
    edges = [{"from": p, "to": n["step"]} for n in data["graphs"][chain]
             for p in n.get("after", [])]
    return {"chain": chain, "nodes": nodes, "edges": edges}
