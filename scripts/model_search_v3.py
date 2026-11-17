"""DEC-010 aday araması: v1 + pc224 / pc256 / pc320 × 6 kategori (yalnız geliştirme bölmeleri).

Çalıştırma:  uv run python scripts/model_search_v3.py
Çıktı:       reports/model_search/v3_search.json (hücre bittikçe yazılır; yeniden başlatınca kalan
             hücrelerden devam eder). final_test'e dokunulmaz: SplitGuard zaten reddeder.
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime

from adapt_vision.config import get_settings
from adapt_vision.evaluation.model_search import (
    CANDIDATE_ORDER,
    CATEGORIES,
    choose,
    evaluate_cell,
    labelled,
)
from adapt_vision.execution.worker import analyzer_paths
from adapt_vision.files import write_json_atomic
from adapt_vision.vision.analyzer import Analyzer
from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder, features_for, fit

OUT = get_settings().project_root / "reports" / "model_search" / "v3_search.json"


def log(message: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}", flush=True)


def main(only: list[str]) -> None:
    settings = get_settings()
    paths = analyzer_paths(settings)
    analyzer = Analyzer(paths)
    guard = analyzer.guard
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"cells": []}
    done = {(c["candidate"], c["category"]) for c in state["cells"]}
    candidates = [c for c in CANDIDATE_ORDER if not only or c in only]
    for candidate in candidates:
        encoder = PatchCoreEncoder(CANDIDATES[candidate]) if candidate != "v1" else None
        for category in CATEGORIES:
            if (candidate, category) in done:
                continue
            search_rows = labelled(guard, category, "dev_search")
            confirm_rows = labelled(guard, category, "dev_confirm")
            t0 = time.perf_counter()
            if candidate == "v1":
                bank = analyzer.bank_for(category)
                reference = list(bank.reference_scores)

                def scorer(path, _category=category):
                    return analyzer.score_map(path, _category, 64)[0]
            else:
                model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir,
                            progress=lambda i, n, tag=f"{candidate}/{category}": log(
                                f"  {tag} banka {i}/{n}"))
                reference = list(model.reference_scores)

                def scorer(path, _model=model, _encoder=encoder):
                    guard.assert_research_access(path)
                    return _model.score(features_for(_encoder, path, paths.cache_dir))[0]
            fit_seconds = time.perf_counter() - t0
            cell = evaluate_cell(candidate, category, scorer, reference, search_rows,
                                 confirm_rows, fit_seconds)
            state["cells"].append(cell)
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            state["selection"] = choose(state["cells"])
            write_json_atomic(state, OUT)
            ba = cell["confirm_at_youden"]["balanced_accuracy"]
            log(f"{candidate}/{category}: dev_search AUROC {cell['dev_search']['auroc']:.3f} · "
                f"dev_confirm AUROC {cell['dev_confirm']['auroc']:.3f} · dengeli doğruluk "
                f"{ba:.3f} · {cell['ms_per_image']} ms/görüntü · kurulum {cell['fit_seconds']} sn")
    log(f"Seçim: {state.get('selection')}")


if __name__ == "__main__":
    main(sys.argv[1:])
