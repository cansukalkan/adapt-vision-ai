# ruff: noqa: E501  (rapor tablolarının metin kalıpları uzun satırlardır)
"""Genişletilmiş metrikler (Öncelik 1): görüntü ve piksel düzeyi, final yeniden AÇILMADAN.

İki kısım:

A) Final, görüntü düzeyi (15 ürün, v3/pc256; kapsül/fayans/fermuar DEC-014 ikinci değerlendirme). Model çalıştırılmaz: final çalışmalarının kayıtlı
   görüntü skorları (`docs/results/final_v3_raw.json`, `final_v4_raw.json`; `adapt final report`
   ile tekil `final_runs` kayıtlarından üretildi) okunur. Eşik, geliştirmede (dev_search, Youden)
   seçilip dondurulmuş eşiktir (`configs/models/registry.json`); final verisinde eşik seçilmez.
   Hesaplanan karışıklık matrisi kayıttakiyle birebir aynı olmalıdır; değilse betik durur.
   F1-max eşiği final verisinde seçtiği için yalnız üst sınır olarak raporlanır.

B) dev_confirm, piksel düzeyi (15 ürün). Final ısı haritaları saklanmadığından piksel metrikleri
   finalde hesaplanamaz (hesaplamak finali ikinci kez açmak olurdu). Bunun yerine ayarlamada hiç
   kullanılmamış dev_confirm bölmesi ölçülür; MVTec maskeleriyle P-AUROC, P-AP, P-F1max, AUPRO.
   Harita, arayüzdeki ısı haritasıyla aynı yolla üretilir: patch ızgarası → 256 × 256 (bilineer)
   → σ = 4 Gauss. Final görüntüsüne erişim SplitGuard ile reddedilir.

Çalıştırma:  uv run python scripts/extended_metrics.py           (B kısmı ürün bittikçe yazılır)
             uv run python scripts/extended_metrics.py --render  (yalnız raporu yeniden üret)
Çıktı:       docs/results/metrics_extended.json ve .md
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from adapt_vision.config import get_settings
from adapt_vision.evaluation.dev_eval import _mask
from adapt_vision.evaluation.metrics import f1_max, image_metrics, pixel_metrics, threshold_metrics
from adapt_vision.evaluation.model_search import labelled
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
OUT_JSON = ROOT / "docs" / "results" / "metrics_extended.json"
OUT_MD = ROOT / "docs" / "results" / "metrics_extended.md"
REGISTRY = ROOT / "configs" / "models" / "registry.json"
FINAL_FILES = [ROOT / "docs" / "results" / "final_v3_raw.json",
               ROOT / "docs" / "results" / "final_v4_raw.json",
               ROOT / "docs" / "results" / "final_v5_raw.json"]  # DEC-014: ikinci değerlendirme
SECOND_EVALUATION = {"capsule", "tile", "zipper"}
PIXEL_SIZE = 256
SMOOTH_SIGMA = 4.0  # arayüz ısı haritasıyla aynı (patchcore_case.SMOOTH_SIGMA)
NAMES = {"bottle": "Şişe", "cable": "Kablo", "capsule": "Kapsül", "carpet": "Halı", "grid": "Izgara",
         "hazelnut": "Fındık", "leather": "Deri", "metal_nut": "Metal somun", "pill": "Hap",
         "screw": "Vida", "tile": "Fayans", "toothbrush": "Diş fırçası", "transistor": "Transistör",
         "wood": "Ahşap", "zipper": "Fermuar"}


def thresholds() -> dict[str, float]:
    reg = json.loads(REGISTRY.read_text(encoding="utf-8"))
    return {c: v["value"] for c, v in reg["versions"][reg["active"]]["thresholds"].items()}


# ---- A) final, görüntü düzeyi (kayıtlı skorlardan) -----------------------------------------
def final_image_rows(thr: dict[str, float]) -> list[dict]:
    rows = []
    for file in FINAL_FILES:
        raw = json.loads(file.read_text(encoding="utf-8"))
        for item in raw["items"]:
            if item["model"] != "pc256":
                continue
            category = item["category"]
            labels = [int(s["y"]) for s in item["scores"]]
            scores = [float(s["s"]) for s in item["scores"]]
            frozen = thr[category]
            if abs(frozen - item["at_youden"]["threshold"]) > 1e-6:
                raise SystemExit(f"{category}: kayıt eşiği ile final paketindeki eşik farklı")
            at = threshold_metrics(labels, scores, frozen)
            if at["confusion"] != item["at_youden"]["confusion"]:
                raise SystemExit(f"{category}: karışıklık matrisi final kaydıyla uyuşmuyor")
            img = image_metrics(labels, scores)
            by_defect = {}
            for defect in sorted({x["defect"] for x in item["scores"] if int(x["y"]) == 1}):
                hits = [float(x["s"]) >= frozen for x in item["scores"]
                        if int(x["y"]) == 1 and x["defect"] == defect]
                by_defect[defect] = {"n": len(hits), "caught": sum(hits),
                                     "recall": sum(hits) / len(hits)}
            rows.append({
                "category": category, "run_id": raw["run_id"], "n": img["n"],
                "n_anomalous": img["n_anomalous"], "n_normal": img["n_normal"],
                "auroc": img["auroc"], "aupr": img["auprc"], "at_frozen_threshold": at,
                "f1_max": f1_max(labels, scores),
                "verified_against_final_record": True,
                "second_evaluation": category in SECOND_EVALUATION,
                "by_defect": by_defect,
            })
    return sorted(rows, key=lambda r: NAMES[r["category"]])


def final_total(rows: list[dict]) -> dict:
    """Ürünlerin karışıklık matrisleri toplanarak (mikro) ölçüler; AUROC/AUPR/F1-max ürün ortalaması."""
    tot = {k: sum(r["at_frozen_threshold"]["confusion"][k] for r in rows) for k in ("tp", "fp", "tn", "fn")}
    p = tot["tp"] / (tot["tp"] + tot["fp"]) if tot["tp"] + tot["fp"] else None
    rc = tot["tp"] / (tot["tp"] + tot["fn"]) if tot["tp"] + tot["fn"] else None
    sp = tot["tn"] / (tot["tn"] + tot["fp"]) if tot["tn"] + tot["fp"] else None
    n = sum(tot.values())
    return {
        "n": n, "products": len(rows),
        "at_frozen_threshold": {
            "threshold": None, "n": n, "confusion": tot, "precision": p, "recall": rc, "specificity": sp,
            "f1": (2 * p * rc / (p + rc)) if p and rc else None,
            "accuracy": (tot["tp"] + tot["tn"]) / n if n else None,
            "balanced_accuracy": (rc + sp) / 2 if rc is not None and sp is not None else None},
        "macro": {k: sum(r[k] for r in rows) / len(rows) for k in ("auroc", "aupr")} | {
            "f1_max": sum(r["f1_max"]["f1_max"] for r in rows) / len(rows)},
    }


# ---- B) dev_confirm, piksel düzeyi ----------------------------------------------------------
def display_map(grid: np.ndarray) -> np.ndarray:
    up = np.asarray(Image.fromarray(grid.astype(np.float32), mode="F").resize(
        (PIXEL_SIZE, PIXEL_SIZE), Image.BILINEAR), dtype=np.float32)
    return gaussian_filter(up, SMOOTH_SIGMA)


def dev_confirm_cell(category: str, frozen: float) -> dict:
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.vision.analyzer import Analyzer
    from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder, features_for, fit

    paths = analyzer_paths(get_settings())
    analyzer = Analyzer(paths)
    encoder = PatchCoreEncoder(CANDIDATES["pc256"])
    t0 = time.perf_counter()
    model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir)
    labels, scores, masks, maps, missing = [], [], [], [], 0
    for path, label, _defect in labelled(analyzer.guard, category, "dev_confirm"):
        analyzer.guard.assert_research_access(path)  # final test → hata
        score, grid = model.score(features_for(encoder, path, paths.cache_dir))
        labels.append(label)
        scores.append(score)
        mask = _mask(paths.raw_root, path.relative_to(paths.raw_root).as_posix(), PIXEL_SIZE)
        if mask is None:
            missing += 1
            continue
        masks.append(mask)
        maps.append(display_map(grid))
    img = image_metrics(labels, scores)
    return {
        "category": category, "partition": "dev_confirm", "bank_key": model.meta["key"],
        "n": img["n"], "n_anomalous": img["n_anomalous"], "n_normal": img["n_normal"],
        "image": {"auroc": img["auroc"], "aupr": img["auprc"],
                  "at_frozen_threshold": threshold_metrics(labels, scores, frozen),
                  "f1_max": f1_max(labels, scores)},
        "pixel": {**pixel_metrics(masks, maps), "resolution": PIXEL_SIZE,
                  "smoothing_sigma": SMOOTH_SIGMA, "images_without_mask": missing},
        "seconds": round(time.perf_counter() - t0, 1),
    }


# ---- rapor ------------------------------------------------------------------------------------
def pct(v: float | None) -> str:
    return "—" if v is None else f"%{v * 100:.1f}".replace(".", ",")


def num(v: float | None) -> str:
    return "—" if v is None else f"{v:.3f}".replace(".", ",")


def render(state: dict) -> None:
    final = state["final_image"]
    dev = state["dev_confirm"]
    lines = [
        "# Genişletilmiş Metrikler: Görüntü ve Piksel Düzeyi", "",
        f"Güncelleme: {state['updated_at']}. Üreten: `scripts/extended_metrics.py`.", "",
        "> **Final yeniden açılmadı.** Görüntü düzeyi final metrikleri, final çalışmalarının kayıtlı "
        "skorlarından hesaplandı; eşik geliştirmede (dev_search, Youden) seçilip dondurulmuş eşiktir. "
        f"Hesaplanan karışıklık matrisleri final kayıtlarıyla birebir karşılaştırıldı ({len(final)}/{len(final)} aynı). "
        "Piksel metrikleri için final ısı haritaları saklanmadığından ölçüm, ayarlamada hiç "
        "kullanılmamış **dev_confirm** bölmesinde yapıldı; bunlar geliştirme ölçümüdür.", "",
        "Metrik sözlüğü:",
        "- **TP/FP/TN/FN:** doğru kusurlu / yanlış alarm / doğru sağlam / kaçan kusur.",
        "- **Kesinlik:** \"kusurlu\" denenlerin gerçekten kusurlu olanı. **Duyarlılık:** kusurluların "
        "yakalananı. **Özgüllük:** sağlamlara \"sağlam\" deme oranı. **F1:** kesinlik ile duyarlılığın "
        "uyumlu ortalaması.",
        "- **AUPR (I-PR):** eşiksiz kesinlik–duyarlılık alanı. **F1-max:** bütün eşikler içinde en iyi "
        "F1; eşik ölçülen veride seçildiği için **üst sınırdır**, karar eşiği değildir.",
        "- **P-AUROC / P-AP / P-F1max:** aynı ölçüler piksel düzeyinde (kusur maskesine göre). "
        "**AUPRO:** her kusur bölgesine eşit ağırlık veren örtüşme eğrisinin FPR ≤ 0,3 alanı.", "",
        f"## 1. Final, görüntü düzeyi ({len(final)} ürün; her ürün v3 ile bir kez ölçüldü, kayıtlı skorlar)", "",
        "| Ürün | Görüntü | TP | FP | TN | FN | Kesinlik | Duyarlılık | Özgüllük | F1 | AUROC | AUPR | F1-max |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    tot = {"tp": 0, "fp": 0, "tn": 0, "fn": 0}
    for r in final:
        a, c = r["at_frozen_threshold"], r["at_frozen_threshold"]["confusion"]
        for k in tot:
            tot[k] += c[k]
        mark = " ²" if r.get("second_evaluation") else ""
        lines.append(f"| {NAMES[r['category']]}{mark} | {r['n']} | {c['tp']} | {c['fp']} | {c['tn']} | {c['fn']} | "
                     f"{pct(a['precision'])} | {pct(a['recall'])} | {pct(a['specificity'])} | {num(a['f1'])} | "
                     f"{num(r['auroc'])} | {num(r['aupr'])} | {num(r['f1_max']['f1_max'])} |")
    if final:
        mean = lambda key: sum(r[key] for r in final) / len(final)  # noqa: E731
        p = tot["tp"] / (tot["tp"] + tot["fp"])
        rc = tot["tp"] / (tot["tp"] + tot["fn"])
        sp = tot["tn"] / (tot["tn"] + tot["fp"])
        lines += [
            f"| **Toplam / ortalama** | {sum(r['n'] for r in final)} | {tot['tp']} | {tot['fp']} | {tot['tn']} | "
            f"{tot['fn']} | {pct(p)} | {pct(rc)} | {pct(sp)} | {num(2 * p * rc / (p + rc))} | {num(mean('auroc'))} | "
            f"{num(mean('aupr'))} | {num(sum(r['f1_max']['f1_max'] for r in final) / len(final))} |", "",
            "Toplam satırında kesinlik/duyarlılık/özgüllük/F1 bütün ürünlerin karışıklık matrisleri toplanarak "
            "(mikro), AUROC/AUPR/F1-max ürün ortalaması (makro) olarak verildi. ² Kapsül, fayans, "
            "fermuar: DEC-014 ikinci değerlendirme (final görüntüleri DEC-008'de v1 ile görülmüştü).",
        ]
        lines += ["", "## 1b. Kusur türüne göre yakalama oranı (final, dondurulmuş eşik)", "",
                  "Hangi kusurların kaçtığını gösterir. Her satır bir kusur türü; *yakalanan / toplam*.", "",
                  "| Ürün | Kusur türü | Yakalanan / toplam | Duyarlılık |", "|---|---|---:|---:|"]
        for r in final:
            for defect, d in r["by_defect"].items():
                flag = " ⚠" if d["recall"] < 0.8 else ""
                lines.append(f"| {NAMES[r['category']]} | {defect} | {d['caught']} / {d['n']} | {pct(d['recall'])}{flag} |")
        weak = sorted(((r["category"], k, d) for r in final for k, d in r["by_defect"].items()),
                      key=lambda x: x[2]["recall"])[:5]
        lines += ["", "⚠ duyarlılık %80'in altında. En çok kaçırılan kusur türleri: " + "; ".join(
            f"{NAMES[c]} · {k} ({d['caught']}/{d['n']})" for c, k, d in weak) + ".",
            "Kusur türü başına örnek sayısı küçüktür (çoğunda 3–10); tek tek oranlar geniş aralıkla okunmalıdır."]
    lines += ["", "## 2. dev_confirm, piksel ve görüntü düzeyi (15 ürün, geliştirme ölçümü)", "",
              "| Ürün | Görüntü | P-AUROC | P-AP | P-F1max | AUPRO (0,3) | I-AUROC | I-AUPR | I-F1max | F1 (dondurulmuş eşik) |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in sorted(dev, key=lambda r: NAMES[r["category"]]):
        px, im = r["pixel"], r["image"]
        lines.append(f"| {NAMES[r['category']]} | {r['n']} | {num(px['pixel_auroc'])} | {num(px['pixel_ap'])} | "
                     f"{num(px['pixel_f1_max'])} | {num(px['aupro_0_3'])} | {num(im['auroc'])} | {num(im['aupr'])} | "
                     f"{num(im['f1_max']['f1_max'])} | {num(im['at_frozen_threshold']['f1'])} |")
    if dev:
        avg = lambda f: sum(f(r) for r in dev) / len(dev)  # noqa: E731
        lines += [
            f"| **Ortalama** | {sum(r['n'] for r in dev)} | {num(avg(lambda r: r['pixel']['pixel_auroc']))} | "
            f"{num(avg(lambda r: r['pixel']['pixel_ap']))} | {num(avg(lambda r: r['pixel']['pixel_f1_max']))} | "
            f"{num(avg(lambda r: r['pixel']['aupro_0_3']))} | {num(avg(lambda r: r['image']['auroc']))} | "
            f"{num(avg(lambda r: r['image']['aupr']))} | {num(avg(lambda r: r['image']['f1_max']['f1_max']))} | "
            f"{num(avg(lambda r: r['image']['at_frozen_threshold']['f1']))} |", "",
            f"Harita: patch ızgarası → {PIXEL_SIZE} × {PIXEL_SIZE} bilineer → σ = {SMOOTH_SIGMA:g} Gauss (arayüzdeki "
            "ısı haritasıyla aynı). Maskeler en yakın komşu ile aynı boyuta getirildi. dev_confirm küçük bir "
            f"bölmedir (ürün başına {min(r['n'] for r in dev)}–{max(r['n'] for r in dev)} görüntü); güven aralıkları geniştir.",
        ]
    lines += ["", "## Okuma notları", "",
              "- Görüntü düzeyindeki final sayıları, `final_v3_all.md` ile aynı final çalışmalarından gelir "
              "(`final_3460bce710`, `final_d40cb876c2`); yeni bir final ölçümü değildir.",
              "- Literatürle karşılaştırırken: PatchCore makalesi tam MVTec test kümesini kullanır; burada "
              "final_test ve dev_confirm kilitli `split_v1`'in alt kümeleridir. Sayılar doğrudan "
              "karşılaştırılmaz, yalnız ölçek fikri verir.",
              "- Kapsül, fayans ve fermuarın final testi v1 ile açıldığı için (DEC-008) bu üçünde v3'ün yalnız "
              "dev_confirm sonucu vardır."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    thr = thresholds()
    state = json.loads(OUT_JSON.read_text(encoding="utf-8")) if OUT_JSON.is_file() else {"dev_confirm": []}
    state["schema_version"] = "1.0"
    state["model"] = "v3.1 (PatchCore 256, pc256)"
    state["final_image"] = final_image_rows(thr)
    state["final_image_total"] = final_total(state["final_image"])
    if "--render" not in sys.argv:
        done = {c["category"] for c in state["dev_confirm"]}
        for category in sorted(thr):
            if category in done:
                continue
            cell = dev_confirm_cell(category, thr[category])
            state["dev_confirm"].append(cell)
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT_JSON)
            px = cell["pixel"]
            print(f"{category:11} P-AUROC {px['pixel_auroc']:.3f} · AUPRO {px['aupro_0_3']:.3f} · "
                  f"I-AUROC {cell['image']['auroc']:.3f} · {cell['seconds']} sn", flush=True)
    state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    write_json_atomic(state, OUT_JSON)
    render(state)
    print(f"Yazıldı: {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
