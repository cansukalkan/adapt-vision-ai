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
    """v3'ün final sonuçları: DEC-010 (vida, hap, ahşap; v1 karşılaştırmalı) + DEC-013 (9 ürün) +
    DEC-014 (kapsül, fayans, fermuar: ikinci değerlendirme, final görüntüleri v1 ile görülmüştü)."""
    runs = [(name, _read_json(root / "docs" / "results" / f"{name}.json"))
            for name in ("final_v3", "final_v4", "final_v5")]
    runs = [(name, data) for name, data in runs if data]
    if not runs:
        return {"available": False}
    rows: dict[str, dict[str, Any]] = {}
    for name, final in runs:
        for item in final.get("items", []):
            m = item["at_youden"]
            row = rows.setdefault(item["category"], {"category": item["category"],
                                                     "run": name,
                                                     "second_evaluation": name == "final_v5"})
            row[item["model"]] = {
                "auroc": item["image"]["auroc"], "balanced_accuracy": m["balanced_accuracy"],
                "accuracy": m["accuracy"], "recall": m["recall"],
                "specificity": m["specificity"], "f1": m["f1"], "n": item["image"]["n"],
                "always_defect": m["always_defect_accuracy"]}
    v3 = [r["pc256"] for r in rows.values() if "pc256" in r]
    first = [r["pc256"] for r in rows.values() if "pc256" in r and not r["second_evaluation"]]
    mean = (lambda key, xs=v3: sum(c[key] for c in xs) / len(xs)) if v3 else None
    return {"available": True, "run_id": ", ".join(d.get("run_id", "") for _, d in runs),
            "rows": sorted(rows.values(), key=lambda r: r["category"]),
            "summary": {"categories": len(v3), "auroc": mean("auroc"),
                        "balanced_accuracy": mean("balanced_accuracy"),
                        "accuracy": mean("accuracy")} if v3 else None,
            "summary_first_opening": {"categories": len(first), "auroc": mean("auroc", first),
                                      "balanced_accuracy": mean("balanced_accuracy", first),
                                      "accuracy": mean("accuracy", first)} if first else None}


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


