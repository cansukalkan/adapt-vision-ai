# ruff: noqa: E501  (rapor metin kalıpları)
"""docs/results/final_v5_raw.json → final_v5.md + final_v5.json; ayrıca 15 ürünlük v3 final özeti
(DEC-010 + DEC-013 + DEC-014): docs/results/final_v3_all.md.

12 ürünlük ön kayıtlı ortalama (final görüntüleri ilk kez açılan ürünler) ayrıca korunur; kapsül,
fayans ve fermuar "ikinci değerlendirme" olarak işaretlenir (DEC-014).
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from render_final_v4 import CAT, HEADER, f, pct, row  # noqa: E402

CAT.update({"capsule": "Kapsül", "tile": "Fayans", "zipper": "Fermuar"})  # row() aynı sözlüğü okur
V1_FINAL = {"capsule": 0.842, "tile": 0.909, "zipper": 0.784}  # DEC-008, final_v1.md


def load(name: str) -> dict:
    return json.loads((ROOT / "docs" / "results" / name).read_text("utf-8"))


def mean(items, key):
    return statistics.mean(key(r) for r in items)


def main() -> None:
    raw = load("final_v5_raw.json")
    package = json.loads((ROOT / "configs/protocol/final_v5.json").read_text("utf-8"))
    items = raw["items"]
    lines = [
        "# Final v5: v3 Modeli, Kapsül · Fayans · Fermuar (DEC-014) — BİR KEZ", "",
        f"- **Çalışma:** `{raw['run_id']}` · paket `final_v5` (özet "
        f"`{package['frozen']['content_sha256'][:16]}…`) · ön kayıt DEC-014 (commit "
        f"`{package['decision_commit']}`)",
        "- **Sıra (git):** ön kayıt `a59ce8d` → paket donduruldu `852a310` → final bir kez çalıştı "
        "(`releases/sprint-06/final_v5_run.log`). İkinci çalıştırma reddedildi.",
        "- **Model ve eşikler:** v3 (PatchCore 256), DEC-010'da seçildi; bu üç ürünün eşikleri "
        "DEC-010'da `dev_search`'te seçildi ve o tarihten beri değişmedi.",
        "- **Veri:** MVTec AD, kilitli `split_v1` `final_test`; 279 dosya manifest özetiyle doğrulandı.",
        "- **Açık beyan:** Bu üç ürünün final görüntüleri DEC-008'de **v1 ile bir kez görüldü**. "
        "v3 için ilk ve tek değerlendirmedir; final görüntüleri hiçbir seçimde ya da ayarda "
        "kullanılmadı. Yine de aynı görüntülerin ikinci kez kullanıldığı bilinmeli; bu yüzden bu "
        "üç ürün toplu tablolarda ayrı işaretlenir.", "",
        "## 1. Sonuç", "", *HEADER, *[row(r) for r in items], "",
        f"**Ortalama (3 ürün):** AUROC {f(mean(items, lambda r: r['image']['auroc']))}, dengeli "
        f"doğruluk {pct(mean(items, lambda r: r['at_youden']['balanced_accuracy']))}.", "",
        "## 2. Aynı final görüntülerinde v1 ve v3", "",
        "| Ürün | v1 AUROC (DEC-008) | v3 AUROC (DEC-014) | Fark |", "|---|---:|---:|---:|",
        *[f"| {CAT[r['category']]} | {f(V1_FINAL[r['category']])} | {f(r['image']['auroc'])} | "
          f"+{f(r['image']['auroc'] - V1_FINAL[r['category']])} |" for r in items], "",
        "v3 bu görüntüleri görmeden donduruldu; fark bir seçim yanlılığından gelmez. v1 sonuçları "
        "değişmedi.", "",
        "## 3. Yorum", "",
        "- **Fayans:** kusursuz (AUROC 1,000; 32 kusurun hepsi yakalandı, yanlış alarm yok).",
        "- **Kapsül:** 43 kusurun 41'i yakalandı, yanlış alarm yok.",
        "- **Fermuar:** bütün kusurlar yakalandı; 13 sağlam görüntünün 2'si yanlış alarm.",
        "- Sağlam görüntü sayısı 9–13; güven aralıkları buna göre okunmalı.", ""]
    (ROOT / "docs/results/final_v5.md").write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "docs/results/final_v5.json").write_text(json.dumps(
        {"run_id": raw["run_id"], "package_sha256": package["frozen"]["content_sha256"],
         "items": [{k: v for k, v in r.items() if k != "scores"} for r in items]},
        ensure_ascii=False, indent=1), encoding="utf-8")

    v3 = load("final_v3.json")
    v4 = load("final_v4.json")
    pre = [r for r in v3["items"] if r["model"] == "pc256"] + v4["items"]
    every = pre + items
    marked = {r["category"] for r in items}

    def summary_row(r):
        text = row(r)
        if r["category"] in marked:
            name = CAT[r["category"]]
            text = text.replace(f"| {name} |", f"| {name} ² |", 1)
        return text

    stat = lambda xs, k: mean(xs, k)  # noqa: E731
    summary = [
        "# v3 Modelinin Final Sonuçları: 15 Ürün (DEC-010 + DEC-013 + DEC-014)", "",
        "Her ürün v3 ile **bir kez** ölçüldü. Eşikler geliştirme verisinde (dev_search) seçildi.", "",
        f"- vida, hap, ahşap: [final_v3.md](final_v3.md) (`{v3['run_id']}`);",
        f"- 9 ürün: [final_v4.md](final_v4.md) (`{v4['run_id']}`);",
        f"- kapsül, fayans, fermuar ²: [final_v5.md](final_v5.md) (`{raw['run_id']}`).", "",
        *HEADER, *[summary_row(r) for r in sorted(every, key=lambda r: CAT[r["category"]])], "",
        "² İkinci değerlendirme (DEC-014): bu üç ürünün final görüntüleri DEC-008'de v1 ile bir kez "
        "görüldü; v3 için ilk ve tek ölçümdür, ayar yapılmadı.", "",
        "| Ortalama | Ürün | AUROC | Dengeli doğruluk | Doğruluk |", "|---|---:|---:|---:|---:|",
        f"| **15 ürün** (hepsi) | 15 | **{f(stat(every, lambda r: r['image']['auroc']))}** | "
        f"**{pct(stat(every, lambda r: r['at_youden']['balanced_accuracy']))}** | "
        f"**{pct(stat(every, lambda r: r['at_youden']['accuracy']))}** |",
        f"| 12 ürün (final görüntüleri ilk kez açılanlar; DEC-010 + DEC-013) | 12 | "
        f"{f(stat(pre, lambda r: r['image']['auroc']))} | "
        f"{pct(stat(pre, lambda r: r['at_youden']['balanced_accuracy']))} | "
        f"{pct(stat(pre, lambda r: r['at_youden']['accuracy']))} |", "",
        "- **Zayıf ürünler:** diş fırçası (dengeli doğruluk %60,8) ve hap (%90,6). Raporda olduğu "
        "gibi duruyorlar.", ""]
    (ROOT / "docs/results/final_v3_all.md").write_text("\n".join(summary), encoding="utf-8")
    print(f"Yazıldı · 15 ürün ort. AUROC {stat(every, lambda r: r['image']['auroc']):.3f}, BA "
          f"{stat(every, lambda r: r['at_youden']['balanced_accuracy']):.3f}, doğruluk "
          f"{stat(every, lambda r: r['at_youden']['accuracy']):.3f} · 12 ürün AUROC "
          f"{stat(pre, lambda r: r['image']['auroc']):.3f}")


if __name__ == "__main__":
    main()
