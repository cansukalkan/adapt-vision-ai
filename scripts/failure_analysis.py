# ruff: noqa: E501  (şekil ve rapor metin kalıpları)
"""Başarı / başarısızlık analizi: en iyi 3 ve en kötü 3 vaka (yanlış pozitif ve yanlış negatif).

Veri: 15 ürünün **dev_confirm** bölmesi (ayarlamada hiç kullanılmadı; final değil). Final test
hatalarının görselleri gösterilmez: final kayıtlarında görüntü yolu yoktur ve final görüntülerine
yeniden bakmak tek-açılış kuralının dışındadır; final hataları kusur türü tablosunda özetlenir
(metrics_extended.md §1b).

Seçim (skor / eşik oranına göre, eşik dondurulmuş dev_search Youden eşiği):
- **En kötü yanlış pozitifler:** sağlam ama "kusurlu" denenlerden oranı en yüksek 3 (en emin yanlış alarm).
- **En kötü yanlış negatifler:** kusurlu ama "sağlam" denenlerden oranı en düşük 3 (en emin kaçırma).
- **En iyi 3:** kusurlu ve yakalananlardan oranı en yüksek 3 (en net tespit).
dev_confirm'de 3'ten az hata varsa eksik yer "sınıra en yakın doğru karar" ile doldurulur ve
öyle etiketlenir.

Çalıştırma:  uv run python scripts/failure_analysis.py
Çıktı:       docs/results/figures/failure_cases.png, frontend/public/figures/failure_cases.jpg,
             docs/results/failure_cases.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figure_utils import (  # noqa: E402
    NAMES,
    ROOT,
    analyzer,
    caption,
    mask_for,
    mask_tile,
    score_and_overlay,
    thresholds,
    tile,
)

from adapt_vision.evaluation.model_search import labelled  # noqa: E402

TILE = 230
GAP = 10
BG, FG, MUTED, RED, BLUE = (26, 26, 26), (242, 242, 242), (160, 160, 160), (255, 46, 46), (176, 224, 230)


def collect() -> list[dict]:
    thr = thresholds()
    a = analyzer()
    rows = []
    for category in sorted(thr):
        bank = a.bank_for(category)
        for path, label, defect in labelled(a.guard, category, "dev_confirm"):
            a.guard.assert_research_access(path)
            score = float(bank.score(a.features(path))[0])
            rows.append({"category": category, "path": path, "label": label, "defect": defect,
                         "score": score, "threshold": thr[category], "ratio": score / thr[category]})
    return rows


def choose(rows: list[dict]) -> dict[str, list[dict]]:
    fp = sorted((r for r in rows if r["label"] == 0 and r["ratio"] >= 1), key=lambda r: -r["ratio"])
    fn = sorted((r for r in rows if r["label"] == 1 and r["ratio"] < 1), key=lambda r: r["ratio"])
    tp = sorted((r for r in rows if r["label"] == 1 and r["ratio"] >= 1), key=lambda r: -r["ratio"])
    near_tn = sorted((r for r in rows if r["label"] == 0 and r["ratio"] < 1), key=lambda r: -r["ratio"])
    near_tp = sorted((r for r in rows if r["label"] == 1 and r["ratio"] >= 1), key=lambda r: r["ratio"])
    def tag(items, kind):
        return [{**r, "kind": kind} for r in items]  # kopya: aynı kayıt iki listede olabilir

    fp = tag(fp, "Yanlış pozitif (yanlış alarm)")
    fn = tag(fn, "Yanlış negatif (kaçan kusur)")
    tp = tag(tp, "Doğru pozitif (en net tespit)")
    near_tn = tag(near_tn, "Sınıra en yakın doğru 'sağlam' (hata yok)")
    near_tp = tag(near_tp, "Sınıra en yakın doğru 'kusurlu' (hata yok)")
    return {"worst_fp": (fp + near_tn)[:3], "worst_fn": (fn + near_tp)[:3], "best": tp[:3],
            "counts": {"fp": len(fp), "fn": len(fn), "tp": len(tp), "n": len(rows)}}


def panel(rows: list[dict], title: str, accent) -> Image.Image:
    width = 3 * (TILE + GAP) + GAP + 300
    height = 46 + len(rows) * (TILE + GAP) + GAP
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    caption(draw, (GAP, 12), title, 18, accent, bold=True)
    for i, r in enumerate(rows):
        y = 46 + i * (TILE + GAP)
        score, _, overlay = score_and_overlay(r["path"], r["category"])
        mask = mask_for(r["path"])
        tiles = [tile(Image.open(r["path"]), TILE), tile(overlay, TILE),
                 mask_tile(mask, TILE) if mask is not None else Image.new("RGB", (TILE, TILE), (40, 40, 40))]
        for c, t in enumerate(tiles):
            canvas.paste(t, (GAP + c * (TILE + GAP), y))
        x = GAP + 3 * (TILE + GAP) + 6
        verdict = "KUSURLU" if score >= r["threshold"] else "sağlam"
        caption(draw, (x, y + 6), f"{i + 1}. {NAMES[r['category']]}", 17, FG, bold=True)
        caption(draw, (x, y + 32), f"gerçek: {'sağlam' if r['label'] == 0 else r['defect'].replace('_', ' ')}", 14, FG)
        caption(draw, (x, y + 54), f"model: {verdict}", 14, RED if (verdict == 'KUSURLU') != (r['label'] == 1) else BLUE)
        caption(draw, (x, y + 80), f"skor {score:.3f} · eşik {r['threshold']:.3f}", 13, MUTED)
        caption(draw, (x, y + 100), f"oran {score / r['threshold']:.2f}×", 13, MUTED)
        caption(draw, (x, y + 126), r["kind"], 12, MUTED)
        caption(draw, (x, y + 146), r["path"].name, 11, MUTED)
    return canvas


def main() -> None:
    rows = collect()
    picked = choose(rows)
    panels = [panel(picked["worst_fp"], "En kötü 3 · yanlış pozitif (sağlam ama 'kusurlu')", RED),
              panel(picked["worst_fn"], "En kötü 3 · yanlış negatif (kusurlu ama 'sağlam')", RED),
              panel(picked["best"], "En iyi 3 · en net doğru tespit", BLUE)]
    header_h = 34
    width = max(p.width for p in panels)
    height = header_h + sum(p.height for p in panels) + 30
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(("Görüntü", "Isı haritası (v3)", "Gerçek maske")):
        caption(draw, (GAP + i * (TILE + GAP), 10), name, 14, MUTED, bold=True)
    y = header_h
    for p in panels:
        canvas.paste(p, (0, y))
        y += p.height
    c = picked["counts"]
    caption(draw, (GAP, height - 24), f"dev_confirm, 15 ürün, {c['n']} görüntü · yanlış pozitif {c['fp']} · yanlış negatif {c['fn']} · "
            "MVTec AD, CC BY-NC-SA 4.0 · renk ölçeği üst sınırı = eşik × 2", 12, MUTED)
    out = ROOT / "docs/results/figures/failure_cases.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out, optimize=True)
    web = ROOT / "frontend/public/figures/failure_cases.jpg"
    web.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(web, quality=86, optimize=True)

    def plain(r):
        return {k: (v.relative_to(analyzer().guard.raw_root).as_posix() if k == "path" else
                    round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}

    data = {"partition": "dev_confirm", "counts": c,
            **{k: [plain(r) for r in picked[k]] for k in ("worst_fp", "worst_fn", "best")}}
    (ROOT / "docs/results/failure_cases.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Yazıldı: {out.relative_to(ROOT)} · dev_confirm FP {c['fp']}, FN {c['fn']} / {c['n']}")
    for k in ("worst_fp", "worst_fn", "best"):
        for r in picked[k]:
            print(f"  {k:9} {r['category']:11} {r['defect']:22} oran {r['ratio']:.2f}  {r['kind']}")


if __name__ == "__main__":
    main()