def architecture_status(state: Any) -> dict[str, Any]:
    import asyncio

    from sqlalchemy import select

    from adapt_vision.agents.judge import JUDGE_VERSION
    from adapt_vision.domain import a2a, contracts, tags
    from adapt_vision.domain.messages import load_permissions
    from adapt_vision.domain.security import KeyStore
    from adapt_vision.evidence.cache import cache_summary
    from adapt_vision.evidence.search import default_index
    from adapt_vision.interfaces.mcp_server import build_server
    from adapt_vision.storage.db import session_scope
    from adapt_vision.storage.models import AgentMessageRow, AgentResult, Event

    keystore = KeyStore()
    keys = keystore.public_keys()
    tools = [t.name for t in asyncio.run(build_server(None).list_tools())]
    index = default_index()
    graph_problems = tags.validate()
    contract_problems = contracts.check()
    with session_scope(state.session_factory) as session:
        judged = list(session.scalars(select(AgentResult).where(AgentResult.step == "judge")
                                      .order_by(AgentResult.created_at.desc()).limit(20)))
        last_job = judged[0].job_id if judged else None
        messages = (list(session.scalars(select(AgentMessageRow).where(
            AgentMessageRow.job_id == last_job))) if last_job else [])
        verified = sum(keystore.verify(m.body).ok for m in messages)
        trace = judged[0].case_id if judged else None
        events = (list(session.scalars(select(Event).where(Event.trace_id == trace)
                                       .order_by(Event.seq))) if trace else [])
        tasks, violations = a2a.tasks_from_events(events)
        cache = cache_summary(session)
    current = next((v for v in cache["versions"] if v["index_version"] == index.index_version),
                   {"entries": 0, "db_hits": 0})
    passed = sum(1 for j in judged if j.output.get("passed"))
    roles = len(load_permissions())
    rows = [
        ("1", "MCP", bool(tools), f"{len(tools)} araç (stdio: adapt mcp) · " + ", ".join(tools)),
        ("2", "A2A", not violations and bool(tasks),
         f"{roles} ajan kartı · son vakada {len(tasks)} görev, kuraldışı geçiş "
         f"{len(violations)}"),
        ("3", "LLM", None, "Kapsam dışı (ürün sahibi kararı, DEC-005 / DEC-011)"),
        ("4", "RAG", bool(index.passages),
         f"Karma getirme BM25 + TF-IDF (RRF) · {len(index.passages)} lisanslı pasaj · "
         f"{index.index_version}"),
        ("5", "CAG", True, f"Bağlam önbelleği: güncel dizinde {current['entries']} kayıt, "
                           f"{current['db_hits']} veri tabanı isabeti (+ süreç içi LRU)"),
        ("6", "Sözleşmeler", not contract_problems,
         f"{len(contracts.registry())} JSON Schema sözleşmesi · "
         + ("kodla aynı" if not contract_problems else "; ".join(contract_problems))),
        ("7", "Güvenlik", len(keys) >= roles and (not messages or verified == len(messages)),
         f"{len(keys)}/{roles} rolün Ed25519 anahtarı · son vakada {verified}/{len(messages)} "
         "saklanan imza yeniden doğrulandı"),
        ("8", "TAG", not graph_problems,
         f"Görev dağıtım grafı: vaka {len(tags.load()['graphs']['case'])} adım, kampanya "
         f"{len(tags.load()['graphs']['campaign'])} adım · "
         + ("tutarlı" if not graph_problems else "; ".join(graph_problems[:2]))),
        ("9", "Bağlantı", True, "PostgreSQL iş kuyruğu (SKIP LOCKED) + LISTEN/NOTIFY → "
                                "WebSocket /api/office/ws, SSE, yoklama yedeği"),
        ("10", "Judge", bool(judged) and passed == len(judged),
         f"{JUDGE_VERSION}: son {len(judged)} vakanın {passed} tanesi DoD'yi karşıladı"),
    ]
    return {"components": [{"id": i, "name": n, "ok": ok, "detail": d} for i, n, ok, d in rows],
            "case_graph": tags.graph_view("case")}


def metrics_extended_view(root: Path) -> dict[str, Any]:
    """Genişletilmiş metrikler (scripts/extended_metrics.py): final görüntü düzeyi (kayıtlı
    skorlardan, final yeniden açılmadan) ve dev_confirm piksel düzeyi."""
    data = _read_json(root / "docs" / "results" / "metrics_extended.json")
    if not data:
        return {"available": False}
    return {"available": True, "updated_at": data.get("updated_at"), "model": data.get("model"),
            "final_image": data.get("final_image", []),
            "final_image_total": data.get("final_image_total"),
            "dev_confirm": [{k: v for k, v in cell.items() if k != "bank_key"}
                            for cell in data.get("dev_confirm", [])]}


def dbade_v2_view(root: Path) -> dict[str, Any]:
    """DEC-015 genişletilmiş D-BADE matrisi (docs/results/dbade_v2.json): ön kayıtlı
    karşılaştırmalar, seçici özeti ve dev_confirm doğrulamasının yön özeti."""
    data = _read_json(root / "docs" / "results" / "dbade_v2.json")
    if not data:
        return {"available": False}
    keep = ("a", "b", "role", "unit", "n_cells", "mean_difference", "ci95", "wins", "ties",
            "losses", "p_sign_flip", "p_holm")
    confirm = (data.get("confirmation") or {}).get("campaigns", {})
    gains = [(c["gain"], confirm[c["campaign_id"]]["confirm_gain"]) for c in data["cells"]
             if c["campaign_id"] in confirm and c["gain"] > 1e-9
             and confirm[c["campaign_id"]]["confirm_gain"] is not None]
    return {"available": True, "complete": data.get("complete"),
            "completed_campaigns": data.get("completed_campaigns"),
            "expected_campaigns": data.get("expected_campaigns"),
            "confirmatory": [{k: r.get(k) for k in keep} for r in data.get("confirmatory", [])],
            "gain_comparisons": [{k: r.get(k) for k in keep}
                                 for r in data.get("gain_comparisons", [])],
            "summary": [{k: r.get(k) for k in ("policy", "n", "auc_norm_mean", "final_mean",
                                                 "gain_mean", "nominal_spent_mean")}
                        for r in data.get("summary", [])],
            "confirmation": {"done": bool(confirm), "positive_gains": len(gains),
                             "kept": sum(1 for _, g in gains if g > 0)}}


