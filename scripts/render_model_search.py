"""reports/model_search/v3_search.json → docs/results/model_v3_dev.md (+ özet JSON)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "reports" / "model_search" / "v3_search.json"
OUT_MD = ROOT / "docs" / "results" / "model_v3_dev.md"
OUT_JSON = ROOT / "docs" / "results" / "model_v3_dev.json"
CATEGORY_TR = {"capsule": "Kapsül", "tile": "Fayans", "zipper": "Fermuar", "screw": "Vida",
               "pill": "Hap", "wood": "Ahşap"}
LABEL = {"v1": "v1 MobileNetV3 (mevcut)", "pc224": "PatchCore 224", "pc256": "PatchCore 256",
         "pc320": "PatchCore 320"}


def f(value, digits=3):
    return "—" if value is None else f"{value:.{digits}f}".replace(".", ",")


def pct(value):
    return "—" if value is None else f"%{value * 100:.1f}".replace(".", ",")


def main() -> None:
    state = json.loads(SOURCE.read_text(encoding="utf-8"))
    cells = {(c["candidate"], c["category"]): c for c in state["cells"]}
    selection = state["selection"]
    chosen = selection["chosen"]
    cats = [c for c in CATEGORY_TR if any(k[1] == c for k in cells)]
    lines = [
        "# Muayene Modeli v3: Geliştirme Sonuçları (DEC-010)",
        "",
        "> **Bu bir geliştirme ölçümüdür, final sonucu değildir.** Yalnız `dev_search` (seçim ve "
        "eşik) ve `dev_confirm` (rapor) kullanıldı; `final_test`'e dokunulmadı. Kurallar sonuçtan "
        "önce yazıldı: [DEC-010](../decisions/DEC-010-inspection-model-v3-preregistration.md) "
        "(commit `50bfe58`).",
        "",
        f"- Veri: MVTec AD (Bergmann vd., CVPR 2019), kilitli `split_v1` · Güncelleme: "
        f"{state.get('updated_at', '—')}",
        "- Metrik sözlüğü:",
        "  - **AUROC:** eşiksiz ayırma gücü (1 = kusursuz, 0,5 = yazı-tura);",
        "  - **dengeli doğruluk:** (duyarlılık + özgüllük) / 2;",
        "  - **duyarlılık:** kusurluların yakalanan oranı;",
        "  - **özgüllük:** sağlamlara 'sağlam' deme oranı.",
        "",
        "## 1. Aday seçimi (dev_search, DEC-010 §3)",
        "",
        "| Aday | " + " | ".join(CATEGORY_TR[c] for c in cats) + " | **Ortalama** | ms/görüntü |",
        "|---|" + "---:|" * (len(cats) + 2),
    ]
    for s in selection["summary"]:
        row = [f(cells[(s["candidate"], c)]["dev_search"]["auroc"]) if (s["candidate"], c) in cells
               else "—" for c in cats]
        mark = " ✅" if s["candidate"] == chosen else ""
        lines.append(f"| {LABEL[s['candidate']]}{mark} | " + " | ".join(row)
                     + f" | **{f(s['mean_dev_search_auroc'])}** | {s['mean_ms_per_image']:.0f} |")
    lines += ["", f"**Seçilen:** {LABEL.get(chosen, chosen)}. Gerekçe: {selection['reason']}.", ""]

    for candidate in ("v1", chosen):
        if candidate is None:
            continue
        lines += [
            f"## {'2' if candidate == 'v1' else '3'}. {LABEL[candidate]}: dev_confirm "
            "(ayarlamada kullanılmadı)",
            "",
            "Eşik: dev_search'te dengeli doğruluğu en yüksek yapan skor (Youden).",
            "",
            "| Ürün | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik "
            "| Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | \"Hep kusurlu\" doğruluğu |",
            "|---|---|---|---:|---:|---:|---:|---:|---|---:|",
        ]
        for c in cats:
            cell = cells.get((candidate, c))
            if not cell:
                continue
            conf, ci = cell["dev_confirm"], cell["dev_confirm"]["auroc_ci95"]
            m = cell["confirm_at_youden"]
            bci = m["balanced_accuracy_ci95"]
            cm = m["confusion"]
            lines.append(
                f"| {CATEGORY_TR[c]} | {f(conf['auroc'])} [{f(ci['low'], 2)}–{f(ci['high'], 2)}] "
                f"| {pct(m['balanced_accuracy'])} [{pct(bci['low'])}–{pct(bci['high'])}] "
                f"| {pct(m['accuracy'])} | {pct(m['precision'])} | {pct(m['recall'])} "
                f"| {pct(m['specificity'])} | {f(m['f1'])} "
                f"| {cm['tp']}/{cm['fn']}/{cm['fp']}/{cm['tn']} "
                f"| {pct(m['always_defect_accuracy'])} |")
        lines.append("")

    if chosen:
        lines += ["## 4. İkincil eşik: yalnız normal görüntülerden (kusur görmeden)", "",
                  "| Ürün | Eşik | Dengeli doğruluk | Duyarlılık | Özgüllük |",
                  "|---|---:|---:|---:|---:|"]
        for c in cats:
            cell = cells.get((chosen, c))
            if cell:
                m = cell["confirm_at_normal_max"]
                lines.append(f"| {CATEGORY_TR[c]} | {f(m['threshold'])} | "
                             f"{pct(m['balanced_accuracy'])} | {pct(m['recall'])} | "
                             f"{pct(m['specificity'])} |")
        lines.append("")

    lines += [
        "## 5. Okuma notları",
        "",
        "- Geliştirme bölmelerinde sağlam görüntü azdır (4–17). Özgüllük ve dengeli doğruluk "
        "aralıkları bu yüzden geniştir.",
        "- \"Hep kusurlu\" sütunu, her görüntüye kusurlu diyen bir modelin alacağı düz "
        "doğruluktur. "
        "Düz doğruluk bu değerin üstünde değilse anlamlı değildir.",
        "- capsule, tile ve zipper için final sonuçları (`final_v1`, v1 modeli) değişmez. Buradaki "
        "sayılar geliştirme doğrulamasıdır.",
        "- Yeniden üretmek: `uv run python scripts/model_search_v3.py` ve "
        "`uv run python scripts/render_model_search.py`.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")
    summary = {"selection": selection, "cells": [
        {k: v for k, v in c.items() if k != "scores"} for c in state["cells"]]}
    OUT_JSON.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Yazıldı: {OUT_MD}")


if __name__ == "__main__":
    main()
