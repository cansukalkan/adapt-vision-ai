# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 5 / DEC-016: muayene doğruluğu araması (yalnız dev_search).

Adaylar (DEC-016 §2):
- A + C: WideResNet-50-2, girdi {256, 320, 448} × coreset {%1, %10} × k {1, 3, 9};
- D: omurga ensemble'ı (WRN-101-2 + ResNeXt-101 32×8d + DenseNet-201), 320, coreset %1, k {1, 3, 9}.
  Görüntü skoru = her omurganın skoru, kendi referans skorlarıyla z-normalize edilip ortalanır.

Bu betik dev_confirm'e ve final_test'e DOKUNMAZ (SplitGuard + yalnız dev_search okunur).
Seçim ve dev_confirm doğrulaması ayrı adımdır (--select / --confirm).

Çalıştırma:  uv run python scripts/accuracy_search_v4.py            (eksik hücreleri ölçer)
             uv run python scripts/accuracy_search_v4.py --stage A  (yalnız tek omurga adayları)
Çıktı:       reports/model_search/v4_accuracy_search.json
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from dataclasses import replace
from datetime import UTC, datetime

import numpy as np

from adapt_vision.config import get_settings
from adapt_vision.evaluation.metrics import image_metrics
from adapt_vision.evaluation.model_search import labelled
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
OUT = ROOT / "reports" / "model_search" / "v4_accuracy_search.json"
CATEGORIES = ("bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper")
SIZES = (256, 320, 448)
CORESETS = (0.01, 0.10)
KS = (1, 3, 9)
ENSEMBLE = ("wrn101", "resnext101", "densenet201")
ENSEMBLE_SIZE, ENSEMBLE_CORESET = 320, 0.01
TIMING_IMAGES = 8


def bank_name(backbone: str, size: int, coreset: float) -> str:
    return f"{backbone}-{size}-c{int(round(coreset * 100)):02d}"


def single_candidates() -> list[tuple[str, str, int, float]]:
    return [("wrn50", bank_name("wrn50", s, c), s, c) for s in SIZES for c in CORESETS]


def ensemble_banks() -> list[tuple[str, str, int, float]]:
    return [(b, bank_name(b, ENSEMBLE_SIZE, ENSEMBLE_CORESET), ENSEMBLE_SIZE, ENSEMBLE_CORESET) for b in ENSEMBLE]


def measure_bank(analyzer, paths, category: str, backbone: str, size: int, coreset: float) -> dict:
    """Bir bankanın dev_search skorları (k = 1, 3, 9) ve referans skorları."""
    from adapt_vision.vision.patchcore import (
        PatchCoreConfig,
        PatchCoreEncoder,
        features_for,
        fit,
        split_train,
    )

    config = replace(PatchCoreConfig(input_size=size), coreset_ratio=coreset, backbone=backbone)
    encoder = PatchCoreEncoder(config)
    t0 = time.perf_counter()
    train = analyzer.train_paths(category)
    model = fit(category, train, encoder, paths.cache_dir)
    fit_seconds = time.perf_counter() - t0
    rows = labelled(analyzer.guard, category, "dev_search")
    _, ref_paths = split_train(train, config)
    out = {"bank_key": model.meta["key"], "memory_patches": model.meta["memory_patches"],
           "fit_seconds": round(fit_seconds, 1), "labels": [r[1] for r in rows],
           "defects": [r[2] for r in rows], "scores": {}, "reference": {}, "score_ms": {}}
    feats = []
    for path, _, _ in rows:
        analyzer.guard.assert_research_access(path)  # final test → hata
        feats.append(features_for(encoder, path, paths.cache_dir))
    ref_feats = [features_for(encoder, p, paths.cache_dir) for p in ref_paths]
    for k in KS:
        t1 = time.perf_counter()
        out["scores"][str(k)] = [model.score(f, k)[0] for f in feats]
        out["score_ms"][str(k)] = round((time.perf_counter() - t1) * 1000 / max(len(feats), 1), 1)
        out["reference"][str(k)] = [model.score(f, k)[0] for f in ref_feats]
    # Özellik çıkarma süresi: önbellekten bağımsız, birkaç görüntüde doğrudan ölçülür.
    from PIL import Image
    t2 = time.perf_counter()
    for path, _, _ in rows[:TIMING_IMAGES]:
        with Image.open(path) as image:
            encoder.extract(image)
    out["extract_ms"] = round((time.perf_counter() - t2) * 1000 / min(TIMING_IMAGES, len(rows)), 1)
    return out


