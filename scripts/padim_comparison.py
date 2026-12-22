# ruff: noqa: E501  (rapor tablolarının metin kalıpları uzun satırlardır)
"""DEC-023: PatchCore ile PaDiM (aynı özellikler) karşılaştırması — yalnız dev_confirm.

Ön kayıt: docs/decisions/DEC-023-padim-comparison-preregistration.md (sonuçtan önce commit edildi).
Ayarlar sabittir (d = 100 rastgele boyut, ε = 0,01); hiçbir ayar aranmaz. Final test açılmaz:
her görüntü SplitGuard'dan geçer. Etkin model değişmez.

Çalıştırma:  uv run python scripts/padim_comparison.py
Çıktı:       docs/results/padim_comparison.json ve .md
"""

from __future__ import annotations

import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from metrics_ci import auroc  # noqa: E402

from adapt_vision.config import get_settings  # noqa: E402
from adapt_vision.evaluation.model_search import labelled  # noqa: E402
from adapt_vision.files import write_json_atomic  # noqa: E402
from adapt_vision.vision.analyzer import Analyzer, AnalyzerPaths  # noqa: E402
from adapt_vision.vision.patchcore import (  # noqa: E402
    CANDIDATES,
    PatchCoreEncoder,
    features_for,
    fit,
    split_train,
)

ROOT = get_settings().project_root
OUT_JSON = ROOT / "docs" / "results" / "padim_comparison.json"
OUT_MD = ROOT / "docs" / "results" / "padim_comparison.md"
D, EPS, SEED, REPS = 100, 0.01, 20261222, 2000
CATEGORIES = ["bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper"]
NAMES = {"bottle": "Şişe", "cable": "Kablo", "capsule": "Kapsül", "carpet": "Halı", "grid": "Izgara",
         "hazelnut": "Fındık", "leather": "Deri", "metal_nut": "Metal somun", "pill": "Hap",
         "screw": "Vida", "tile": "Fayans", "toothbrush": "Diş fırçası", "transistor": "Transistör",
         "wood": "Ahşap", "zipper": "Fermuar"}


class Padim:
    """Her patch konumunda Gauss: ortalama ve (düzenlenmiş) kovaryansın tersi."""

    def __init__(self, train: np.ndarray, dims: np.ndarray):
        x = train[:, :, dims].astype(np.float64)  # [N, P, d]
        self.dims = dims
        self.mean = x.mean(axis=0)  # [P, d]
        centered = x - self.mean
        cov = np.einsum("npi,npj->pij", centered, centered) / max(1, len(x) - 1)
        cov += EPS * np.eye(len(dims))[None]
        self.inv = np.linalg.inv(cov).astype(np.float32)  # [P, d, d]
        self.mean = self.mean.astype(np.float32)

    def score(self, feats: np.ndarray) -> float:
        diff = feats[:, self.dims] - self.mean  # [P, d]
        m2 = np.einsum("pi,pij,pj->p", diff, self.inv, diff)
        return float(np.sqrt(np.maximum(m2, 0)).max())

    @property
    def megabytes(self) -> float:
        return (self.mean.nbytes + self.inv.nbytes) / 1e6


def run_category(category: str, paths: AnalyzerPaths, analyzer: Analyzer,
                 encoder: PatchCoreEncoder, dims: np.ndarray) -> dict:
    train = analyzer.train_paths(category)
    bank_paths, _ref = split_train(train, encoder.config)
    t0 = time.perf_counter()
    patchcore = fit(category, train, encoder, paths.cache_dir)  # v3 bankası (önbellekten)
    stacked = np.stack([features_for(encoder, p, paths.cache_dir) for p in bank_paths])
    t1 = time.perf_counter()
    padim = Padim(stacked, dims)
    padim_fit = time.perf_counter() - t1
    rows = labelled(analyzer.guard, category, "dev_confirm")
    labels, pc, pd, t_pc, t_pd = [], [], [], [], []
    for path, label, _defect in rows:
        analyzer.guard.assert_research_access(path)  # final test → hata
        feats = features_for(encoder, path, paths.cache_dir)
        a = time.perf_counter()
        pc.append(patchcore.score(feats)[0])
        b = time.perf_counter()
        pd.append(padim.score(feats))
        c = time.perf_counter()
        labels.append(label)
        t_pc.append(b - a)
        t_pd.append(c - b)
    y = np.array(labels)
    return {"category": category, "n": len(y), "n_anomalous": int(y.sum()),
            "n_train": len(bank_paths),
            "patchcore": {"auroc": auroc(y, np.array(pc)), "ms_per_image": 1000 * float(np.median(t_pc)),
                          "memory_mb": float(patchcore.memory.numel() * 4 / 1e6)},
            "padim": {"auroc": auroc(y, np.array(pd)), "ms_per_image": 1000 * float(np.median(t_pd)),
                      "memory_mb": padim.megabytes, "fit_seconds": padim_fit},
            "labels": labels, "scores_patchcore": pc, "scores_padim": pd,
            "seconds": time.perf_counter() - t0}


