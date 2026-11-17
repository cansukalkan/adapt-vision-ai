"""Proje özeti: arayüzün "Proje" sekmesi için tek bakışta bütün çalışma.

Her sayı kayıtlı bir dosyadan okunur (uydurulmaz):
  * veri bölümleri      → manifests/split_v1.json (kilitli split)
  * vaka görüntüleri    → demo/fixtures/fixtures.json + demo/gallery/gallery.json
  * ajanlar             → configs/office/layout.json
  * muayene modelleri   → configs/models/registry.json
  * final sonuçları     → docs/results/final_v1.json (final test bir kez açıldı, DEC-008)
  * kararlar            → docs/decisions/DEC-*.md

Bir dosya yoksa ilgili bölüm `available: false` döner; sayfa "henüz yok" yazar.
Bu modül torch yüklemez (API imajı torch'suzdur, PB-49).
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request

from adapt_vision.experiments.policies import POLICIES

DEFECT_TR = {
    "good": "sağlam", "crack": "çatlak", "faulty_imprint": "hatalı baskı", "poke": "delik",
    "scratch": "çizik", "squeeze": "ezilme", "bent": "eğilme", "color": "renk hatası",
    "flip": "ters dönmüş", "glue_strip": "yapışkan şerit", "gray_stroke": "gri leke",
    "oil": "yağ lekesi", "rough": "pürüzlü yüzey", "broken_teeth": "kırık diş",
    "combined": "birden çok kusur", "fabric_border": "kumaş kenarı hatası",
    "fabric_interior": "kumaş iç hatası", "split_teeth": "ayrık diş",
    "squeezed_teeth": "ezik diş",
}
PARTITION_TR = {"train": "Eğitim (normal banka)", "dev_search": "Geliştirme: arama",
                "dev_confirm": "Geliştirme: doğrulama", "final_test": "Final test (bir kez)"}


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _split_view(root: Path) -> dict[str, Any]:
    split = _read_json(root / "manifests" / "split_v1.json")
    if not split:
        return {"available": False}
    assignments = split.get("assignments", [])
    partitions = Counter(a["split"] for a in assignments)
    categories = sorted({a["category"] for a in assignments})
    thesis = [c for c in ("capsule", "tile", "zipper") if c in categories]
    return {
        "available": True,
        "total_images": len(assignments),
        "categories": len(categories),
        "thesis_categories": thesis,
        "partitions": [{"id": k, "label": PARTITION_TR.get(k, k), "count": partitions[k]}
                       for k in ("train", "dev_search", "dev_confirm", "final_test")
                       if k in partitions],
        "locked_sha256": (split.get("assignments_sha256") or "")[:16],
    }


def _gallery_view(root: Path) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for index in (root / "demo" / "fixtures" / "fixtures.json",
                  root / "demo" / "gallery" / "gallery.json"):
        data = _read_json(index)
        if data:
            entries += data.get("fixtures", [])
    by_category: dict[str, dict[str, Any]] = {}
    for entry in entries:
        item = by_category.setdefault(
            entry["category"], {"category": entry["category"], "images": 0, "defects": set()})
        item["images"] += 1
        if entry["is_anomaly"]:
            item["defects"].add(entry["defect_type"])
    rows = [{"category": v["category"], "images": v["images"],
             "defects": [DEFECT_TR.get(d, d) for d in sorted(v["defects"])]}
            for v in sorted(by_category.values(), key=lambda v: v["category"])]
    return {"available": bool(entries), "total": len(entries),
            "anomalous": sum(1 for e in entries if e["is_anomaly"]), "categories": rows}


def _agents_view(layout: Any) -> dict[str, Any]:
    if layout is None:
        return {"available": False}
    departments = []
    for dept in layout.departments:
        members = [a for a in layout.agents if a.department_id == dept.department_id]
        departments.append({"name": dept.name, "description": dept.description,
                            "accent": dept.accent, "agents": [a.display_name for a in members]})
    return {"available": True, "total": len(layout.agents), "departments": departments,
            "routing": "Kural tabanlı yönlendirme (LLM yok, DEC-005)"}


def _models_view(root: Path) -> dict[str, Any]:
    registry = _read_json(root / "configs" / "models" / "registry.json")
    if not registry:
        return {"available": False}
    versions = [{"id": vid, "note": v.get("note", ""), "type": v.get("type", "patchnn"),
                 "max_patches": v.get("config", {}).get("max_patches"),
                 "categories": sorted(v.get("banks", {})), "active": vid == registry.get("active")}
                for vid, v in registry.get("versions", {}).items()]
    active = registry.get("versions", {}).get(registry.get("active"), {})
    encoder = ("WideResNet-50-2 (ImageNet) + PatchCore çekirdek küme bankası; eşik "
               "dev_search'te kalibre (DEC-010)" if active.get("type") == "patchcore"
               else "MobileNetV3-Small (ImageNet) + patch-NN normal bankası")
    return {"available": True, "active": registry.get("active"), "versions": versions,
            "encoder": encoder}


def _final_v3_view(root: Path) -> dict[str, Any]:
    final = _read_json(root / "docs" / "results" / "final_v3.json")
    if not final:
        return {"available": False}
    rows: dict[str, dict[str, Any]] = {}
    for item in final.get("items", []):
        m = item["at_youden"]
        rows.setdefault(item["category"], {"category": item["category"]})[item["model"]] = {
            "auroc": item["image"]["auroc"], "balanced_accuracy": m["balanced_accuracy"],
            "accuracy": m["accuracy"], "recall": m["recall"], "specificity": m["specificity"],
            "f1": m["f1"], "n": item["image"]["n"], "always_defect": m["always_defect_accuracy"]}
    return {"available": True, "run_id": final.get("run_id"),
            "rows": sorted(rows.values(), key=lambda r: r["category"])}


def _final_view(root: Path) -> dict[str, Any]:
    final = _read_json(root / "docs" / "results" / "final_v1.json")
    if not final:
        return {"available": False}
    inspection: dict[str, dict[str, Any]] = {}
    for row in final.get("inspection", []):
        item = inspection.setdefault(row["category"], {"category": row["category"]})
        ci = row.get("auroc_ci95") or {}
        item[row["model"]] = {"auroc": row.get("auroc"), "low": ci.get("low"),
                              "high": ci.get("high"), "n": row.get("n")}
    policies = sorted(({"policy": r["policy"], "label": POLICIES.get(r["policy"], r["policy"]),
                        "final_gain_mean": r["final_gain_mean"], "n": r["n"]}
                       for r in final.get("summary", [])),
                      key=lambda r: -r["final_gain_mean"])
    comparisons = [{"a": POLICIES.get(r["a"], r["a"]), "b": POLICIES.get(r["b"], r["b"]),
                    "role": r.get("role"), "mean_difference": r["mean_difference"],
                    "ci95": r.get("ci95"), "p_holm": r.get("p_holm"),
                    "wins": r.get("wins"), "ties": r.get("ties"), "losses": r.get("losses")}
                   for r in final.get("confirmatory", [])]
    kept = [c.get("sign_kept") for c in final.get("cells", []) if c.get("sign_kept") is not None]
    return {"available": True, "inspection": sorted(inspection.values(),
                                                   key=lambda r: r["category"]),
            "policies": policies, "comparisons": comparisons,
            "sign_kept": {"kept": sum(1 for k in kept if k), "total": len(kept)},
            "cells": len(final.get("cells", []))}


_TITLE = re.compile(r"^#\s*(DEC-\d+)\s*[:—–-]?\s*(.*)$")
_STATUS = re.compile(r"\*\*Durum:\*\*\s*(.+)")


def _decisions_view(root: Path) -> list[dict[str, str]]:
    rows = []
    for path in sorted((root / "docs" / "decisions").glob("DEC-*.md")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
        match = _TITLE.match(lines[0]) if lines else None
        status = next((m.group(1).strip() for line in lines[:8] if (m := _STATUS.search(line))),
                      "")
        rows.append({"id": match.group(1) if match else path.stem[:7],
                     "title": match.group(2).strip() if match else path.stem,
                     "status": status.split(".")[0]})
    return rows


def project_summary(root: Path, layout: Any) -> dict[str, Any]:
    return {"split": _split_view(root), "gallery": _gallery_view(root),
            "agents": _agents_view(layout), "models": _models_view(root),
            "final": _final_view(root), "final_v3": _final_v3_view(root),
            "decisions": _decisions_view(root),
            "current_sprint": getattr(layout, "current_sprint", None)}


def build_project_router() -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/project/context-cache")
    def context_cache(request: Request) -> dict[str, Any]:
        """Bağlam önbelleği (CAG): dizin sürümü başına kayıt ve isabet sayısı."""
        from adapt_vision.evidence.cache import cache_summary
        from adapt_vision.evidence.search import default_index
        from adapt_vision.storage.db import session_scope

        with session_scope(request.app.state.session_factory) as session:
            summary = cache_summary(session)
        return {"current_index_version": default_index().index_version, **summary}

    @router.get("/project/summary")
    def summary(request: Request) -> dict[str, Any]:
        state = request.app.state
        return project_summary(state.settings.project_root, state.layout)

    return router
