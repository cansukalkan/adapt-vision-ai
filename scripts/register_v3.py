"""Muayene modeli v3'ü (PatchCore 256) kayda ekler ve etkin yapar (ürün sahibi onayı, DEC-010 §5).

Kategori başına karar eşiği ve o eşikle ölçülmüş başarı kayda yazılır:
- capsule, tile, zipper, screw, pill, wood: ön kayıtlı eşik (dev_search Youden, DEC-010 §4);
  vida/hap/ahşap için ayrıca final_v3 sonucu.
- metal_nut: galeride bulunduğu için AYNI kuralla hesaplanan **işletim eşiği**; ön kayıt dışıdır,
  final ölçümü yoktur. Ölçüm: reports/model_search/v3_operational.json.

Çalıştırma: uv run python scripts/register_v3.py
"""

from __future__ import annotations

import json
import time

from adapt_vision.config import get_settings
from adapt_vision.evaluation.model_search import evaluate_cell, labelled
from adapt_vision.execution.worker import analyzer_paths
from adapt_vision.files import write_json_atomic
from adapt_vision.vision import registry
from adapt_vision.vision.analyzer import Analyzer
from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder, features_for, fit

CANDIDATE = "pc256"
OPERATIONAL = ("metal_nut",)
KEYS = ("auroc", "n", "n_anomalous", "n_normal")
THRESHOLD_KEYS = ("balanced_accuracy", "accuracy", "precision", "recall", "specificity", "f1",
                  "always_defect_accuracy")


def summarize(cell: dict) -> dict:
    conf, m = cell["dev_confirm"], cell["confirm_at_youden"]
    return {**{k: conf[k] for k in KEYS}, **{k: m[k] for k in THRESHOLD_KEYS},
            "auroc_ci95": [conf["auroc_ci95"]["low"], conf["auroc_ci95"]["high"]]}


def main() -> None:
    settings = get_settings()
    root = settings.project_root
    paths = analyzer_paths(settings)
    search = json.loads((root / "reports/model_search/v3_search.json").read_text("utf-8"))
    final = json.loads((root / "docs/results/final_v3.json").read_text("utf-8"))
    final_by_cat = {i["category"]: i for i in final["items"] if i["model"] == CANDIDATE}

    operational_file = root / "reports/model_search/v3_operational.json"
    operational = (json.loads(operational_file.read_text("utf-8"))
                   if operational_file.is_file() else {"cells": []})
    have = {c["category"] for c in operational["cells"]}
    analyzer = Analyzer(paths)
    encoder = PatchCoreEncoder(CANDIDATES[CANDIDATE])
    for category in OPERATIONAL:
        if category in have:
            continue
        t0 = time.perf_counter()
        model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir)

        def scorer(path, _model=model):
            analyzer.guard.assert_research_access(path)
            return _model.score(features_for(encoder, path, paths.cache_dir))[0]

        cell = evaluate_cell(CANDIDATE, category, scorer, list(model.reference_scores),
                             labelled(analyzer.guard, category, "dev_search"),
                             labelled(analyzer.guard, category, "dev_confirm"),
                             time.perf_counter() - t0)
        operational["cells"].append({**cell, "note": "işletim eşiği; ön kayıt dışı (DEC-010 "
                                     "aramasında yoktu), final ölçümü yok"})
        write_json_atomic(operational, operational_file)
        print(f"{category}: dev_search AUROC {cell['dev_search']['auroc']:.3f} · dev_confirm "
              f"dengeli doğruluk {cell['confirm_at_youden']['balanced_accuracy']:.3f}")

    thresholds = {}
    for cell in [c for c in search["cells"] if c["candidate"] == CANDIDATE]:
        category = cell["category"]
        entry = {"value": cell["thresholds"]["youden_dev_search"],
                 "source": "dev_search_youden", "preregistered": "DEC-010",
                 "dev_confirm": summarize(cell)}
        if category in final_by_cat:
            f = final_by_cat[category]
            entry["final"] = {"run_id": final["run_id"], "auroc": f["image"]["auroc"],
                              "n": f["image"]["n"],
                              **{k: f["at_youden"][k] for k in THRESHOLD_KEYS}}
        else:
            entry["final_note"] = ("Bu kategorinin final testi DEC-008'de v1 ile bir kez "
                                   "açıldı; v3 için final sonucu yoktur.")
        thresholds[category] = entry
    for cell in operational["cells"]:
        thresholds[cell["category"]] = {
            "value": cell["thresholds"]["youden_dev_search"],
            "source": "dev_search_youden_operational", "preregistered": None,
            "dev_confirm": summarize(cell),
            "final_note": "İşletim eşiği: ön kayıt dışı, final ölçümü yok."}

    data = registry.load()
    if "v3" not in data["versions"]:
        registry.register_patchcore(
            "v3", CANDIDATE, thresholds,
            "PatchCore 256 (WideResNet-50, DEC-010); eşik dev_search'te kalibre", paths)
        print("Kayda eklendi: v3")
    result = registry.promote("v3", analyzer_factory=None)
    print(f"Etkin sürüm: {result['from']} → {result['to']} · banka içerik özeti doğrulandı: "
          f"{result['ok']} ({', '.join(result['checked'])})")


if __name__ == "__main__":
    main()
