"""notebooks/colab_sprint3.ipynb dosyasını üretir (Sprint 3: ana koşular + pilot)."""

import json
from pathlib import Path

from colab_common import EXTRACT, SETUP

ASSETS = r'''import hashlib
import tarfile
import urllib.request
import zipfile

from adapt_vision.execution.experiment import ModelAssets, image_files
from adapt_vision.vision.embedding import ImageEmbedder

ASSET_DIR = Path("/content/assets")
ASSET_DIR.mkdir(exist_ok=True)
TEACHER_URL = ("https://github.com/open-edge-platform/anomalib/releases/download/"
               "efficientad_pretrained_weights/efficientad_pretrained_weights.zip")
IMAGENETTE_URL = "https://s3.amazonaws.com/fast-ai-imageclas/imagenette2.tgz"


def fetch(url, dest):
    if not dest.exists():
        urllib.request.urlretrieve(url, dest)
    return dest


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


with zipfile.ZipFile(fetch(TEACHER_URL, ASSET_DIR / "efficientad_weights.zip")) as zf:
    zf.extractall(ASSET_DIR)
TEACHER_DIR = next(ASSET_DIR.rglob("pretrained_teacher_small.pth")).parent
for size in ("small", "medium"):
    print("teacher", size, sha256(TEACHER_DIR / f"pretrained_teacher_{size}.pth"))
tgz = fetch(IMAGENETTE_URL, ASSET_DIR / "imagenette2.tgz")
if not (ASSET_DIR / "imagenette2").exists():
    with tarfile.open(tgz) as tf:
        tf.extractall(ASSET_DIR, filter="data")
PENALTY = image_files(ASSET_DIR / "imagenette2" / "train")
print("imagenette2.tgz", sha256(tgz), "· ceza görüntüsü:", len(PENALTY))
assets = ModelAssets(teacher_dir=TEACHER_DIR, penalty_paths=tuple(PENALTY))
embedder = ImageEmbedder(pre_trained=True)
'''

MAIN = r'''import pandas as pd
import torch

from adapt_vision.data.corruptions import dev_conditions
from adapt_vision.execution.catalog import initial_config
from adapt_vision.execution.experiment import run_or_resume

assert torch.cuda.is_available(), "Runtime > Change runtime type > GPU seçin"
OUT = Path(DRIVE) / "runs" / "sprint3_main_seed0"
rows = []
for family in ("classic", "patchcore", "efficientad"):
    for category in ("tile", "capsule", "metal_nut"):
        m = run_or_resume(contents, category=category, config=initial_config(family), seed=0,
                          out_dir=OUT / family / category, conditions=dev_conditions(),
                          assets=assets, embedder=embedder)
        r = m["results"]
        ci = r["clean"].get("image_auroc_ci") or {}
        rows.append({
            "family": family, "category": category, "clean_auroc": r["clean"]["image_auroc"],
            "ci_low": ci.get("low"), "ci_high": ci.get("high"),
            "clean_auprc": r["clean"].get("image_auprc"),
            "pixel_auroc": r["clean"].get("pixel_auroc"), "aupro": r["clean"].get("aupro"),
            **{f"auroc_{n}": v["image_auroc"] for n, v in r.items() if n != "clean"},
            "gpu_s": m["resources"]["gpu_seconds"],
            "peak_vram_gb": (m["resources"]["peak_vram_bytes"] or 0) / 1e9,
        })
        print(family, category, "tamam:", round(r["clean"]["image_auroc"], 4))
main = pd.DataFrame(rows)
main.to_csv(OUT / "main_summary.csv", index=False)
main.round(4)
'''

PILOT = r'''from adapt_vision.evaluation.feasibility import MatrixSpec, estimate_matrix
from adapt_vision.execution.catalog import build_catalog_v1
from adapt_vision.execution.pilot import run_pilot

PILOT_OUT = Path(DRIVE) / "runs" / "sprint3_pilot_capsule_seed0"
pilot = run_pilot(contents, category="capsule", catalog=build_catalog_v1(),
                  families=("patchcore", "efficientad"), seed=0, out_dir=PILOT_OUT,
                  conditions=dev_conditions(), assets=assets, embedder=embedder,
                  ead_step_grid=(2500, 5000))
print(estimate_matrix(pilot, MatrixSpec()).round(3).to_string())
pilot.round(4)
'''

cells = [
    ("markdown", """# ADAPT-Vision AI — Sprint 3: model aileleri, bozulmalar ve pilot (dev_search)

**Ne yapar:**
1. Paketi açar ve hash'lerini doğrular.
2. EfficientAD teacher ağırlıklarını ve Imagenette ceza görüntülerini indirir;
   SHA-256'larını yazdırır.
3. **Ana koşular:** klasik referans, PatchCore ve EfficientAD × 3 kategori.
   Her koşu temiz koşulu ve 6 dev bozulma koşulunu kapsar.
4. **Pilot:** capsule'da katalogdaki her pahalı eylem bir kez koşulur, ayrıca
   EfficientAD adım ızgarası ölçülür. Ardından matris fizibilitesi hesaplanır.

- Yalnız `dev_search` kullanılır. `dev_confirm` ve görülmemiş şiddet (3) kullanılmaz (needs §12.4).
- Oturum koparsa **Run all** yeniden çalıştırılabilir: tamamlanan koşular Drive'dan yüklenir.
- Süre tahmini: ana koşular ~45 dk, pilot ~1,5 saat (T4).

**Önkoşul:** `research_split_mvtec3_v1.zip` → Drive `adapt-vision/bundles/`.
**Çalışma zamanı:** T4 GPU.
"""),
    ("code", SETUP),
    ("code", EXTRACT),
    ("code", ASSETS),
    ("code", MAIN),
    ("code", PILOT),
    ("markdown", """## Sonraki adım

Claude'a şunları iletin:
1. Ana tablo (`main_summary.csv`);
2. Fizibilite tablosu;
3. Pilot tablosu (`sprint3_pilot_capsule_seed0/pilot_costs.csv`);
4. ASSETS hücresinin yazdırdığı SHA-256 satırları.

Bunlarla DEC-003 (katalog dondurma, bütçe, toleranslar) yazılacak.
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
    out = Path(__file__).resolve().parents[1] / "notebooks" / "colab_sprint3.ipynb"
    out.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\n")
    print(out.name, len(nb["cells"]), "hücre")
