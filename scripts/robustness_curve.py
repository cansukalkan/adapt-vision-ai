# ruff: noqa: E501  (rapor metin kalıpları)
"""Bozulma şiddeti eğrisi (Öncelik 4): etkin muayene modeli (v3.2, pc256) 15 ürünün dev_confirm
görüntülerinde, catalog_v2'nin 16 koşulunda (temiz + 5 bozulma × 3 şiddet).

- Banka ve eşik değişmez (temiz train, dondurulmuş dev_search eşiği); bozulma yalnız skorlanan
  görüntüye uygulanır. Final test açılmaz (SplitGuard).
- Gürültü rastgeledir: 5 seed (11–15) ile ölçülür, ortalama ± standart sapma verilir. Diğer
  bozulmalar deterministiktir (aynı görüntü → aynı çıktı); seed sonucu değiştirmez, tek ölçüm.
- Bozulmuş görüntülerin özellikleri diske yazılmaz (yaklaşık 8 GB olurdu).

Çalıştırma:  uv run python scripts/robustness_curve.py            (ürün bittikçe yazılır)
             uv run python scripts/robustness_curve.py --render   (yalnız rapor ve şekil)
Çıktı:       reports/robustness/v3_robustness.json, docs/results/robustness.md,
             docs/results/figures/robustness_curve.png
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figure_utils import NAMES, ROOT, caption, thresholds  # noqa: E402

from adapt_vision.evaluation.metrics import image_metrics, threshold_metrics  # noqa: E402
from adapt_vision.evaluation.model_search import labelled  # noqa: E402
from adapt_vision.files import write_json_atomic  # noqa: E402

OUT = ROOT / "reports" / "robustness" / "v3_robustness.json"
MD = ROOT / "docs" / "results" / "robustness.md"
FIG = ROOT / "docs" / "results" / "figures" / "robustness_curve.png"
SEEDS = (11, 12, 13, 14, 15)
FAMILIES = [("illumination", "Aydınlatma kayması"), ("blur", "Bulanıklık"), ("noise", "Gauss gürültüsü"),
            ("jpeg", "JPEG sıkıştırma"), ("contrast", "Kontrast düşürme")]


def catalog_conditions() -> dict:
    return json.loads((ROOT / "configs/actions/catalog_v2.json").read_text(encoding="utf-8"))["conditions"]


def measure_category(category: str, threshold: float, conditions: dict) -> dict:
    from adapt_vision.execution.worker import analyzer_paths
    from adapt_vision.experiments.conditions import apply_condition
    from adapt_vision.vision.analyzer import Analyzer
    from adapt_vision.vision.patchcore import CANDIDATES, PatchCoreEncoder, features_for, fit

    paths = analyzer_paths(__import__("adapt_vision.config", fromlist=["get_settings"]).get_settings())
    analyzer = Analyzer(paths)
    encoder = PatchCoreEncoder(CANDIDATES["pc256"])
    model = fit(category, analyzer.train_paths(category), encoder, paths.cache_dir)
    rows = labelled(analyzer.guard, category, "dev_confirm")
    images = []
    for path, label, _d in rows:
        analyzer.guard.assert_research_access(path)  # final test → hata
        with Image.open(path) as im:
            images.append((path, label, im.convert("RGB")))
    result = {"category": category, "n": len(rows), "threshold": threshold, "conditions": {}}
    for name, cond in conditions.items():
        spec = cond["transform"]
        seeds = SEEDS if spec and spec["kind"] == "noise" else (None,)
        runs = []
        for seed in seeds:
            labels, scores = [], []
            for path, label, image in images:
                if spec is None:
                    feats = features_for(encoder, path, paths.cache_dir)  # temiz: önbellek
                else:
                    s = {**spec, "seed": seed} if seed is not None else spec
                    feats = encoder.extract(apply_condition(image, s))
                labels.append(label)
                scores.append(float(model.score(feats)[0]))
            img = image_metrics(labels, scores)
            at = threshold_metrics(labels, scores, threshold)
            runs.append({"seed": seed, "auroc": img["auroc"], "f1": at["f1"], "recall": at["recall"],
                         "specificity": at["specificity"]})
        result["conditions"][name] = runs
    return result


def mean_sd(values: list[float]) -> tuple[float, float]:
    return statistics.mean(values), (statistics.stdev(values) if len(values) > 1 else 0.0)


def aggregate(state: dict, conditions: dict) -> dict:
    """Koşul başına: ürün ortalaması AUROC/F1; gürültüde seed'ler arası ort. ± std."""
    out = {}
    cats = state["categories"]
    for name in conditions:
        n_seeds = max(len(c["conditions"][name]) for c in cats)
        per = {"auroc": [], "f1": [], "specificity": [], "balanced": []}
        for i in range(n_seeds):
            runs = [c["conditions"][name][i] for c in cats]
            per["auroc"].append(statistics.mean(r["auroc"] for r in runs))
            per["f1"].append(statistics.mean((r["f1"] or 0.0) for r in runs))
            per["specificity"].append(statistics.mean((r["specificity"] or 0.0) for r in runs))
            per["balanced"].append(statistics.mean(((r["recall"] or 0.0) + (r["specificity"] or 0.0)) / 2
                                                   for r in runs))
        out[name] = {**{k: mean_sd(v) for k, v in per.items()}, "seeds": n_seeds}
    return out