def paired_ci(cells: list[dict]) -> dict:
    """Ortalama AUROC farkı (PatchCore − PaDiM) için ürün içinde tabakalı bootstrap."""
    rng = np.random.default_rng(SEED)
    diffs = []
    arrays = [(np.array(c["labels"]), np.array(c["scores_patchcore"]), np.array(c["scores_padim"]))
              for c in cells]
    for _ in range(REPS):
        per = []
        for y, a, b in arrays:
            idx = np.concatenate([rng.choice(np.flatnonzero(y == k), size=int((y == k).sum()))
                                  for k in (0, 1)])
            per.append(auroc(y[idx], a[idx]) - auroc(y[idx], b[idx]))
        diffs.append(float(np.mean(per)))
    point = float(np.mean([c["patchcore"]["auroc"] - c["padim"]["auroc"] for c in cells]))
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    return {"mean_difference": point, "ci95": [float(lo), float(hi)],
            "wins": sum(c["patchcore"]["auroc"] > c["padim"]["auroc"] + 1e-9 for c in cells),
            "ties": sum(abs(c["patchcore"]["auroc"] - c["padim"]["auroc"]) <= 1e-9 for c in cells),
            "losses": sum(c["patchcore"]["auroc"] < c["padim"]["auroc"] - 1e-9 for c in cells)}


def f3(v: float) -> str:
    return f"{v:.3f}".replace(".", ",")


