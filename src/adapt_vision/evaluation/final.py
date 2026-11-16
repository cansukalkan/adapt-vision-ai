"""Final değerlendirme (DEC-008): dondurulmuş paket, final test üzerinde **bir kez** ölçülür.

Ayrım kuralları:
- Final görüntüleri yalnız ``final_root`` altındaki ayrı alandan okunur. Araştırma tarafındaki
  ``SplitGuard`` final testi reddetmeye devam eder; bu modül worker'dan veya ajanlardan
  çağrılmaz, yalnız ``adapt final run --once`` komutuyla çalışır.
- Her final dosyası çalıştırmadan önce ``final_manifest.json`` ile SHA-256 kontrolünden geçer.
- Final görüntülerinin özellik önbelleği de ``final_root`` altında tutulur; proje önbelleğine
  (araştırma) final görüntüsünden türetilmiş hiçbir şey yazılmaz.
- Normal bankalar yalnız ``train`` görüntülerinden kurulur (araştırmadakiyle aynı).
- Sonuç, paket özetiyle tekil bir ``final_runs`` kaydına yazılır; ikinci çalıştırma reddedilir.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from adapt_vision.config import PROJECT_ROOT
from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.evaluation.metrics import bootstrap_auroc_ci, image_metrics, pixel_auroc
from adapt_vision.experiments.conditions import apply_condition
from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.files import sha256_file, write_json_atomic
from adapt_vision.storage.models import FinalRun
from adapt_vision.vision.bank import DEFAULT_BANK_CONFIG, build_bank, cached_features
from adapt_vision.vision.encoder import letterbox
from adapt_vision.vision.heatmap import to_original_coordinates

PACKAGE_PATH = PROJECT_ROOT / "configs" / "protocol" / "final_v1.json"
PIXEL_SIZE = 256
FINAL_VERSION = "final-eval-v1"


# ---- paket ---------------------------------------------------------------------------------

def _sha(data: dict[str, Any]) -> str:
    body = {k: v for k, v in data.items() if k not in ("frozen", "status")}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def build_package(protocol: dict[str, Any], campaigns: list[dict[str, Any]],
                  baseline: dict[str, Any], final_manifest_sha256: str,
                  inspection_categories: tuple[str, ...] = ("capsule", "tile", "zipper"),
                  ) -> dict[str, Any]:
    """Değerlendirilecek her şey, final açılmadan listelenir (DEC-008 Karar 2)."""
    matrix = [c for c in campaigns if c.get("protocol_id") == protocol["protocol_id"]
              and c["status"] == "completed"]
    expected = len(protocol["policies"]) * len(protocol["conditions"]) * len(protocol["seeds"])
    if len(matrix) != expected:
        raise AppError(ErrorCode.INVALID_SCHEMA, f"Matris eksik: {len(matrix)}/{expected}.", 409)
    items = [{"item_id": f"baseline|{cond}|{seed}", "kind": "baseline", "model": "mobilenet",
              "category": protocol["category"], "condition": cond, "seed": seed,
              "config": baseline, "pixel": False}
             for seed in protocol["seeds"] for cond in protocol["conditions"]]
    items += [{"item_id": f"campaign|{c['id']}", "kind": "campaign", "model": "mobilenet",
               "campaign_id": c["id"], "policy": c["policy"], "category": protocol["category"],
               "condition": c["condition"], "seed": c["seed"],
               "config": c.get("incumbent_config") or baseline, "pixel": False}
              for c in sorted(matrix, key=lambda c: (c["seed"], c["condition"], c["policy"]))]
    items += [{"item_id": f"inspection|{model}|{cat}", "kind": "inspection", "model": model,
               "category": cat, "condition": "clean", "seed": 0, "config": baseline,
               "pixel": True}
              for cat in inspection_categories for model in ("mobilenet", "classic")]
    return {"package_id": "final_v1", "decision": "DEC-008", "status": "draft",
            "protocol_id": protocol["protocol_id"],
            "protocol_sha256": protocol["frozen"]["content_sha256"],
            "split_sha256": protocol["frozen"]["split_sha256"],
            "final_manifest_sha256": final_manifest_sha256,
            "metrics": {"image": "AUROC + katmanlı bootstrap %95 GA (1.000 tekrar)",
                        "pixel": f"pixel-AUROC, {PIXEL_SIZE}×{PIXEL_SIZE}, yalnız muayene "
                                 "modelleri", "final_gain": "AUROC(incumbent) − AUROC(E0)"},
            "comparisons": {"primary": ["dbade", "fixed"],
                            "secondary": [["dbade", "random"], ["dbade", "rule"]],
                            "multiple_comparison": "holm", "practical_difference": 0.005},
            "items": items, "frozen": None}


def freeze_package(package: dict[str, Any], path: Path = PACKAGE_PATH) -> dict[str, Any]:
    if path.is_file() and json.loads(path.read_text(encoding="utf-8")).get("frozen"):
        raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT, "Final paketi zaten dondurulmuş.", 409)
    package = {**package, "status": "frozen"}
    package["frozen"] = {"frozen_at": datetime.now(UTC).isoformat(timespec="seconds"),
                         "content_sha256": _sha(package)}
    write_json_atomic(package, path)
    return package


def load_frozen_package(path: Path = PACKAGE_PATH) -> dict[str, Any]:
    if not path.is_file():
        raise AppError(ErrorCode.INVALID_SCHEMA, "Final paketi yok ('adapt final freeze').", 409)
    package = json.loads(path.read_text(encoding="utf-8"))
    if not package.get("frozen"):
        raise AppError(ErrorCode.INVALID_SCHEMA, "Final paketi dondurulmamış.", 409)
    if _sha(package) != package["frozen"]["content_sha256"]:
        raise AppError(ErrorCode.ARTIFACT_MISMATCH, "Final paketi dondurulduktan sonra "
                       "değişmiş; çalıştırılmaz.", 409)
    return package


# ---- final alanı ---------------------------------------------------------------------------

def verify_final_files(final_root: Path, manifest: dict[str, Any],
                       categories: set[str]) -> int:
    """İlgili kategorilerin bütün final dosyaları manifestteki özetle aynı mı?"""
    checked = 0
    for entry in manifest["files"]:
        if entry["path"].split("/")[0] not in categories:
            continue
        file = final_root / "mvtec_ad" / entry["path"]
        if not file.is_file() or sha256_file(file) != entry["sha256"]:
            raise AppError(ErrorCode.ARTIFACT_MISMATCH,
                           f"Final dosyası manifestle uyuşmuyor: {entry['path']}", 409)
        checked += 1
    return checked


def _mask(final_root: Path, relative: str) -> np.ndarray | None:
    parts = relative.split("/")
    if parts[2] == "good":
        return np.zeros((PIXEL_SIZE, PIXEL_SIZE), dtype=np.uint8)
    file = final_root / "mvtec_ad" / parts[0] / "ground_truth" / parts[2] / \
        f"{Path(parts[3]).stem}_mask.png"
    if not file.is_file():
        return None
    with Image.open(file) as mask:
        return (np.asarray(mask.convert("L").resize((PIXEL_SIZE, PIXEL_SIZE), Image.NEAREST))
                > 0).astype(np.uint8)


class FinalScorer:
    """Bir paket maddesini final görüntülerinde ölçer."""

    def __init__(self, final_root: Path, entries_for: Callable[[str], list[tuple[str, dict]]],
                 train_for: Callable[[str], list[Path]], conditions: dict[str, Any],
                 project_cache: Path, encoder_for: Callable[[str, ModelConfig], Any]):
        self.final_root = final_root
        self.entries_for = entries_for          # kategori → [(göreli yol, split kaydı)]
        self.train_for = train_for              # kategori → train görüntüleri (banka)
        self.conditions = conditions
        self.project_cache = project_cache      # bankalar (train) burada; final yazılmaz
        self.final_cache = final_root / "cache"  # final özellikleri proje dışında
        self.encoder_for = encoder_for

    def _bank(self, item: dict[str, Any], encoder: Any):
        config = ModelConfig.from_dict(item["config"])
        bank_config = replace(DEFAULT_BANK_CONFIG, max_patches=config.max_patches, k=config.k,
                              augment=config.bank_augment)
        if item["seed"]:
            bank_config = replace(bank_config, seed=item["seed"])
        return build_bank(item["category"], self.train_for(item["category"]), encoder,
                          self.project_cache, bank_config)

    def evaluate(self, item: dict[str, Any]) -> dict[str, Any]:
        encoder = self.encoder_for(item["model"], ModelConfig.from_dict(item["config"]))
        bank = self._bank(item, encoder)
        spec = self.conditions[item["condition"]]["transform"]
        variant = None if spec is None else (item["condition"],
                                             lambda im, s=spec: apply_condition(im, s))
        labels, scores, masks, maps = [], [], [], []
        for relative, entry in self.entries_for(item["category"]):
            path = self.final_root / "mvtec_ad" / relative
            features = cached_features(encoder, path, self.final_cache, variant)
            score, grid = bank.score(features)
            labels.append(int(entry["is_anomaly"]))
            scores.append(score)
            if item["pixel"]:
                mask = _mask(self.final_root, relative)
                if mask is not None:
                    with Image.open(path) as image:
                        _, box = letterbox(image.convert("RGB"))
                    full = to_original_coordinates(grid, box)
                    heat = Image.fromarray(full, mode="F").resize((PIXEL_SIZE, PIXEL_SIZE),
                                                                  Image.BILINEAR)
                    masks.append(mask)
                    maps.append(np.asarray(heat, dtype=np.float32))
        metrics = image_metrics(labels, scores)
        result = {"item_id": item["item_id"], "auroc": metrics["auroc"], "n": metrics["n"],
                  "n_anomalous": metrics["n_anomalous"],
                  "auroc_ci95": bootstrap_auroc_ci(labels, scores, resamples=1000),
                  "encoder": encoder.version, "bank": bank.meta.get("key")}
        if item["pixel"]:
            result["pixel"] = pixel_auroc(masks, maps)
        return result


# ---- bir kez çalıştırma --------------------------------------------------------------------

def already_run(session: Session, package: dict[str, Any]) -> bool:
    return bool(session.scalar(select(func.count()).select_from(FinalRun).where(
        FinalRun.package_sha256 == package["frozen"]["content_sha256"])))


def run_once(session_factory, package: dict[str, Any], scorer: FinalScorer,
             progress: Callable[[str], None] = lambda message: None) -> dict[str, Any]:
    """Paketi bir kez ölçer. Kayıt başta açılır (tekil kısıt): yarıda kalırsa bile ikinci
    çalıştırma reddedilir; durum ``failed`` olarak kalır ve raporda açıklanır."""
    from adapt_vision.storage.db import session_scope

    sha = package["frozen"]["content_sha256"]
    run_id = f"final_{uuid.uuid4().hex[:10]}"
    with session_scope(session_factory) as session:
        if already_run(session, package):
            raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT,
                           "Bu final paketi zaten çalıştırıldı; ikinci kez ölçülmez (DEC-008).",
                           409)
        session.add(FinalRun(id=run_id, package_id=package["package_id"], package_sha256=sha,
                             status="running"))
    results = []
    try:
        for index, item in enumerate(package["items"], start=1):
            progress(f"[{index}/{len(package['items'])}] {item['item_id']}")
            results.append(scorer.evaluate(item))
    except Exception as exc:
        with session_scope(session_factory) as session:
            row = session.get(FinalRun, run_id)
            row.status = "failed"
            row.results = {"error": str(exc), "completed_items": results}
            row.finished_at = func.clock_timestamp()
        raise
    payload = {"version": FINAL_VERSION, "package_sha256": sha, "items": results}
    with session_scope(session_factory) as session:
        row = session.get(FinalRun, run_id)
        row.status = "completed"
        row.results = payload
        row.finished_at = func.clock_timestamp()
    return {"run_id": run_id, **payload}


# ---- analiz --------------------------------------------------------------------------------

def analyze_final(package: dict[str, Any], results: list[dict[str, Any]],
                  dev_cells: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Final kazancı ve ön kayıtlı karşılaştırmalar (DEC-008 Karar 4)."""
    from adapt_vision.experiments.analysis import compare, holm

    by_id = {r["item_id"]: r for r in results}
    items = {i["item_id"]: i for i in package["items"]}
    cells = []
    for item_id, item in items.items():
        if item["kind"] != "campaign":
            continue
        base = by_id[f"baseline|{item['condition']}|{item['seed']}"]["auroc"]
        final = by_id[item_id]["auroc"]
        dev = (dev_cells or {}).get(item["campaign_id"], {})
        cells.append({"campaign_id": item["campaign_id"], "policy": item["policy"],
                      "condition": item["condition"], "seed": item["seed"],
                      "final_auroc": final, "final_baseline": base, "final_gain": final - base,
                      "dev_gain": dev.get("gain"),
                      "sign_kept": (None if dev.get("gain") is None or abs(dev["gain"]) < 1e-9
                                    else (final - base > 0) == (dev["gain"] > 0))})
    comparisons = package["comparisons"]
    planned = [comparisons["primary"], *comparisons["secondary"]]
    confirmatory = [compare(cells, a, b, "final_gain") for a, b in planned]
    adjusted = holm({f"{c['a']}-{c['b']}": c["p_sign_flip"] for c in confirmatory})
    for row in confirmatory:
        row["p_holm"] = adjusted[f"{row['a']}-{row['b']}"]
        row["role"] = "ana" if [row["a"], row["b"]] == comparisons["primary"] else "ikincil"
    policies = sorted({c["policy"] for c in cells})
    summary = []
    for policy in policies:
        rows = [c for c in cells if c["policy"] == policy]
        kept = [c["sign_kept"] for c in rows if c["sign_kept"] is not None]
        summary.append({"policy": policy, "n": len(rows),
                        "final_gain_mean": float(np.mean([c["final_gain"] for c in rows])),
                        "final_auroc_mean": float(np.mean([c["final_auroc"] for c in rows])),
                        "dev_sign_kept": f"{sum(kept)}/{len(kept)}"})
    inspection = [{**by_id[i], "model": items[i]["model"], "category": items[i]["category"]}
                  for i in items if items[i]["kind"] == "inspection"]
    return {"cells": cells, "summary": summary, "confirmatory": confirmatory,
            "inspection": inspection,
            "practical_difference": comparisons["practical_difference"]}
