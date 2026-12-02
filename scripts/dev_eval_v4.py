"""DEC-013 geliştirme ölçümü: dondurulmuş v3 (pc256) × 9 yeni ürün (yalnız dev_search/dev_confirm).

Model ya da yapılandırma değişmez; her ürün için banka train'den kurulur, eşik dev_search'te
Youden kuralıyla seçilir (DEC-010 §4 ile aynı). final_test'e dokunulmaz (SplitGuard reddeder).

Çalıştırma:  uv run python scripts/dev_eval_v4.py
Çıktı:       reports/model_search/v4_dev.json (ürün bittikçe yazılır; yeniden başlatınca devam eder)
"""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime

from adapt_vision.config import get_settings
from adapt_vision.evaluation.model_search import evaluate_cell, labelled
from adapt_vision.execution.worker import analyzer_paths
from adapt_vision.files import write_json_atomic
from adapt_vision.vision.analyzer import Analyzer
from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder, features_for, fit

CATEGORIES = ("bottle", "cable", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "toothbrush", "transistor")
OUT = get_settings().project_root / "reports" / "model_search" / "v4_dev.json"


def main() -> None:
    paths = analyzer_paths(get_settings())
    analyzer = Analyzer(paths)
    encoder = PatchCoreEncoder(CANDIDATES["pc256"])
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {
        "decision": "DEC-013", "candidate": "pc256", "cells": []}
    done = {c["category"] for c in state["cells"]}
    for category in CATEGORIES:
        if category in done:
            continue
        t0 = time.perf_counter()
        model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir)

        def scorer(path, _model=model):
            analyzer.guard.assert_research_access(path)  # final test → hata
            return _model.score(features_for(encoder, path, paths.cache_dir))[0]

        cell = evaluate_cell("pc256", category, scorer, list(model.reference_scores),
                             labelled(analyzer.guard, category, "dev_search"),
                             labelled(analyzer.guard, category, "dev_confirm"),
                             time.perf_counter() - t0)
        cell["bank_key"] = model.meta["key"]
        state["cells"].append(cell)
        state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
        write_json_atomic(state, OUT)
        m = cell["confirm_at_youden"]
        print(f"{category:11} dev_search AUROC {cell['dev_search']['auroc']:.3f} · dev_confirm "
              f"AUROC {cell['dev_confirm']['auroc']:.3f} · dengeli doğruluk "
              f"{m['balanced_accuracy']:.3f} · {cell['fit_seconds']} sn", flush=True)


if __name__ == "__main__":
    main()