def draw(agg: dict) -> None:
    W, H = 1180, 430
    panel_w, top, left = 220, 70, 60
    canvas = Image.new("RGB", (W, H), (26, 26, 26))
    d = ImageDraw.Draw(canvas)
    caption(d, (14, 12), "Bozulma şiddeti arttıkça başarı: v3, 15 ürün ortalaması (dev_confirm)", 17, (242, 242, 242), bold=True)
    caption(d, (14, 38), "Mavi: AUROC · kırmızı: dengeli doğruluk (dondurulmuş eşik) · gürültüde dikey çizgi = 5 seed ±1 std · 0 = temiz", 12, (160, 160, 160))
    y0, y1 = 0.4, 1.0
    ph = H - top - 60

    def ypos(v):
        return top + ph - (max(min(v, y1), y0) - y0) / (y1 - y0) * ph

    for f, (fam, label) in enumerate(FAMILIES):
        x0 = left + f * panel_w
        d.rectangle([x0, top, x0 + panel_w - 30, top + ph], outline=(60, 60, 60))
        for g in (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
            d.line([x0, ypos(g), x0 + panel_w - 30, ypos(g)], fill=(45, 45, 45))
            if f == 0:
                caption(d, (x0 - 40, ypos(g) - 8), f"{g:.1f}".replace(".", ","), 11, (160, 160, 160))
        caption(d, (x0 + 4, top + ph + 8), label, 12, (242, 242, 242), bold=True)
        names = ["clean"] + [f"{fam}_s{i}" for i in (1, 2, 3)]
        for metric, color in (("auroc", (176, 224, 230)), ("balanced", (255, 46, 46))):
            pts = []
            for i, n in enumerate(names):
                x = x0 + 15 + i * (panel_w - 60) / 3
                m, sd = agg[n][metric]
                pts.append((x, ypos(m)))
                if sd > 0:
                    d.line([x, ypos(m - sd), x, ypos(m + sd)], fill=color, width=2)
                d.ellipse([x - 4, ypos(m) - 4, x + 4, ypos(m) + 4], fill=color)
            d.line(pts, fill=color, width=2)
        for i in range(4):
            caption(d, (x0 + 11 + i * (panel_w - 60) / 3, top + ph + 26), str(i), 11, (160, 160, 160))
    FIG.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(FIG, optimize=True)
    canvas.save(ROOT / "frontend/public/figures/robustness_curve.jpg", quality=88)


def f3(v):
    return "—" if v is None else f"{v:.3f}".replace(".", ",")


def render(state: dict, conditions: dict) -> None:
    agg = aggregate(state, conditions)
    draw(agg)
    lines = ["# Bozulma Şiddeti Eğrisi: Muayene Modeli v3", "",
             f"Güncelleme: {state.get('updated_at', '—')}. Üreten: `scripts/robustness_curve.py`. Model v3.2 (pc256), banka ve eşik değişmeden; "
             f"15 ürünün dev_confirm görüntüleri ({sum(c['n'] for c in state['categories'])} görüntü), bozulma yalnız skorlanan görüntüye. Koşullar `configs/actions/catalog_v2.json`.", "",
             "![Şiddet eğrisi](figures/robustness_curve.png)", "",
             "Eşikli ölçüler DEC-010 dondurulmuş eşiğiyle. **Dengeli doğruluk** = (duyarlılık + özgüllük) / 2; her şeye \"kusurlu\" diyen model 0,5 alır.", "",
             "| Koşul | Şiddet | AUROC (15 ürün ort.) | Dengeli doğruluk | Özgüllük | F1 | Seed |", "|---|---|---:|---:|---:|---:|---:|"]
    for name, cond in conditions.items():
        a, f = agg[name]["auroc"], agg[name]["f1"]
        b, s = agg[name]["balanced"], agg[name]["specificity"]
        sev = "—" if name == "clean" else name.split("_s")[1]
        multi = agg[name]["seeds"] > 1
        sd = lambda x, multi=multi: f" ± {f3(x[1])}" if multi else ""  # noqa: E731
        lines.append(f"| {cond['label_tr']} | {sev} | {f3(a[0])}{sd(a)} | {f3(b[0])}{sd(b)} | {f3(s[0])}{sd(s)} | {f3(f[0])}{sd(f)} | {agg[name]['seeds']} |")
    clean_auc = agg["clean"]["auroc"][0]
    drops = sorted(((agg[f"{fam}_s3"]["auroc"][0] - clean_auc, label) for fam, label in FAMILIES))
    lines += ["", "## Okuma", "",
              f"- **Temiz:** AUROC {f3(clean_auc)}. En ağır şiddette (3) düşüş: " + "; ".join(f"{label} {d:+.3f}".replace(".", ",") for d, label in drops) + ".",
              "- Gürültü 5 seed ile ölçüldü (ortalama ± standart sapma). Diğer bozulmalar deterministik: aynı görüntü aynı çıktıyı verir, seed sonucu değiştirmez; bu yüzden tek ölçüm ve std yok.",
              "- Banka yalnız temiz görüntülerden kurulu; bozulmuş görüntüdeki her değişiklik 'normalden farklı' sayılır. Bu yüzden bozulma büyüdükçe sağlam görüntüler de eşiği geçer: **özgüllük çöker** (yanlış alarm), duyarlılık ise 1'e yaklaşır.",
              f"- **F1 burada yanıltıcıdır.** Aydınlatma şiddet 2 ve 3'te özgüllük {f3(agg['illumination_s2']['specificity'][0])} / {f3(agg['illumination_s3']['specificity'][0])}: model her görüntüye \"kusurlu\" diyor. Kusurlu oranı yüksek olduğu için F1 yine ~0,83 kalır; bu bir başarı değildir. Dengeli doğruluk bu durumda 0,5'e iner ve tabloda/grafikte asıl eşikli ölçü olarak o kullanıldı.",
              "- AUROC eşikten bağımsızdır: sıralama hâlâ kısmen doğru olabilir (ör. aydınlatma s2'de 0,78) ama sabit eşik artık işe yaramaz. Pratik sonuç: bozulma varken ya eşik yeniden ayarlanmalı ya da görüntü/banka düzeltilmelidir (D-BADE'in eylemleri).",
              "- Bu eğri, D-BADE'in neden var olduğunu gösterir: bozulma türüne göre doğru düzeltme (veri ya da model eylemi) seçilmezse başarı belirgin düşer. D-BADE matrisi: [dbade_v2.md](dbade_v2.md).",
              "", "## Ürün başına AUROC (temiz → şiddet 3)", "",
              "| Ürün | Temiz | " + " | ".join(label for _, label in FAMILIES) + " |", "|---|---:|" + "---:|" * len(FAMILIES)]
    for c in sorted(state["categories"], key=lambda c: NAMES[c["category"]]):
        cells = []
        for fam, _ in FAMILIES:
            runs = c["conditions"][f"{fam}_s3"]
            cells.append(f3(statistics.mean(r["auroc"] for r in runs)))
        lines.append(f"| {NAMES[c['category']]} | {f3(c['conditions']['clean'][0]['auroc'])} | " + " | ".join(cells) + " |")
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    conditions = catalog_conditions()
    thr = thresholds()
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"categories": []}
    if "--render" not in sys.argv:
        done = {c["category"] for c in state["categories"]}
        for category in sorted(thr):
            if category in done:
                continue
            t0 = time.perf_counter()
            state["categories"].append(measure_category(category, thr[category], conditions))
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            OUT.parent.mkdir(parents=True, exist_ok=True)
            write_json_atomic(state, OUT)
            print(f"{category:11} bitti · {time.perf_counter() - t0:.0f} sn", flush=True)
    render(state, conditions)
    print(f"Yazıldı: {MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