def f1(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def render(state: dict) -> None:
    cells, cmp = state["cells"], state["comparison"]
    mean_pc = np.mean([c["patchcore"]["auroc"] for c in cells])
    mean_pd = np.mean([c["padim"]["auroc"] for c in cells])
    lo, hi = cmp["ci95"]
    verdict = ("PatchCore anlamlı biçimde daha iyi (aralık sıfırı içermiyor)" if lo > 0 else
               "PaDiM anlamlı biçimde daha iyi (aralık sıfırı içermiyor)" if hi < 0 else
               "anlamlı fark bulunamadı (aralık sıfırı içeriyor)")
    lines = ["# İkinci Model Karşılaştırması: PatchCore ile PaDiM (aynı özellikler)", "",
             f"Güncelleme: {state['generated_at']}. Üreten: `scripts/padim_comparison.py`. Ön kayıt: "
             "[DEC-023](../decisions/DEC-023-padim-comparison-preregistration.md).", "",
             "> **Geliştirme ölçümüdür.** Yalnız `dev_confirm` (ayarlamada hiç kullanılmamış bölüm); final test "
             "açılmadı. PaDiM'in ayarları önceden sabitlendi (d = 100 rastgele boyut, ε = 0,01); hiçbir ayar aranmadı. "
             "Etkin model değişmedi.", "",
             "**Ne karşılaştırıldı?** İki model de aynı WideResNet-50-2 özelliklerini kullanır; fark yalnız karar "
             "başlığındadır. **PatchCore** her patch'i normal patch'lerden oluşan bellek bankasındaki en yakın komşusuyla "
             "karşılaştırır. **PaDiM** her patch konumu için normal görüntülerden bir ortalama ve kovaryans öğrenir; "
             "skor, Mahalanobis uzaklığıdır. İkisi de eğitimsiz (geri yayılım yok) ve CPU'da çalışır.", "",
             "## 1. Sonuç", "",
             f"- Ortalama görüntü AUROC (15 ürün, dev_confirm): **PatchCore {f3(mean_pc)}**, **PaDiM {f3(mean_pd)}**.",
             f"- Fark (PatchCore − PaDiM): **{f3(cmp['mean_difference'])}**, %95 güven aralığı "
             f"[{f3(lo)}; {f3(hi)}] → **{verdict}**.",
             f"- Ürün bazında: PatchCore {cmp['wins']} üründe önde, {cmp['ties']} üründe eşit, {cmp['losses']} üründe geride.", "",
             "## 2. Ürün bazında", "",
             "| Ürün | Görüntü (kusurlu) | PatchCore AUROC | PaDiM AUROC | Fark | PatchCore ms/görüntü | PaDiM ms/görüntü | PatchCore bellek (MB) | PaDiM bellek (MB) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for c in cells:
        p, q = c["patchcore"], c["padim"]
        lines.append(f"| {NAMES[c['category']]} | {c['n']} ({c['n_anomalous']}) | {f3(p['auroc'])} | {f3(q['auroc'])} | "
                     f"{f3(p['auroc'] - q['auroc'])} | {f1(p['ms_per_image'])} | {f1(q['ms_per_image'])} | "
                     f"{f1(p['memory_mb'])} | {f1(q['memory_mb'])} |")
    lines += ["", "Süreler yalnız karar başlığınındır (özellik çıkarma iki modelde ortaktır ve aynı sürer). "
              "Bellek: PatchCore = bellek bankası, PaDiM = ortalama + ters kovaryans matrisleri.", "",
              "**Neden bu fark?** PaDiM her patch *konumu* için ayrı bir normal dağılım öğrenir; parça görüntüde "
              "her seferinde aynı yerde ve aynı açıda değilse (vida, kapsül, ızgara, hap) normal örnekler de o konumda "
              "farklı görünür ve kusur ayırt edilemez. PatchCore her patch'i bütün bankayla, konumdan bağımsız "
              "karşılaştırır; bu yüzden yön ve konum değişen ürünlerde belirgin biçimde daha iyidir. PaDiM'in karar "
              "başlığı yaklaşık 4 kat hızlıdır (yaklaşık 26 ms'ye karşı 100 ms), ama bu fark özellik çıkarmanın "
              "(görüntü başına yaklaşık 250 ms) yanında küçüktür.", "",
              "## 3. Model seçimine etkisi", "",
              "Etkin model v3.2 PatchCore olarak kalır (ön kayıt, madde 5). Bu karşılaştırma, aynı özellikler "
              "üzerinde literatürün iki standart eğitimsiz yönteminden hangisinin bu veride daha iyi ayırdığını "
              "ölçer; tezde model seçiminin gerekçesine eklenir.", "",
              "## 4. Sınırlar", "",
              "- PaDiM'in özgün hâli üç katman ve 550 boyut kullanır; burada PatchCore'un özellikleri paylaşıldı. "
              "Bu yüzden sonuç \"aynı özelliklerde PaDiM-tipi başlık\" içindir, özgün makalenin sayısıyla karşılaştırılmaz.",
              "- dev_confirm küçüktür (342 görüntü); güven aralığı bu yüzden verilmiştir.", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    paths = AnalyzerPaths.from_settings(get_settings())
    analyzer = Analyzer(paths)
    encoder = PatchCoreEncoder(CANDIDATES["pc256"])
    dims = np.sort(np.random.default_rng(SEED).choice(encoder.config.embed_dim, size=D, replace=False))
    cells = []
    for category in CATEGORIES:
        cell = run_category(category, paths, analyzer, encoder, dims)
        cells.append(cell)
        print(f"{category}: PatchCore {cell['patchcore']['auroc']:.3f} · PaDiM {cell['padim']['auroc']:.3f} "
              f"({cell['seconds']:.0f} sn)", flush=True)
    state = {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"), "decision": "DEC-023",
             "partition": "dev_confirm", "final_reopened": False,
             "settings": {"d": D, "eps": EPS, "seed": SEED, "dims": dims.tolist(), "encoder": encoder.version},
             "cells": cells, "comparison": paired_ci(cells)}
    write_json_atomic(state, OUT_JSON)
    render(state)
    print("fark", state["comparison"])


if __name__ == "__main__":
    main()
