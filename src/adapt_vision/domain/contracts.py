"""Veri sözleşmeleri (DEC-011 §6): ajan ve API şemalarının JSON Schema dışa aktarımı.

Her sözleşme bir Pydantic modelinden üretilir ve ``contracts/<ad>.schema.json`` dosyasına yazılır.
``contracts/index.json`` her sözleşmenin sürümünü ve şema özetini tutar.

Kural (``check``): koddan üretilen şema, dosyadaki şemayla aynı olmalıdır. Şema değiştiyse sürüm
artırılmalı ve ``adapt contracts export`` çalıştırılmalıdır. Aynı sürümle farklı şema reddedilir.
Böylece bir ajanın ya da istemcinin beklediği yapı fark edilmeden değişemez.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from adapt_vision.config import PROJECT_ROOT

CONTRACTS_DIR = PROJECT_ROOT / "contracts"


def registry() -> dict[str, tuple[type[BaseModel], str, str]]:
    """ad → (model, sürüm, açıklama)."""
    from adapt_vision.agents.judge import JudgeReport
    from adapt_vision.domain.a2a import A2ATask, AgentCard
    from adapt_vision.domain.messages import MESSAGE_SCHEMA_VERSION, AgentMessage
    from adapt_vision.domain.schemas import AnalysisOut, CaseOut, EventOut, Health

    return {
        "agent_message": (AgentMessage, MESSAGE_SCHEMA_VERSION,
                          "Ajanlar arası mesaj (imzalı, DEC-005 / DEC-011 §7)"),
        "agent_card": (AgentCard, "1.0", "A2A ajan kartı (DEC-011 §2)"),
        "a2a_task": (A2ATask, "1.0", "A2A görevi ve yaşam döngüsü (DEC-011 §2)"),
        "judge_report": (JudgeReport, "1.0", "Hakem DoD raporu (DEC-011 §10)"),
        "case": (CaseOut, "1.4",
                 "API: vaka ayrıntısı (Hakem, ek kanıt, yönlendirme ve açıklama alanı ile)"),
        "analysis": (AnalysisOut, "1.1", "API: görsel analiz sonucu (karar eşiği ile, DEC-010)"),
        "event": (EventOut, "1.0", "API: ofis olayı (SSE / WebSocket)"),
        "health": (Health, "1.0", "API: sağlık durumu"),
    }


def _schema(name: str, model: type[BaseModel], version: str, description: str) -> dict[str, Any]:
    schema = model.model_json_schema()
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "$id": f"adapt-vision/{name}/{version}", "x-version": version,
            "description": description, **{k: v for k, v in schema.items()
                                            if k not in ("description",)}}


def _digest(schema: dict[str, Any]) -> str:
    body = {k: v for k, v in schema.items() if k not in ("$id", "x-version")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def generate() -> dict[str, dict[str, Any]]:
    return {name: _schema(name, *spec) for name, spec in registry().items()}


def export(directory: Path = CONTRACTS_DIR) -> dict[str, Any]:
    directory.mkdir(parents=True, exist_ok=True)
    index = {"schema_version": "1.0", "contracts": {}}
    for name, schema in generate().items():
        (directory / f"{name}.schema.json").write_text(
            json.dumps(schema, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        index["contracts"][name] = {"version": schema["x-version"], "sha256": _digest(schema),
                                    "file": f"{name}.schema.json"}
    (directory / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1) + "\n",
                                          encoding="utf-8")
    return index


def check(directory: Path = CONTRACTS_DIR) -> list[str]:
    """Koddaki şemalar dışa aktarılmış sözleşmelerle aynı mı? Dönüş: sorun listesi."""
    index_file = directory / "index.json"
    if not index_file.is_file():
        return ["contracts/index.json yok: 'adapt contracts export' çalıştırın"]
    index = json.loads(index_file.read_text(encoding="utf-8"))["contracts"]
    problems = []
    for name, schema in generate().items():
        recorded = index.get(name)
        if recorded is None:
            problems.append(f"{name}: sözleşme dışa aktarılmamış")
            continue
        digest = _digest(schema)
        if digest != recorded["sha256"]:
            if schema["x-version"] == recorded["version"]:
                problems.append(f"{name}: şema değişti ama sürüm aynı ({recorded['version']}); "
                                "sürümü artırın ve yeniden dışa aktarın")
            else:
                problems.append(f"{name}: sürüm {recorded['version']} → {schema['x-version']}; "
                                "'adapt contracts export' çalıştırın")
    problems += [f"{n}: kodda karşılığı olmayan sözleşme" for n in index if n not in generate()]
    return problems