def candidate_rows(state: dict) -> list[dict]:
    """Bankalardan aday hücreleri: (aday, ürün) → AUROC ve görüntü başına süre."""
    rows = []
    for category in CATEGORIES:
        banks = state["banks"].get(category, {})
        for _, name, size, coreset in single_candidates():
            bank = banks.get(name)
            if not bank:
                continue
            for k in KS:
                scores = bank["scores"][str(k)]
                rows.append({"candidate": f"{name}-k{k}", "group": "A+C", "category": category,
                             "size": size, "coreset": coreset, "k": k, "backbone": "wrn50",
                             "auroc": image_metrics(bank["labels"], scores)["auroc"],
                             "ms_per_image": round(bank["extract_ms"] + bank["score_ms"][str(k)], 1)})
        if all(name in banks for _, name, _, _ in ensemble_banks()):
            parts = [banks[name] for _, name, _, _ in ensemble_banks()]
            for k in KS:
                z = []
                for bank in parts:
                    ref = bank["reference"][str(k)]
                    mu, sd = statistics.mean(ref), statistics.pstdev(ref) or 1e-6
                    z.append([(s - mu) / sd for s in bank["scores"][str(k)]])
                scores = list(np.mean(np.array(z), axis=0))
                rows.append({"candidate": f"ens320-c01-k{k}", "group": "D", "category": category,
                             "size": ENSEMBLE_SIZE, "coreset": ENSEMBLE_CORESET, "k": k,
                             "backbone": "+".join(ENSEMBLE),
                             "auroc": image_metrics(parts[0]["labels"], scores)["auroc"],
                             "ms_per_image": round(sum(b["extract_ms"] + b["score_ms"][str(k)] for b in parts), 1)})
    return rows


TIE_MARGIN = 0.002
V3_CANDIDATE = "wrn50-256-c10-k1"
SELECT_OUT = ROOT / "reports" / "model_search" / "v4_selection.json"
CONFIRM_OUT = ROOT / "reports" / "model_search" / "v4_confirm.json"
REPORT_MD = ROOT / "docs" / "results" / "accuracy_search.md"


def summarize(rows: list[dict]) -> list[dict]:
    """Aday başına 15 ürün ortalaması; ortalamaya göre azalan sıra."""
    by: dict[str, list[dict]] = {}
    for row in rows:
        by.setdefault(row["candidate"], []).append(row)
    out = []
    for name, items in by.items():
        aurocs = [r["auroc"] for r in items]
        out.append({"candidate": name, "group": items[0]["group"], "size": items[0]["size"],
                    "coreset": items[0]["coreset"], "k": items[0]["k"],
                    "backbone": items[0]["backbone"], "n_categories": len(items),
                    "mean_auroc": statistics.mean(aurocs), "min_auroc": min(aurocs),
                    "ms_per_image": statistics.mean(r["ms_per_image"] for r in items),
                    "per_category": {r["category"]: r["auroc"] for r in items}})
    return sorted(out, key=lambda c: -c["mean_auroc"])


def select(summary: list[dict]) -> dict:
    """DEC-016 §3: tam kapsamlı adaylar arasında en yüksek ortalama; 0,002 içindekiler eşit,
    eşitlerden en hızlısı."""
    full = [c for c in summary if c["n_categories"] == len(CATEGORIES)]
    best = max(c["mean_auroc"] for c in full)
    tied = [c for c in full if c["mean_auroc"] >= best - TIE_MARGIN]
    chosen = min(tied, key=lambda c: c["ms_per_image"])
    return {"best_mean_auroc": best, "tie_margin": TIE_MARGIN,
            "tied": [c["candidate"] for c in tied], "chosen": chosen["candidate"],
            "is_v3": chosen["candidate"] == V3_CANDIDATE}


def parse_candidate(name: str) -> tuple[list[tuple[str, str, int, float]], int]:
    """Aday adından (banka listesi, k)."""
    base, k = name.rsplit("-k", 1)
    if base.startswith("ens"):
        return ensemble_banks(), int(k)
    backbone, size, cs = base.split("-")
    return [(backbone, base, int(size), int(cs[1:]) / 100)], int(k)


