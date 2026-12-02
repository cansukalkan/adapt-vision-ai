"""docs/results/final_v4_raw.json → docs/results/final_v4.md + final_v4.json; ayrıca 12 ürünlük
v3 final özeti (DEC-010 + DEC-013): docs/results/final_v3_all.md."""

from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAT = {"bottle": "Şişe", "cable": "Kablo", "carpet": "Halı", "grid": "Izgara",
       "hazelnut": "Fındık", "leather": "Deri", "metal_nut": "Metal somun",
       "toothbrush": "Diş fırçası", "transistor": "Transistör", "screw": "Vida", "pill": "Hap",
       "wood": "Ahşap"}


def f(v, d=3):
    return "—" if v is None else f"{v:.{d}f}".replace(".", ",")


def pct(v):
    return "—" if v is None else f"%{v * 100:.1f}".replace(".", ",")


def row(r):
    im, m = r["image"], r["at_youden"]
    ci, b, cm = im["auroc_ci95"], m["balanced_accuracy_ci95"], m["confusion"]
    return (f"| {CAT[r['category']]} | {im['n']} | {f(im['auroc'])} [{f(ci['low'], 2)}–"
            f"{f(ci['high'], 2)}] | {pct(m['balanced_accuracy'])} [{pct(b['low'])}–"
            f"{pct(b['high'])}] | {pct(m['accuracy'])} | {pct(m['precision'])} | "
            f"{pct(m['recall'])} | {pct(m['specificity'])} | {f(m['f1'])} | "
            f"{cm['tp']}/{cm['fn']}/{cm['fp']}/{cm['tn']} | {pct(m['always_defect_accuracy'])} |")


HEADER = ["| Ürün | Görüntü | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik "
          "| Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | \"Hep kusurlu\" |",
          "|---|---:|---|---|---:|---:|---:|---:|---:|---|---:|"]


def main() -> None:
    raw = json.loads((ROOT / "docs/results/final_v4_raw.json").read_text("utf-8"))
    package = json.loads((ROOT / "configs/protocol/final_v4.json").read_text("utf-8"))
    items = raw["items"]
    mean_auc = statistics.mean(r["image"]["auroc"] for r in items)
    mean_ba = statistics.mean(r["at_youden"]["balanced_accuracy"] for r in items)
    lines = [
        "# Final v4: v3 Modeli, Final Testi Hiç Açılmamış 9 Ürün (DEC-013) — BİR KEZ", "",
        f"- **Çalışma:** `{raw['run_id']}` · paket `final_v4` (özet "
        f"`{package['frozen']['content_sha256'][:16]}…`) · ön kayıt DEC-013 (commit "
        f"`{package['decision_commit']}`)",
        "- **Sıra (git):** ön kayıt `93ea4ea` → geliştirme ölçümü `25e7eed` → paket donduruldu "
        "`0452c3f` → final bir kez çalıştı. İkinci çalıştırma reddedildi.",
        "- **Model:** DEC-010'da seçilen v3 (PatchCore 256); değişiklik yok. Eşikler final "
        "açılmadan `dev_search`'te seçildi; finalde ayar yapılmadı.",
        "- **Veri:** MVTec AD, kilitli `split_v1` `final_test`; 621 dosya manifest özetiyle "
        "doğrulandı.", "",
        "## 1. Sonuç", "", *HEADER, *[row(r) for r in items], "",
        f"**Ortalama (9 ürün):** AUROC {f(mean_auc)}, dengeli doğruluk {pct(mean_ba)}.", "",
        "## 2. Yorum ve sınırlar", "",
        "- **8 üründe güçlü sonuç.** AUROC 0,989–1,000, dengeli doğruluk %93,8–100.",
        "- **Diş fırçası zayıf:** AUROC 0,817, dengeli doğruluk %60,8; 12 kusurun 7'si kaçtı.",
        "  - Eşik, yalnız 5 sağlam görüntülü küçük bir geliştirme setinde seçildi ve o sete fazla "
        "uydu.",
        "  - Ön kayıt gereği ürün çıkarılmadı, eşik sonradan değiştirilmedi.",
        "  - Final görüntüsüne bakarak eşik ayarlamak, test verisine ayar yapmak olurdu.",
        "- **AUROC 1,000 iken düz doğruluk %100 olmayan ürünler** (metal somun %93,5, kablo "
        "%96,7): model kusurluyu sağlamdan kusursuz ayırıyor, ama geliştirmede seçilen eşik biraz "
        "yüksek kaldı. Eşik seçimi, sağlam örneği az olan geliştirme verisinin sınırıdır.",
        "- **Az örnek:** Sağlam görüntü sayısı 5–24. Güven aralıkları buna göre okunmalı.",
        "- Bu ürünlerin final testi ilk kez açıldı. capsule, tile ve zipper için tek final sonuç "
        "v1'dir (DEC-008).", ""]
    (ROOT / "docs/results/final_v4.md").write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "docs/results/final_v4.json").write_text(json.dumps(
        {"run_id": raw["run_id"], "package_sha256": package["frozen"]["content_sha256"],
         "items": [{k: v for k, v in r.items() if k != "scores"} for r in items]},
        ensure_ascii=False, indent=1), encoding="utf-8")

    v3 = json.loads((ROOT / "docs/results/final_v3.json").read_text("utf-8"))
    all_items = [r for r in v3["items"] if r["model"] == "pc256"] + items
    all_auc = statistics.mean(r["image"]["auroc"] for r in all_items)
    all_ba = statistics.mean(r["at_youden"]["balanced_accuracy"] for r in all_items)
    all_acc = statistics.mean(r["at_youden"]["accuracy"] for r in all_items)
    summary = [
        "# v3 Modelinin Final Sonuçları: 12 Ürün (DEC-010 + DEC-013)", "",
        "Her ürünün final testi **bir kez** açıldı. Eşikler geliştirme verisinde seçildi.",
        "",
        f"- vida, hap, ahşap: [final_v3.md](final_v3.md) (`{v3['run_id']}`);",
        f"- diğer 9 ürün: [final_v4.md](final_v4.md) (`{raw['run_id']}`).", "",
        *HEADER, *[row(r) for r in sorted(all_items, key=lambda r: CAT[r["category"]])], "",
        f"**12 ürün ortalaması:** AUROC **{f(all_auc)}**, dengeli doğruluk **{pct(all_ba)}**, "
        f"doğruluk **{pct(all_acc)}**.", "",
        "- **Zayıf ürünler:** diş fırçası (dengeli doğruluk %60,8) ve hap (%90,6). Raporda "
        "olduğu gibi duruyorlar.",
        "- **capsule, tile, zipper:** Final testi v1 ile açıldığı için (DEC-008) v3'ün final "
        "sonucu yoktur. v3'ün bu üçteki geliştirme sonucu "
        "[model_v3_dev.md](model_v3_dev.md)'dedir.", ""]
    (ROOT / "docs/results/final_v3_all.md").write_text("\n".join(summary), encoding="utf-8")
    print(f"Yazıldı · 9 ürün ort. AUROC {mean_auc:.3f}, BA {mean_ba:.3f} · 12 ürün ort. "
          f"AUROC {all_auc:.3f}, BA {all_ba:.3f}, doğruluk {all_acc:.3f}")


if __name__ == "__main__":
    main()
