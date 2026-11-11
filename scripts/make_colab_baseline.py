"""notebooks/colab_baseline.ipynb dosyasını üretir (hücre kaynağı tek yerde tutulur)."""

import json
from pathlib import Path

from colab_common import EXTRACT, SETUP

RUN = r'''import pandas as pd
import torch

from adapt_vision.execution.baseline import run_baseline
from adapt_vision.vision.patchcore import PatchCoreConfig

assert torch.cuda.is_available(), "Runtime > Change runtime type > GPU seçin"
OUT = Path(DRIVE) / "runs" / "baseline_patchcore_seed0"
rows = []
for category in ("tile", "capsule", "metal_nut"):
    m = run_baseline(contents, category=category, config=PatchCoreConfig(), seed=0,
                     out_dir=OUT / category)
    rows.append({k: m[k] for k in ("category", "image_auroc", "n_pos", "n_neg", "n_train",
                                    "memory_bank_size", "fit_seconds", "predict_seconds")})
    print(category, "tamam:", round(m["image_auroc"], 4))
summary = pd.DataFrame(rows)
summary.to_csv(OUT / "summary.csv", index=False)
summary
'''

cells = [
    ("markdown", """# ADAPT-Vision AI — Sprint 2 PatchCore Baseline (dev_search)

**Ne yapar:** Araştırma paketini açar ve hash'lerini doğrular; her kategori için PatchCore'u
`train` üzerinde kurar ve **yalnız `dev_search`** üzerinde değerlendirir.

- Paket **final test içermez**; `dev_confirm` bu aşamada hiç kullanılmaz (needs §12.4).
- Bu sayılar **geliştirme** sonuçlarıdır, tezin final sonucu değildir.

**Önkoşul:** `research_split_mvtec3_v1.zip` → Google Drive `adapt-vision/bundles/` klasöründe.
**Çalışma zamanı:** `Runtime > Change runtime type > T4 GPU`.
"""),
    ("code", SETUP),
    ("code", EXTRACT),
    ("code", RUN),
    ("markdown", """## Sonraki adım

Son hücredeki tabloyu (veya Drive'daki `adapt-vision/runs/baseline_patchcore_seed0/summary.csv`)
Claude'a iletin; sonuçlar `docs/scrum/sprint-2/baseline_results.md` dosyasına işlenecek.
"""),
]


def _cell(i: int, kind: str, src: str) -> dict:
    cell = {"cell_type": kind, "id": f"cell-{i}", "metadata": {},
            "source": src.strip("\n").splitlines(keepends=True)}
    if kind == "code":
        cell.update(execution_count=None, outputs=[])
    return cell


if __name__ == "__main__":
    for kind, src in cells:
        if kind == "code":
            compile(src, "cell", "exec")  # sözdizimi hatalı notebook üretilmez
    nb = {"cells": [_cell(i, k, s) for i, (k, s) in enumerate(cells)],
          "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                       "kernelspec": {"display_name": "Python 3", "name": "python3"},
                       "language_info": {"name": "python"}},
          "nbformat": 4, "nbformat_minor": 5}
    out = Path(__file__).resolve().parents[1] / "notebooks" / "colab_baseline.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\n")
    print(out.name, len(nb["cells"]), "hücre")
