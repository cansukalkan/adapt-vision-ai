"""Ajan mesaj sözleşmesi ve kapıları (needs §10.2, DEC-005 Karar 3).

Her rol çıktısı bir ``AgentMessage`` olarak yazılır. İki kapı vardır:

- **Şema Kapısı:** Mesaj şemaya uymazsa bir kez düzeltme denenir: bilinen eksikler
  güvenli varsayılanlarla doldurulur ve bilinmeyen alanlar atılır. Yine uymazsa mesaj
  ``fallback`` sayılır; yürütme kural tabanlı varsayılanla sürer.
- **İzin Kapısı:** ``proposed_action``, rolün ``configs/agents/permissions.json``
  listesinde değilse reddedilir ve yürütülmez (``PERMISSION_DENIED``).

Yürütme kararı serbest metinden değil şemalı alanlardan üretilir.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from adapt_vision.config import PROJECT_ROOT

MESSAGE_SCHEMA_VERSION = "1.1"  # 1.1: imza alanı (DEC-011 §7)
PERMISSIONS_PATH = PROJECT_ROOT / "configs" / "agents" / "permissions.json"


class AgentMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: str = Field(min_length=8, max_length=64)
    trace_id: str = Field(min_length=1, max_length=64)
    case_id: str | None = None
    experiment_id: str | None = None
    role: str = Field(min_length=1, max_length=64)
    schema_version: str = MESSAGE_SCHEMA_VERSION
    evidence_ids: list[str] = Field(default_factory=list)
    tool_result_ids: list[str] = Field(default_factory=list)
    hypotheses: list[str] = Field(default_factory=list)
    proposed_action: str = "none"
    uncertainties: list[str] = Field(default_factory=list)
    cost_estimate: dict[str, float] = Field(default_factory=dict)
    note: str | None = Field(default=None, max_length=2000)  # serbest metin: yalnız açıklama
    # Göndericinin Ed25519 imzası: {"alg", "key_id", "value"} (domain/security.py)
    signature: dict[str, str] | None = None


@lru_cache(maxsize=1)
def load_permissions(path: Path = PERMISSIONS_PATH) -> dict[str, tuple[str, ...]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {role: tuple(actions) for role, actions in data["permissions"].items()}


@dataclass
class GateResult:
    gate: str                 # accepted | corrected | rejected | fallback
    message: AgentMessage | None
    notes: list[str] = field(default_factory=list)

    @property
    def executable(self) -> bool:
        return self.gate in ("accepted", "corrected")


def new_message_id() -> str:
    return f"msg_{uuid.uuid4().hex[:12]}"


def _correct(raw: dict[str, Any]) -> dict[str, Any]:
    """Tek düzeltme denemesi: bilinmeyen alanları at, eksik kimlikleri ve listeleri doldur."""
    allowed = set(AgentMessage.model_fields)
    fixed = {k: v for k, v in raw.items() if k in allowed}
    if not fixed.get("message_id"):
        fixed["message_id"] = new_message_id()
    for key in ("evidence_ids", "tool_result_ids", "hypotheses", "uncertainties"):
        value = fixed.get(key)
        if value is None:
            fixed[key] = []
        elif isinstance(value, str):
            fixed[key] = [value]
    if not isinstance(fixed.get("cost_estimate", {}), dict):
        fixed["cost_estimate"] = {}
    return fixed


def schema_gate(raw: dict[str, Any]) -> GateResult:
    try:
        return GateResult("accepted", AgentMessage.model_validate(raw))
    except ValidationError as first:
        notes = [f"şema hatası: {e['loc'][0] if e['loc'] else '?'} — {e['msg']}"
                 for e in first.errors()]
    try:
        message = AgentMessage.model_validate(_correct(raw))
        return GateResult("corrected", message, notes + ["bir düzeltme denemesiyle geçti"])
    except ValidationError as second:
        notes += [f"düzeltme sonrası: {e['loc'][0] if e['loc'] else '?'} — {e['msg']}"
                  for e in second.errors()]
        return GateResult("fallback", None, notes + ["kural tabanlı varsayılana dönüldü"])


def signed_schema_gate(raw: dict[str, Any], keystore) -> tuple[GateResult, str]:
    """Önce imza (mesaj gönderildiği haliyle), sonra şema. İmza geçmezse mesaj reddedilir ve
    düzeltme denenmez: düzeltme imzalı içeriği değiştirirdi (DEC-011 §7)."""
    check = keystore.verify(raw)
    if not check.ok:
        return GateResult("rejected", None, [f"imza kapısı: {check.note}"]), check.note
    gate = schema_gate(raw)
    return GateResult(gate.gate, gate.message, [check.note, *gate.notes]), check.note


def permission_gate(message: AgentMessage,
                    permissions: dict[str, tuple[str, ...]] | None = None) -> GateResult:
    allowed = (permissions or load_permissions()).get(message.role)
    if allowed is None:
        return GateResult("rejected", message, [f"{message.role}: izin listesinde rol yok"])
    if message.proposed_action not in allowed:
        return GateResult("rejected", message, [
            f"{message.role} '{message.proposed_action}' eylemini öneremez "
            f"(izinli: {', '.join(allowed)})"])
    return GateResult("accepted", message)
