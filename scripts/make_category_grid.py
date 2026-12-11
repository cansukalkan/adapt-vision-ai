# ruff: noqa: E501  (şekil metin kalıpları)
"""15 ürünlük görsel ızgara: her satırda sağlam örnek, kusurlu örnek, ground-truth maske ve kusurlu
örneğin ısı haritası (v3, arayüzdeki ile aynı harita ve renk ölçeği).

Görüntüler vaka galerisinden (demo/gallery/gallery.json) gelir: kilitli split'te dev_search olan
resmî test görüntüleri; eğitim bankasında ve final testte yoktur (DEC-009).

Çalıştırma:  uv run python scripts/make_category_grid.py
Çıktı:       docs/results/figures/category_grid.png (rapor) ve
             frontend/public/figures/category_grid.jpg (arayüz, Proje sekmesi)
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
    caption,
    mask_for,
    mask_tile,
    score_and_overlay,
    thresholds,
    tile,
)

TILE = 200
GAP = 8
LABEL_W = 170
HEAD_H = 44
COLUMNS = ("Sağlam örnek", "Kusurlu örnek", "Gerçek maske (GT)", "Isı haritası (v3)")
BG, FG, MUTED, RED = (26, 26, 26), (242, 242, 242), (160, 160, 160), (255, 46, 46)


SELECTION = ROOT / "docs/results/figures/category_grid_selection.json"


def pick_examples() -> dict[str, dict]:
    """Sabit seçim dosyası varsa onu kullanır (galeri büyüse de örnekler değişmez);
    yoksa galerideki ilk sağlam ve ilk maskeli kusurlu görüntüyü seçip dosyaya yazar."""
    raw_root = ROOT / "data" / "raw" / "mvtec_ad"
    if SELECTION.is_file():
        pinned = json.loads(SELECTION.read_text(encoding="utf-8"))["rows"]
        return {c: {"good": raw_root / v["good"], "defect": raw_root / v["defect"],
                    "defect_type": v["defect"].split("/")[2]} for c, v in pinned.items()}
    gallery = json.loads((ROOT / "demo/gallery/gallery.json").read_text(encoding="utf-8"))
    rows: dict[str, dict] = {}
    for entry in sorted(gallery["fixtures"], key=lambda f: f["source_path"]):
        rel = entry["source_path"]
        category, _, defect, _ = rel.split("/")
        row = rows.setdefault(category, {})
        path = raw_root / rel
        if defect == "good":
            row.setdefault("good", path)
        elif "defect" not in row and mask_for(path) is not None:
            row["defect"], row["defect_type"] = path, defect
    return rows


def main() -> None:
    thr = thresholds()
    rows = pick_examples()
    order = sorted(rows, key=lambda c: NAMES[c])
    width = LABEL_W + len(COLUMNS) * (TILE + GAP) + GAP
    height = HEAD_H + len(order) * (TILE + GAP) + 40
    canvas = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(canvas)
    for i, name in enumerate(COLUMNS):
        caption(draw, (LABEL_W + GAP + i * (TILE + GAP), 14), name, 15, FG, bold=True)
    summary = []
    for r, category in enumerate(order):
        row = rows[category]
        y = HEAD_H + r * (TILE + GAP)
        good_score, _, _ = score_and_overlay(row["good"], category)
        defect_score, _, overlay = score_and_overlay(row["defect"], category)
        tiles = [tile(Image.open(row["good"]), TILE), tile(Image.open(row["defect"]), TILE),
                 mask_tile(mask_for(row["defect"]), TILE), tile(overlay, TILE)]
        for c, t in enumerate(tiles):
            canvas.paste(t, (LABEL_W + GAP + c * (TILE + GAP), y))
        caption(draw, (14, y + 8), NAMES[category], 16, FG, bold=True)
        caption(draw, (14, y + 32), row["defect_type"].replace("_", " "), 13, MUTED)
        t = thr[category]
        for k, (label, score) in enumerate((("sağlam", good_score), ("kusurlu", defect_score))):
            verdict = "KUSURLU" if score >= t else "sağlam"
            color = RED if (verdict == "KUSURLU") != (label == "kusurlu") else FG
            caption(draw, (14, y + 70 + k * 40), f"{label}: {score:.2f}", 13, FG)
            caption(draw, (14, y + 88 + k * 40), f"→ {verdict}", 13, color)
        caption(draw, (14, y + 158), f"eşik {t:.2f}", 12, MUTED)
        summary.append({"category": category, "good": row["good"].name, "defect": row["defect"].name,
                        "defect_type": row["defect_type"], "good_score": round(good_score, 4),
                        "defect_score": round(defect_score, 4), "threshold": round(t, 4)})
    caption(draw, (14, height - 30), "Kaynak: MVTec AD (Bergmann vd., CVPR 2019), CC BY-NC-SA 4.0 · "
            "görüntüler dev_search (galeri) · renk ölçeği üst sınırı = eşik × 2 · kırmızı = yanlış karar",
            12, MUTED)
    out_png = ROOT / "docs/results/figures/category_grid.png"
    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png, optimize=True)
    web = ROOT / "frontend/public/figures/category_grid.jpg"
    web.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(web, quality=86, optimize=True)
    (ROOT / "docs/results/figures/category_grid.json").write_text(
        json.dumps({"rows": summary}, ensure_ascii=False, indent=1), encoding="utf-8")
    wrong = [s for s in summary if s["good_score"] >= s["threshold"] or s["defect_score"] < s["threshold"]]
    print(f"Yazıldı: {out_png.relative_to(ROOT)} ({len(order)} satır) · yanlış karar: "
          f"{[s['category'] for s in wrong] or 'yok'}")


if __name__ == "__main__":
    main()