def bank_scores(state: dict, category: str, banks, k: int, partition_scores: list[list[float]]) -> list[float]:
    """Tek banka: ham skor; ensemble: bankanın referans skorlarıyla z-normalize ortalama."""
    if len(banks) == 1:
        return partition_scores[0]
    z = []
    for (_, name, _, _), scores in zip(banks, partition_scores, strict=True):
        ref = state["banks"][category][name]["reference"][str(k)]
        mu, sd = statistics.mean(ref), statistics.pstdev(ref) or 1e-6
        z.append([(s - mu) / sd for s in scores])
    return [float(v) for v in np.mean(np.array(z), axis=0)]


def score_confirm(analyzer, paths, category: str, backbone: str, size: int, coreset: float, k: int):
    """dev_confirm skorları (banka önbellekten; dev_search ile aynı anahtar)."""
    from adapt_vision.vision.patchcore import PatchCoreConfig, PatchCoreEncoder, features_for, fit

    config = replace(PatchCoreConfig(input_size=size), coreset_ratio=coreset, backbone=backbone)
    encoder = PatchCoreEncoder(config)
    model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir)
    rows = labelled(analyzer.guard, category, "dev_confirm")
    scores = []
    for path, _, _ in rows:
        analyzer.guard.assert_research_access(path)
        scores.append(model.score(features_for(encoder, path, paths.cache_dir), k)[0])
    return model.meta["key"], [r[1] for r in rows], [r[2] for r in rows], scores


def run_select(state: dict) -> dict:
    summary = summarize(candidate_rows(state))
    decision = select(summary)
    result = {"decision": "DEC-016", "selected_at": datetime.now(UTC).isoformat(timespec="seconds"),
              "selection": decision, "candidates": summary}
    write_json_atomic(result, SELECT_OUT)
    for c in summary:
        flag = " ← seçilen" if c["candidate"] == decision["chosen"] else (" (eşit)" if c["candidate"] in decision["tied"] else "")
        print(f"{c['candidate']:20} {c['n_categories']:2} ürün · ort {c['mean_auroc']:.4f} · en düşük {c['min_auroc']:.3f} · {c['ms_per_image']:.0f} ms{flag}")
    return result


