"""notebooks/colab_baseline.ipynb dosyasını üretir (hücre kaynağı tek yerde tutulur)."""

import json
from pathlib import Path

SETUP = r'''import importlib
import os
import re
import shutil
import subprocess
import sys
from getpass import getpass

from google.colab import drive

REPO = "cansukalkan/adapt-vision-ai"
REPO_DIR = "/content/adapt-vision-ai"
DRIVE = "/content/drive/MyDrive/adapt-vision"
BUNDLE_ZIP = f"{DRIVE}/bundles/research_split_mvtec3_v1.zip"
print("Python", sys.version)

drive.mount("/content/drive")
assert os.path.isfile(BUNDLE_ZIP), f"Önce paketi Drive'a yükleyin: {BUNDLE_ZIP}"
# Her çalıştırmada temiz klon: eski bir oturumdaki bayat kod asla kullanılmaz.
shutil.rmtree(REPO_DIR, ignore_errors=True)
# Özel depo: salt okunur token sorulur, ekranda görünmez ve kaydedilmez.
token = getpass("GitHub token (salt okunur): ").strip()
url = f"https://{token}@github.com/{REPO}.git"
del token
clone = subprocess.run(["git", "clone", "-q", url, REPO_DIR], capture_output=True, text=True)
del url
if clone.returncode != 0:
    safe = re.sub(r"https://[^@\s]+@", "https://***@", clone.stderr)
    raise RuntimeError("Klonlama başarısız (token/izinleri kontrol edin):\n" + safe)
subprocess.run(["git", "-C", REPO_DIR, "remote", "set-url", "origin",
                f"https://github.com/{REPO}.git"], check=True)
commit = subprocess.run(["git", "-C", REPO_DIR, "rev-parse", "--short", "HEAD"],
                        capture_output=True, text=True, check=True).stdout.strip()
print("Depo commit:", commit)

# Colab'ın önceden kurulu torch/torchvision'ı korunur; yalnız proje + anomalib kurulur.
pip = [sys.executable, "-m", "pip", "install", "-q"]
subprocess.run([*pip, REPO_DIR, "anomalib==2.7.0"], check=True)
# Aynı sürüm numarası önceden kuruluysa pip atlayabilir: proje kodu zorla yenilenir.
subprocess.run([*pip, "--force-reinstall", "--no-deps", REPO_DIR], check=True)
for module in [m for m in sys.modules if m == "adapt_vision" or m.startswith("adapt_vision.")]:
    del sys.modules[module]
os.chdir(REPO_DIR)
importlib.invalidate_caches()
adapt_vision = importlib.import_module("adapt_vision")
for required in ("adapt_vision.data.bundle", "adapt_vision.execution.baseline",
                 "adapt_vision.vision.patchcore"):
    importlib.import_module(required)  # eksik modül varsa burada, açık biçimde düşer
print("adapt_vision", adapt_vision.__version__, "kuruldu:", adapt_vision.__file__)
'''

EXTRACT = r'''import shutil
from pathlib import Path

from adapt_vision.data.bundle import extract_bundle

LOCAL_ZIP = Path("/content/research.zip")
shutil.copy(BUNDLE_ZIP, LOCAL_ZIP)  # Drive'dan okumaktan çok daha hızlı
contents = extract_bundle(LOCAL_ZIP, Path("/content/bundle"))
print("Paket doğrulandı:", len(contents.manifest.entries), "dosya")
print(contents.index.groupby(["category", "split"]).size().unstack())
'''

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
