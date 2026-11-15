"""reports/dev/*.json ölçüm dosyalarından okunabilir bir Markdown özeti üretir.

    uv run python scripts/render_dev_report.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "dev"
OUT = ROOT / "docs" / "results" / "dev_baseline_s2.md"
CATEGORIES = ("capsule", "tile", "zipper")
MODELS = (("mobilenet", "MobileNetV3 + patch-NN"), ("classic", "Klasik (renk + kenar)"))


def fmt(value: float | None) -> str:
    return "—" if value is None else f"{value:.3f}".replace(".", ",")


def main() -> None:
    data = {(c, m): json.loads((REPORTS / f"{c}_{m}_dev_search.json").read_text(encoding="utf-8"))
            for c in CATEGORIES for m, _ in MODELS
            if (REPORTS / f"{c}_{m}_dev_search.json").is_file()}
    first = next(iter(data.values()))
    lines = [
        "# Geliştirme Ölçümleri: Sprint 2 (dev_search)",
        "",
        "> **Bu bir geliştirme ölçümüdür, tezin final sonucu değildir.** Yalnız `dev_search` "
        "bölmesi kullanıldı; `dev_confirm` ve `final_test` hiç ölçülmedi (needs §12.4).",
        "",
        f"- Split: `{first['split_id']}` (özet `{first['split_sha256'][:16]}…`), "
        "ana kategori capsule ([DEC-003](../decisions/DEC-003-category-and-split-lock.md))",
        "- Normal banka: kategori başına 90 eğitim görüntüsü, en fazla 5.000 patch; "
        "10 ayrı normal görüntü referans için",
        "- Pixel-AUROC 256×256 çözünürlükte hesaplandı",
        "- Güven aralığı: %95, katmanlı bootstrap (2.000 tekrar)",
        "- Yeniden üretmek için: `uv run adapt eval dev --category <kat> --model <model>` ve "
        "`uv run python scripts/render_dev_report.py`",
        "",
        "## Özet",
        "",
        "| Kategori | Model | Görüntü (kusurlu / normal) | AUROC [%95 GA] | AUPRC | Pixel-AUROC | "
        "ms/görüntü |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for c in CATEGORIES:
        for m, label in MODELS:
            if (c, m) not in data:
                continue
            r = data[(c, m)]
            image, ci = r["image"], r["image"]["auroc_ci95"]
            lines.append(
                f"| {c} | {label} | {image['n_anomalous']} / {image['n_normal']} | "
                f"**{fmt(image['auroc'])}** [{fmt(ci['low'])}–{fmt(ci['high'])}] | "
                f"{fmt(image['auprc'])} | {fmt(r['pixel']['pixel_auroc'])} | "
                f"{r['timing']['per_image_ms_mean']} |")
    lines += ["", "## Kusur türüne göre AUROC (her tür, bölmedeki bütün normallere karşı)", ""]
    for c in CATEGORIES:
        defects = sorted(data.get((c, "mobilenet"), {}).get("by_defect_type", {}))
        if not defects:
            continue
        lines += [f"### {c}", "", "| Kusur türü | Örnek | MobileNetV3 | Klasik |",
                  "|---|---:|---:|---:|"]
        for d in defects:
            mob = data[(c, "mobilenet")]["by_defect_type"][d]
            cla = data.get((c, "classic"), {}).get("by_defect_type", {}).get(d, {})
            lines.append(f"| `{d}` | {mob['n_anomalous']} | {fmt(mob['auroc'])} | "
                         f"{fmt(cla.get('auroc'))} |")
        lines.append("")
    lines += [
        "## Nasıl okunmalı?",
        "",
        "- **AUROC** ana metriktir: 1,0 kusursuz sıralama, 0,5 yazı tura.",
        "- **AUPRC** kusur oranına bağlıdır. Bu bölmelerde görüntülerin %70–83'ü kusurlu olduğu "
        "için AUPRC doğal olarak yüksektir; tek başına yorumlanmamalıdır.",
        "- Normal görüntü sayısı az (9–13) olduğu için güven aralıkları geniştir. İki model "
        "arasındaki farklar bu aralıklarla birlikte okunmalıdır.",
        "- Kusur türü başına örnek sayısı küçüktür (bazen 5–9); bu satırlar keşifseldir.",
        "",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Yazıldı: {OUT}")


if __name__ == "__main__":
    main()