def run_confirm(state: dict) -> dict:
    """DEC-016 §4: seçilen aday dev_confirm'de BİR KEZ; v3 ile eşleştirilmiş karşılaştırma."""
    from adapt_vision.evaluation.thresholds import threshold_metrics, youden_threshold
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.experiments.analysis import bootstrap_ci
    from adapt_vision.vision.analyzer import Analyzer

    if CONFIRM_OUT.is_file():
        raise SystemExit("dev_confirm doğrulaması zaten yapıldı (DEC-016: bir kez). Dosya: " + str(CONFIRM_OUT))
    selection = json.loads(SELECT_OUT.read_text(encoding="utf-8"))["selection"]
    chosen = selection["chosen"]
    if selection["is_v3"]:
        raise SystemExit("Seçilen aday v3; DEC-016 §3.4 gereği değişiklik yok, doğrulama gerekmez.")
    paths = analyzer_paths(get_settings())
    analyzer = Analyzer(paths)
    per_category = {}
    for name in (V3_CANDIDATE, chosen):
        banks, k = parse_candidate(name)
        for category in CATEGORIES:
            search_parts, confirm_parts, labels, defects = [], [], None, None
            for backbone, bank, size, coreset in banks:
                stored = state["banks"][category][bank]
                key, labels, defects, scores = score_confirm(analyzer, paths, category, backbone, size, coreset, k)
                if key != stored["bank_key"]:
                    raise SystemExit(f"Banka anahtarı değişmiş: {category} {bank}")
                search_parts.append(stored["scores"][str(k)])
                confirm_parts.append(scores)
            s_labels = state["banks"][category][banks[0][1]]["labels"]
            s_scores = bank_scores(state, category, banks, k, search_parts)
            c_scores = bank_scores(state, category, banks, k, confirm_parts)
            threshold = youden_threshold(s_labels, s_scores)
            role = "v3" if name == V3_CANDIDATE else "candidate"
            per_category.setdefault(category, {})[role] = {
                "candidate": name, "threshold_dev_search_youden": threshold,
                "dev_confirm_auroc": image_metrics(labels, c_scores)["auroc"],
                "dev_confirm_at_youden": threshold_metrics(labels, c_scores, threshold),
                "scores": [{"y": y, "defect": d, "s": round(s, 6)} for y, d, s in zip(labels, defects, c_scores, strict=True)]}
            m = per_category[category][role]
            print(f"{role:9} {category:11} dev_confirm AUROC {m['dev_confirm_auroc']:.4f} · "
                  f"dengeli doğ. {m['dev_confirm_at_youden']['balanced_accuracy']:.3f}", flush=True)
    d_auc = [per_category[c]["candidate"]["dev_confirm_auroc"] - per_category[c]["v3"]["dev_confirm_auroc"] for c in CATEGORIES]
    d_bal = [per_category[c]["candidate"]["dev_confirm_at_youden"]["balanced_accuracy"]
             - per_category[c]["v3"]["dev_confirm_at_youden"]["balanced_accuracy"] for c in CATEGORIES]
    mean_v3 = statistics.mean(per_category[c]["v3"]["dev_confirm_auroc"] for c in CATEGORIES)
    mean_new = statistics.mean(per_category[c]["candidate"]["dev_confirm_auroc"] for c in CATEGORIES)
    bal_v3 = statistics.mean(per_category[c]["v3"]["dev_confirm_at_youden"]["balanced_accuracy"] for c in CATEGORIES)
    bal_new = statistics.mean(per_category[c]["candidate"]["dev_confirm_at_youden"]["balanced_accuracy"] for c in CATEGORIES)
    worst_drop = min(d_auc)
    rules = {"mean_auroc_higher": mean_new > mean_v3, "balanced_accuracy_not_lower": bal_new >= bal_v3,
             "no_category_drop_over_0_02": worst_drop >= -0.02}
    result = {"decision": "DEC-016", "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
              "chosen": chosen, "v3": V3_CANDIDATE,
              "mean_auroc": {"v3": mean_v3, "candidate": mean_new, "diff": mean_new - mean_v3,
                             "diff_ci95": list(bootstrap_ci(d_auc))},
              "mean_balanced_accuracy": {"v3": bal_v3, "candidate": bal_new, "diff": bal_new - bal_v3,
                                         "diff_ci95": list(bootstrap_ci(d_bal))},
              "worst_category_drop": worst_drop, "rules": rules, "promote": all(rules.values()),
              "per_category": per_category}
    write_json_atomic(result, CONFIRM_OUT)
    print(json.dumps({k: result[k] for k in ("mean_auroc", "mean_balanced_accuracy", "worst_category_drop", "rules", "promote")},
                     ensure_ascii=False, indent=1))
    return result


def main() -> None:
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.analyzer import Analyzer

    if "--select" in sys.argv:
        run_select(json.loads(OUT.read_text(encoding="utf-8")))
        return
    if "--confirm" in sys.argv:
        run_confirm(json.loads(OUT.read_text(encoding="utf-8")))
        return
    stage = sys.argv[sys.argv.index("--stage") + 1] if "--stage" in sys.argv else "AD"
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"banks": {}}
    paths = analyzer_paths(get_settings())
    analyzer = Analyzer(paths)
    plan = []
    if "A" in stage:
        plan += single_candidates()
    if "D" in stage:
        plan += ensemble_banks()
    for backbone, name, size, coreset in plan:
        for category in CATEGORIES:
            if name in state["banks"].get(category, {}):
                continue
            t0 = time.perf_counter()
            bank = measure_bank(analyzer, paths, category, backbone, size, coreset)
            state["banks"].setdefault(category, {})[name] = bank
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT)
            auroc = image_metrics(bank["labels"], bank["scores"]["1"])["auroc"]
            print(f"{name:22} {category:11} dev_search AUROC(k=1) {auroc:.3f} · "
                  f"{bank['extract_ms']:.0f} ms/görüntü · {time.perf_counter() - t0:.0f} sn", flush=True)
    rows = candidate_rows(state)
    means = {}
    for row in rows:
        means.setdefault(row["candidate"], []).append(row["auroc"])
    for name, values in sorted(means.items(), key=lambda kv: -statistics.mean(kv[1])):
        print(f"{name:22} {len(values):2} ürün · ort. dev_search AUROC {statistics.mean(values):.4f}")


if __name__ == "__main__":
    main()