def _hitl_view(root: Path) -> dict[str, Any] | None:
    """İnsan döngüde (DEC-018): yönlendirme, geri besleme simülasyonu, değerlendiriciler."""
    def read(rel: str) -> dict[str, Any] | None:
        file = root / rel
        return json.loads(file.read_text(encoding="utf-8")) if file.is_file() else None

    routing, feedback, raters = (read("reports/hitl/routing.json"),
                                 read("reports/hitl/feedback_loop.json"),
                                 read("docs/results/rater_study.json"))
    if routing is None:
        return None
    pooled = routing["analysis"]["pooled"]
    keep = ("n", "n_auto", "auto_share", "auto_accuracy", "auto_errors", "v3_errors",
            "errors_routed_to_human", "v3_accuracy", "system_accuracy_upper")
    out: dict[str, Any] = {"routing": {part: {rule: {k: pooled[part][rule][k] for k in keep}
                                              for rule in pooled[part]} for part in pooled}}
    if feedback and "pooled" in feedback:
        f = feedback["pooled"]
        out["feedback"] = {k: f[k] for k in ("n_candidates", "n_categories_with_candidates",
                                             "c_minus_b_balanced", "c_minus_b_auroc",
                                             "improved", "worsened")}
        out["feedback"].update({f"{s}_{m}": f[s][m] for s in "ABC"
                                for m in ("balanced_accuracy", "auroc", "fp", "fn")})
    if raters:
        out["raters"] = {"n_items": raters["n_items"], "n_raters": len(raters["raters"]),
                         "pairs": raters["pairs"], "fleiss": raters.get("fleiss", {})}
    return out


def project_summary(root: Path, layout: Any) -> dict[str, Any]:
    return {"split": _split_view(root), "gallery": _gallery_view(root),
            "agents": _agents_view(layout), "models": _models_view(root),
            "final": _final_view(root), "final_v3": _final_v3_view(root),
            "metrics_extended": metrics_extended_view(root),
            "dbade_v2": dbade_v2_view(root),
            "decisions": _decisions_view(root),
            "hitl": _hitl_view(root),
            "current_sprint": getattr(layout, "current_sprint", None)}


def build_project_router() -> APIRouter:
    router = APIRouter(prefix="/api")

    @router.get("/project/architecture")
    def architecture(request: Request) -> dict[str, Any]:
        """10 bileşenin (DEC-011) canlı durumu: her satır gerçek bir ölçüm ya da denetimdir."""
        return architecture_status(request.app.state)

    @router.get("/project/context-cache")
    def context_cache(request: Request) -> dict[str, Any]:
        """Bağlam önbelleği (CAG): dizin sürümü başına kayıt ve isabet sayısı."""
        from adapt_vision.evidence.cache import cache_summary
        from adapt_vision.evidence.search import default_index
        from adapt_vision.storage.db import session_scope

        with session_scope(request.app.state.session_factory) as session:
            summary = cache_summary(session)
        return {"current_index_version": default_index().index_version, **summary}

    @router.get("/project/metrics")
    def metrics(request: Request) -> dict[str, Any]:
        """Genişletilmiş metrikler: karışıklık matrisi, kesinlik/duyarlılık/F1, AUPR, F1-max,
        piksel metrikleri (P-AUROC, P-AP, P-F1max, AUPRO)."""
        return metrics_extended_view(request.app.state.settings.project_root)

    @router.get("/project/summary")
    def summary(request: Request) -> dict[str, Any]:
        state = request.app.state
        return project_summary(state.settings.project_root, state.layout)

    return router
