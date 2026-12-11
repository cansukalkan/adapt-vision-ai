"""Ön kayıt protokolü (DEC-007, needs §12.4): yükleme, dondurma ve bütünlük kontrolü.

Protokol ``draft`` iken deney matrisi çalışmaz. Dondurma, protokolün ve bağlı dosyaların
(maliyet kalibrasyonu, prior tablosu, eylem kataloğu, kilitli split) içerik özetini kaydeder.
Dondurulmuş protokolde ya da bağlı dosyalarda sonradan yapılan değişiklik özet uyuşmazlığıyla
yakalanır.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from adapt_vision.config import PROJECT_ROOT
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.files import sha256_file, write_json_atomic

PROTOCOL_DIR = PROJECT_ROOT / "configs" / "protocol"
PROTOCOL_PATH = PROTOCOL_DIR / "protocol_v1.json"
CATALOG_FILE = "configs/actions/catalog_v1.json"


def protocol_path(protocol_id: str | None = None) -> Path:
    """``protocol_v1`` (varsayılan) ya da ``protocol_v2`` gibi bir kimliğin dosya yolu."""
    return PROTOCOL_PATH if not protocol_id else PROTOCOL_DIR / f"{protocol_id}.json"


def categories(protocol: dict[str, Any]) -> list[str]:
    """Protokolün ürünleri: v1 tek ``category``, v2 ``categories`` listesi."""
    return list(protocol.get("categories") or [protocol.get("category", "")])


def catalog_file(protocol: dict[str, Any]) -> str:
    return protocol.get("catalog_file", CATALOG_FILE)


def load_protocol(path: Path = PROTOCOL_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _content_hash(protocol: dict[str, Any]) -> str:
    body = {k: v for k, v in protocol.items() if k not in ("frozen", "status")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def linked_files(protocol: dict[str, Any], root: Path = PROJECT_ROOT) -> dict[str, Path]:
    return {"cost_calibration": root / protocol["cost_calibration_file"],
            "priors": root / protocol["priors_file"], "catalog": root / catalog_file(protocol)}


def freeze(path: Path = PROTOCOL_PATH, root: Path = PROJECT_ROOT,
           split_sha256: str | None = None) -> dict[str, Any]:
    protocol = load_protocol(path)
    if protocol.get("frozen"):
        raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT, "Protokol zaten dondurulmuş.", 409)
    if not protocol["budget"].get("nominal_budget_seconds"):
        raise AppError(ErrorCode.INVALID_SCHEMA, "Nominal bütçe belirlenmeden protokol "
                       "dondurulamaz (önce maliyet kalibrasyonu).", 409)
    files = linked_files(protocol, root)
    missing = [name for name, file in files.items() if not file.is_file()]
    if missing:
        raise AppError(ErrorCode.INVALID_SCHEMA,
                       f"Eksik dosya: {', '.join(missing)}. Dondurulamaz.", 409)
    protocol["status"] = "frozen"
    protocol["frozen"] = {
        "frozen_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "content_sha256": _content_hash(protocol),
        "files_sha256": {name: sha256_file(file) for name, file in files.items()},
        "split_sha256": split_sha256,
    }
    write_json_atomic(protocol, path)
    return protocol


def verify(protocol: dict[str, Any], root: Path = PROJECT_ROOT) -> list[str]:
    """Dondurulmuş protokolde uyuşmazlıkları döndürür (boş liste = sağlam)."""
    frozen = protocol.get("frozen")
    if not frozen:
        return ["Protokol dondurulmamış."]
    problems = []
    if _content_hash(protocol) != frozen["content_sha256"]:
        problems.append("Protokol içeriği dondurulduktan sonra değişmiş.")
    for name, file in linked_files(protocol, root).items():
        if not file.is_file() or sha256_file(file) != frozen["files_sha256"].get(name):
            problems.append(f"Bağlı dosya değişmiş veya yok: {name}.")
    return problems


def require_frozen(path: Path = PROTOCOL_PATH, root: Path = PROJECT_ROOT) -> dict[str, Any]:
    protocol = load_protocol(path)
    problems = verify(protocol, root)
    if problems:
        raise AppError(ErrorCode.INVALID_SCHEMA,
                       "Deney matrisi çalıştırılamaz: " + " ".join(problems), 409)
    return protocol
