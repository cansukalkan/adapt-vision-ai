"""docs/results/final_v3_raw.json → docs/results/final_v3.md + final_v3.json (skorsuz özet)."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "docs" / "results" / "final_v3_raw.json"
PACKAGE = ROOT / "configs" / "protocol" / "final_v3.json"
CAT = {"screw": "Vida", "pill": "Hap", "wood": "Ahşap"}
MODEL = {"pc256": "v3 PatchCore 256", "v1": "v1 MobileNetV3"}
DEFECT = {"manipulated_front": "ön yüz bozuk", "scratch_head": "baş çiziği",
          "scratch_neck": "boyun çiziği", "thread_side": "diş yanı", "thread_top": "diş üstü",
          "color": "renk", "combined": "birden çok", "contamination": "kirlenme", "crack": "çatlak",
          "faulty_imprint": "hatalı baskı", "pill_type": "yanlış hap", "scratch": "çizik",
          "hole": "delik", "liquid": "sıvı lekesi"}


def f(v, d=3):
    return "—" if v is None else f"{v:.{d}f}".replace(".", ",")


def pct(v):
    return "—" if v is None else f"%{v * 100:.1f}".replace(".", ",")


def main() -> None:
    raw = json.loads(RAW.read_text(encoding="utf-8"))
    package = json.loads(PACKAGE.read_text(encoding="utf-8"))
    items = raw["items"]
    lines = [
        "# Final v3: Vida, Hap, Ahşap (DEC-010) — final test BİR KEZ",
        "",
        f"- **Çalışma:** `{raw['run_id']}` · paket `final_v3` (özet "
        f"`{package['frozen']['content_sha256'][:16]}…`, commit `d76a1dd`) · ön kayıt DEC-010 "
        f"(commit `{package['decision_commit']}`)",
        "- **Sıra kanıtı (git):** ön kayıt `50bfe58` → geliştirme araması `56b475b` → paket "
        "donduruldu `d76a1dd` → final bir kez çalıştı. İkinci çalıştırma reddedildi.",
        "- **Veri:** MVTec AD (Bergmann vd., CVPR 2019), kilitli `split_v1` `final_test` "
        "bölmesi. Bu üç kategorinin final görüntüleri ilk kez açıldı; 290 dosya manifest "
        "özetiyle doğrulandı.",
        "- **Eşikler:** final açılmadan, `dev_search`'te seçildi (Youden). Finalde ayar yapılmadı.",
        "",
        "## 1. Ana sonuç",
        "",
        "| Ürün | Model | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik "
        "| Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | \"Hep kusurlu\" |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---|---:|",
    ]
    for r in items:
        im, m = r["image"], r["at_youden"]
        ci, b, cm = im["auroc_ci95"], m["balanced_accuracy_ci95"], m["confusion"]
        bold = "**" if r["role"] == "ana" else ""
        lines.append(
            f"| {CAT[r['category']]} | {bold}{MODEL[r['model']]}{bold} | {bold}{f(im['auroc'])}"
            f"{bold} [{f(ci['low'], 2)}–{f(ci['high'], 2)}] | {bold}{pct(m['balanced_accuracy'])}"
            f"{bold} [{pct(b['low'])}–{pct(b['high'])}] | {pct(m['accuracy'])} "
            f"| {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['specificity'])} "
            f"| {f(m['f1'])} | {cm['tp']}/{cm['fn']}/{cm['fp']}/{cm['tn']} "
            f"| {pct(m['always_defect_accuracy'])} |")
    v3 = [r for r in items if r["model"] == "pc256"]
    v1 = [r for r in items if r["model"] == "v1"]

    def mean(rows, key):
        return sum(key(r) for r in rows) / len(rows)

    lines += [
        "",
        f"**Ortalama (3 ürün):** v3 AUROC {f(mean(v3, lambda r: r['image']['auroc']))}, "
        f"dengeli doğruluk {pct(mean(v3, lambda r: r['at_youden']['balanced_accuracy']))} · "
        f"v1 AUROC {f(mean(v1, lambda r: r['image']['auroc']))}, dengeli doğruluk "
        f"{pct(mean(v1, lambda r: r['at_youden']['balanced_accuracy']))}.",
        "",
        "## 2. Kusur türüne göre yakalama oranı (v3, Youden eşiği)",
        "",
        "| Ürün | Kusur türü | Örnek | Yakalanan | AUROC |",
        "|---|---|---:|---:|---:|",
    ]
    for r in v3:
        for d, v in r["by_defect"].items():
            lines.append(f"| {CAT[r['category']]} | {DEFECT.get(d, d)} | {v['n']} "
                         f"| {pct(v['recall'])} | {f(v['auroc'])} |")
    lines += [
        "",
        "## 3. İkincil eşik (yalnız normal görüntülerden, kusur görmeden)",
        "",
        "| Ürün | Model | Dengeli doğruluk | Duyarlılık | Özgüllük |",
        "|---|---|---:|---:|---:|",
    ]
    for r in items:
        n = r["at_normal_max"]
        lines.append(f"| {CAT[r['category']]} | {MODEL[r['model']]} | "
                     f"{pct(n['balanced_accuracy'])} | {pct(n['recall'])} | "
                     f"{pct(n['specificity'])} |")
    lines += [
        "",
        "## 4. Yorum ve sınırlar",
        "",
        "- **Vida ve hapta v3 belirgin şekilde daha iyi.**",
        "  - Vida: AUROC 0,592 → 0,973; dengeli doğruluk %59 → %92.",
        "  - Hap: AUROC 0,796 → 0,949; dengeli doğruluk %71 → %91.",
        "  - Güven aralıkları örtüşmüyor (vida) ya da çok az örtüşüyor (hap).",
        "- **Ahşapta v1 finalde kusursuz çıktı:** AUROC 1,000, dengeli doğruluk %100. v3 bunun "
        "biraz altında kaldı: 0,995 ve %97,8; bir delik görüntüsü kaçtı.",
        "  - Fark tek bir görüntüdür ve güven aralıkları örtüşür.",
        "  - Geliştirmede (dev_confirm) ise v3 daha iyiydi: %95,8 ve %70,8.",
        "  - Bunu olduğu gibi raporluyoruz; tek ürünlük farktan genel bir sonuç çıkarılmaz.",
        "- **v3'ün zayıf noktaları:**",
        "  - vidada \"ön yüz bozuk\" türünün yalnız %60'ı yakalandı;",
        "  - hapta \"çatlak\" türünün %70'i yakalandı.",
        "- **Sağlam örnek sayısı küçük:** 8–16 görüntü. Özgüllük ve dengeli doğruluk aralıkları "
        "bu yüzden geniştir.",
        "- **Kusur oranı yüksek (%74–85).** \"Hep kusurlu\" sütunu, her şeye kusurlu diyen bir "
        "modelin düz doğruluğudur. v3'ün düz doğruluğu üç üründe de bu değerin üstündedir. v1 "
        "ise vida ve hapta bu değerin altında kaldı.",
        "- **Normal-referans eşiği (ikincil)** Youden eşiğinden daha zayıf çıktı: kusur hiç "
        "görülmeden seçilen eşik daha temkinsizdir.",
        "- capsule, tile ve zipper için final sonucu `final_v1`'dir (v1 modeli, DEC-008) ve "
        "değişmedi.",
        "",
    ]
    (ROOT / "docs" / "results" / "final_v3.md").write_text("\n".join(lines), encoding="utf-8")
    summary = {"run_id": raw["run_id"], "package_sha256": package["frozen"]["content_sha256"],
               "items": [{k: v for k, v in r.items() if k != "scores"} for r in items]}
    (ROOT / "docs" / "results" / "final_v3.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Yazıldı: docs/results/final_v3.md")


if __name__ == "__main__":
    main()
