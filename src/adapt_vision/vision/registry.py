"""Muayene modeli sürüm kaydı ve hash doğrulamalı geri dönüş (needs FR-18, AC-09).

Bir **sürüm** = model yapılandırması (encoder katmanı, girdi boyutu, dönüşüm, banka boyutu,
komşu sayısı, banka çeşitlemesi) + kategori başına normal banka dosyasının SHA-256 özeti.

- ``register``: yapılandırmanın bankalarını kurar ve özetlerini kaydeder.
- ``promote``: bir sürümü etkin yapar.
- ``rollback``: önceki etkin sürüme döner.

Etkin yapılma ve geri dönüş, banka dosyası kayıtlı özetle **birebir** uyuşmadıkça yapılmaz.
Dosya yoksa yeniden kurulur ve özeti yine kontrol edilir; aynı özet çıkmazsa işlem reddedilir.
Her geçiş ``history`` listesine eklenir; liste değiştirilmez, yalnız uzar.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from adapt_vision.config import PROJECT_ROOT
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.files import sha256_file, write_json_atomic
from adapt_vision.vision.bank import DEFAULT_BANK_CONFIG, BankConfig
from adapt_vision.vision.encoder import Encoder

REGISTRY_PATH = PROJECT_ROOT / "configs" / "models" / "registry.json"
CATEGORIES = ("capsule", "tile", "zipper")


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def load(path: Path = REGISTRY_PATH) -> dict[str, Any]:
    if not path.is_file():
        return {"registry_id": "inspection_models", "active": None, "versions": {},
                "history": []}
    return json.loads(path.read_text(encoding="utf-8"))


def active_entry(path: Path = REGISTRY_PATH) -> dict[str, Any]:
    """Etkin sürümün kaydı (``type``: "patchnn" = v1/v2 MobileNetV3, "patchcore" = v3)."""
    data = load(path)
    if not data.get("active"):
        return {"version": None, "type": "patchnn", "config": ModelConfig().to_dict()}
    entry = data["versions"][data["active"]]
    return {"version": data["active"], "type": entry.get("type", "patchnn"), **entry}


def active_config(path: Path = REGISTRY_PATH) -> ModelConfig:
    """Muayenede kullanılacak MobileNetV3 yapılandırması; kayıt yoksa Sprint 2 modeli.
    Etkin sürüm PatchCore ise Sprint 2 modeli döner (sınıflandırıcı ikinci görüş vb. için)."""
    entry = active_entry(path)
    if entry["type"] != "patchnn":
        return ModelConfig()
    return ModelConfig.from_dict(entry["config"])


# ---- PatchCore (v3) sürümleri ----------------------------------------------------------------

def patchcore_content_sha256(bank_file: Path) -> str:
    """Banka içeriğinin özeti (npz dosyası zaman damgası taşır; bayt özeti kararlı değildir)."""
    import hashlib

    import numpy as np

    with np.load(bank_file, allow_pickle=False) as data:
        digest = hashlib.sha256()
        digest.update(np.ascontiguousarray(data["memory"]).tobytes())
        digest.update(np.ascontiguousarray(data["reference_scores"]).tobytes())
    return digest.hexdigest()


def _patchcore_hashes(entry: dict[str, Any], paths, project_root: Path,
                      categories) -> dict[str, dict[str, str]]:
    from adapt_vision.vision.patchcore_case import PatchCoreAnalyzer

    analyzer = PatchCoreAnalyzer(paths, entry["candidate"], {}, entry.get("bank_extras"))
    hashes = {}
    for category in categories:
        bank = analyzer.bank_for(category)
        file = paths.cache_dir / "patchcore" / f"{category}_{bank.meta['key']}.npz"
        hashes[category] = {"bank_key": bank.meta["key"],
                            "content_sha256": patchcore_content_sha256(file),
                            "file": file.relative_to(project_root).as_posix()}
    return hashes


def register_patchcore(version: str, candidate: str, thresholds: dict[str, Any], note: str,
                       paths, project_root: Path = PROJECT_ROOT,
                       path: Path = REGISTRY_PATH,
                       bank_extras: dict[str, list[str]] | None = None,
                       parent: str | None = None) -> dict[str, Any]:
    data = load(path)
    if version in data["versions"]:
        raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT, f"Sürüm zaten kayıtlı: {version}", 409)
    entry = {"type": "patchcore", "candidate": candidate, "note": note,
             "registered_at": _now(), "thresholds": thresholds}
    if bank_extras:  # DEC-018 §2: insan onaylı ek sağlam görüntüler
        entry["bank_extras"] = bank_extras
    if parent:
        entry["parent"] = parent
    entry["banks"] = _patchcore_hashes(entry, paths, project_root, tuple(thresholds))
    data["versions"][version] = entry
    data["history"].append({"at": entry["registered_at"], "action": "register",
                            "version": version})
    write_json_atomic(data, path)
    return entry


def bank_config(config: ModelConfig, base: BankConfig = DEFAULT_BANK_CONFIG) -> BankConfig:
    return replace(base, max_patches=config.max_patches, k=config.k,
                   augment=config.bank_augment)


def encoder_for(config: ModelConfig) -> Encoder:
    return Encoder(feature_layer=config.feature_layer, input_size=config.input_size,
                   transform=config.data_transform)


def _bank_hashes(analyzer_factory, config: ModelConfig, categories: tuple[str, ...],
                 project_root: Path) -> dict[str, dict[str, str]]:
    analyzer = analyzer_factory(config)
    hashes = {}
    for category in categories:
        bank = analyzer.bank_for(category)
        file = analyzer.paths.cache_dir / "banks" / f"{category}_{bank.meta['key']}.npz"
        hashes[category] = {"bank_key": bank.meta["key"], "sha256": sha256_file(file),
                            "file": file.relative_to(project_root).as_posix()}
    return hashes


def register(version: str, config: ModelConfig, note: str, analyzer_factory,
             project_root: Path = PROJECT_ROOT, path: Path = REGISTRY_PATH,
             categories: tuple[str, ...] = CATEGORIES) -> dict[str, Any]:
    data = load(path)
    if version in data["versions"]:
        raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT, f"Sürüm zaten kayıtlı: {version}", 409)
    entry = {"config": config.to_dict(), "note": note, "registered_at": _now(),
             "banks": _bank_hashes(analyzer_factory, config, categories, project_root)}
    data["versions"][version] = entry
    data["history"].append({"at": entry["registered_at"], "action": "register",
                            "version": version})
    if data["active"] is None:
        data["active"] = version
        data["history"].append({"at": entry["registered_at"], "action": "promote",
                                "version": version, "verified": True})
    write_json_atomic(data, path)
    return entry


def verify(version: str, analyzer_factory, project_root: Path = PROJECT_ROOT,
           path: Path = REGISTRY_PATH) -> dict[str, Any]:
    """Sürümün bankaları kayıtlı özetle aynı mı? Dosya yoksa yeniden kurup karşılaştırır."""
    data = load(path)
    entry = data["versions"].get(version)
    if entry is None:
        raise AppError(ErrorCode.NOT_FOUND, f"Kayıtlı olmayan sürüm: {version}", 404)
    rebuilt = []
    for category, expected in entry["banks"].items():
        if not (project_root / expected["file"]).is_file():
            rebuilt.append(category)
    if entry.get("type") == "patchcore":
        from adapt_vision.config import get_settings
        from adapt_vision.vision.analyzer import AnalyzerPaths

        actual = _patchcore_hashes(entry, AnalyzerPaths.from_settings(get_settings()),
                                   project_root,
                                   tuple(entry["banks"]))
        field = "content_sha256"
    else:
        actual = _bank_hashes(analyzer_factory, ModelConfig.from_dict(entry["config"]),
                              tuple(entry["banks"]), project_root)
        field = "sha256"
    mismatched = [c for c, e in entry["banks"].items() if actual[c][field] != e[field]]
    return {"version": version, "ok": not mismatched, "mismatched": mismatched,
            "rebuilt": rebuilt, "checked": list(entry["banks"])}


def _switch(action: str, target: str, analyzer_factory, project_root: Path,
            path: Path) -> dict[str, Any]:
    check = verify(target, analyzer_factory, project_root, path)
    if not check["ok"]:
        bad = ", ".join(check["mismatched"])
        raise AppError(ErrorCode.ARTIFACT_MISMATCH,
                       f"{target} sürümünün banka özeti uyuşmuyor ({bad}); geçiş yapılmadı.", 409)
    data = load(path)
    previous = data["active"]
    data["active"] = target
    data["history"].append({"at": _now(), "action": action, "version": target,
                            "from": previous, "verified": True, "rebuilt": check["rebuilt"]})
    write_json_atomic(data, path)
    return {"from": previous, "to": target, **check}


def promote(version: str, analyzer_factory, project_root: Path = PROJECT_ROOT,
            path: Path = REGISTRY_PATH) -> dict[str, Any]:
    return _switch("promote", version, analyzer_factory, project_root, path)


def rollback(analyzer_factory, project_root: Path = PROJECT_ROOT,
             path: Path = REGISTRY_PATH) -> dict[str, Any]:
    """Bir önceki etkin sürüme döner (geçmişteki son farklı etkin sürüm)."""
    data = load(path)
    current = data["active"]
    actives = [h["version"] for h in data["history"] if h["action"] in ("promote", "rollback")]
    previous = next((v for v in reversed(actives) if v != current), None)
    if previous is None:
        raise AppError(ErrorCode.NOT_FOUND, "Geri dönülecek önceki sürüm yok.", 409)
    return _switch("rollback", previous, analyzer_factory, project_root, path)
