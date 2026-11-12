"""Karar izi ve deney konsolu için salt okur yükleyiciler (needs §18, FR-11; PB-29).

Ekranlar yalnız kayıtlı çıktıları okur; deney başlatmaz, veri değiştirmez. Vaka dizini `case.json`
dosyasıyla, politika koşusu `result.json` dosyasıyla tanınır.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from adapt_vision.storage.events import EventLog

DECISION_COLUMNS = ["role", "agent_id", "activated", "reason", "llm_call_id", "decided_at"]


@dataclass(frozen=True)
class CaseView:
    case: dict[str, Any]
    decisions: pd.DataFrame
    events: pd.DataFrame
    state: dict[str, Any]


def find_cases(root: Path) -> list[Path]:
    return sorted(p.parent for p in root.rglob("case.json"))


def load_case(path: Path) -> CaseView:
    case = json.loads((path / "case.json").read_text(encoding="utf-8"))
    rows = [json.loads(line) for line in
            (path / "decisions.jsonl").read_text(encoding="utf-8").splitlines() if line]
    decisions = pd.DataFrame(rows).reindex(columns=DECISION_COLUMNS)
    events = pd.DataFrame([{"occurred_at": e.occurred_at, "event_type": e.event_type,
                            "entity_id": e.entity_id, **e.attributes}
                           for e in EventLog(path / "trace.jsonl").read_all()])
    state = json.loads((path / "case_state.json").read_text(encoding="utf-8"))["state"]
    return CaseView(case, decisions, events, state)


def find_policy_runs(root: Path) -> pd.DataFrame:
    rows = []
    for path in sorted(root.rglob("result.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if "stop_reason" not in r or "spec" not in r:
            continue
        spec = r["spec"]
        rows.append({"path": str(path), "policy": spec["policy_id"], "category": spec["category"],
                     "target": spec["target"], "seed": spec["seed"], "n_fits": r["n_fits"],
                     "stop_reason": r["stop_reason"], "initial_q": r["initial_q"],
                     "incumbent_q": r["incumbent_q"],
                     "gpu_seconds": r["spent"].get("gpu_seconds", 0.0)})
    return pd.DataFrame(rows, columns=["path", "policy", "category", "target", "seed", "n_fits",
                                       "stop_reason", "initial_q", "incumbent_q", "gpu_seconds"])


def policy_steps(path: str | Path) -> pd.DataFrame:
    r = json.loads(Path(path).read_text(encoding="utf-8"))
    return pd.DataFrame([{"step": s["step"], "kind": s["kind"],
                          "actions": ", ".join(s["action_ids"]), "status": s["status"],
                          "q_target": s["q_target"], "incumbent_q": s["incumbent_q"],
                          "cache_hit": s["cache_hit"], "rationale": s["rationale"]}
                         for s in r["steps"]])
