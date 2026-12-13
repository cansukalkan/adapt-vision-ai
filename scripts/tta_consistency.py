# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 6 / A: dönüşüm altında tutarlılık kanıtının geliştirme verisinde ölçümü.

Etkin model (v3, kayıtlı eşikler) ile her geliştirme görüntüsünün ürüne uygun kopyaları
(``vision/tta.py``) skorlanır. Hiçbir ayar bu ölçüme bakılarak seçilmez; dönüşüm listesi
ölçümden önce yazıldı. Final test görüntülerine dokunulmaz (SplitGuard).

Sorular:
1. Kopyaların ortalama skoru, tek görüntüye göre AUROC'u değiştiriyor mu?
2. Tutarsızlık (kopyaların farklı karar vermesi) modelin yanıldığı vakalarda daha mı sık?
   Öyleyse "ek kanıt" insan için gerçekten bilgi taşır.

Çalıştırma:  uv run python scripts/tta_consistency.py
Çıktı:       reports/tta/tta_consistency.json, docs/results/tta_consistency.md
"""

from __future__ import annotations

import json
import statistics
import sys
import time
from datetime import UTC, datetime

from adapt_vision.config import get_settings
from adapt_vision.evaluation.metrics import image_metrics
from adapt_vision.evaluation.model_search import labelled
from adapt_vision.files import write_json_atomic
from adapt_vision.vision import tta

ROOT = get_settings().project_root
OUT = ROOT / "reports" / "tta" / "tta_consistency.json"
MD = ROOT / "docs" / "results" / "tta_consistency.md"
CATEGORIES = ("bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper")
PARTITIONS = ("dev_search", "dev_confirm")
TR = {"bottle": "şişe", "cable": "kablo", "capsule": "kapsül", "carpet": "halı", "grid": "ızgara",
      "hazelnut": "fındık", "leather": "deri", "metal_nut": "metal somun", "pill": "hap", "screw": "vida",
      "tile": "fayans", "toothbrush": "diş fırçası", "transistor": "transistör", "wood": "ahşap", "zipper": "fermuar"}


def measure() -> dict:
    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.execution.worker import analyzer_paths

    tools = RealCaseTools(analyzer_paths(get_settings()))
    if not tools.patchcore:
        raise SystemExit("Etkin model PatchCore değil.")
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"rows": {}}
    for partition in PARTITIONS:
        for category in CATEGORIES:
            key = f"{partition}:{category}"
            if key in state["rows"]:
                continue
            t0 = time.perf_counter()
            rows = []
            for path, label, defect in labelled(tools.analyzer.guard, category, partition):
                result = tools.consistency_scores(path, category)
                rows.append({"y": label, "defect": defect, "views": result["views"],
                             "scores": result["scores"], "threshold": result["threshold"]})
            state["rows"][key] = rows
            state["tta_version"] = tta.TTA_VERSION
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT)
            print(f"{partition:11} {category:11} {len(rows):3} görüntü · {time.perf_counter() - t0:.0f} sn", flush=True)
    return state


def analyze(state: dict) -> dict:
    out = {"per_category": {}, "pooled": {}}
    for partition in PARTITIONS:
        pooled = {"n": 0, "wrong": 0, "wrong_inconsistent": 0, "right": 0, "right_inconsistent": 0}
        for category in CATEGORIES:
            rows = state["rows"][f"{partition}:{category}"]
            y = [r["y"] for r in rows]
            single = [r["scores"][0] for r in rows]
            mean = [statistics.fmean(r["scores"]) for r in rows]
            sums = [tta.summarize(r["scores"], r["threshold"]) for r in rows]
            wrong = [s["original_defect"] != bool(r["y"]) for s, r in zip(sums, rows, strict=True)]
            inconsistent = [not s["consistent"] for s in sums]
            cell = {
                "n": len(rows), "views": rows[0]["views"],
                "auroc_single": image_metrics(y, single)["auroc"],
                "auroc_mean": image_metrics(y, mean)["auroc"],
                "cv_normal": statistics.fmean(s["cv"] for s, r in zip(sums, rows, strict=True) if r["y"] == 0),
                "cv_defect": statistics.fmean(s["cv"] for s, r in zip(sums, rows, strict=True) if r["y"] == 1),
                "inconsistent": sum(inconsistent),
                "wrong": sum(wrong),
                "wrong_inconsistent": sum(w and i for w, i in zip(wrong, inconsistent, strict=True)),
                "right_inconsistent": sum((not w) and i for w, i in zip(wrong, inconsistent, strict=True)),
            }
            out["per_category"][f"{partition}:{category}"] = cell
            pooled["n"] += cell["n"]
            pooled["wrong"] += cell["wrong"]
            pooled["wrong_inconsistent"] += cell["wrong_inconsistent"]
            pooled["right"] += cell["n"] - cell["wrong"]
            pooled["right_inconsistent"] += cell["right_inconsistent"]
        cells = [out["per_category"][f"{partition}:{c}"] for c in CATEGORIES]
        pooled["auroc_single_mean"] = statistics.fmean(c["auroc_single"] for c in cells)
        pooled["auroc_mean_mean"] = statistics.fmean(c["auroc_mean"] for c in cells)
        pooled["p_inconsistent_given_wrong"] = pooled["wrong_inconsistent"] / pooled["wrong"] if pooled["wrong"] else None
        pooled["p_inconsistent_given_right"] = pooled["right_inconsistent"] / pooled["right"] if pooled["right"] else None
        out["pooled"][partition] = pooled
    return out


def f(x, n=3):
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def summary_lines(result: dict) -> list[str]:
    s, c = result["pooled"]["dev_search"], result["pooled"]["dev_confirm"]
    cells = result["per_category"]
    drops = sorted((cells[f"dev_confirm:{k}"]["auroc_mean"] - cells[f"dev_confirm:{k}"]["auroc_single"], k)
                    for k in CATEGORIES)[:2]
    noisy = max(CATEGORIES, key=lambda k: cells[f"dev_confirm:{k}"]["inconsistent"] / cells[f"dev_confirm:{k}"]["n"])
    nc = cells[f"dev_confirm:{noisy}"]
    return [
        "## Kısa sonuç\n",
        f"1. **Tutarsızlık hatanın işareti.** `dev_confirm`de modelin yanıldığı görüntülerde kopyaların tutarsız olma oranı "
        f"%{100 * c['p_inconsistent_given_wrong']:.0f} ({c['wrong_inconsistent']}/{c['wrong']}); doğru bildiği görüntülerde %{100 * c['p_inconsistent_given_right']:.0f} "
        f"({c['right_inconsistent']}/{c['right']}). "
        f"`dev_search`te %{100 * s['p_inconsistent_given_wrong']:.0f}'e karşı %{100 * s['p_inconsistent_given_right']:.0f} (orada eşik de seçildiği için iyimser). "
        "Yani \"tutarsız\" uyarısı insanın dikkatini gerçekten hatalı vakalara yönlendiriyor.",
        f"2. **Ama özgül değil.** Doğru kararların da yaklaşık beşte birinde kopyalar tutarsız; en çok {TR[noisy]}de "
        f"({nc['inconsistent']}/{nc['n']}). Bu yüzden tutarsızlık kendi başına \"hata\" demek değildir, \"insan baksın\" demektir.",
        f"3. **Kopyaların ortalaması karar için kullanılmamalı.** Ortalama AUROC `dev_confirm`de {f(c['auroc_single_mean'], 4)} → "
        f"{f(c['auroc_mean_mean'], 4)} düştü; en çok {TR[drops[0][1]]} ({f(drops[0][0])}) ve {TR[drops[1][1]]} ({f(drops[1][0])}). "
        "Banka yalnız özgün yöndeki görüntülerden kurulduğu için döndürülmüş kopyalar bazı ürünlerde normali de \"farklı\" gösteriyor. "
        "Bu nedenle etkin modelin kararı değişmedi; kopyalar yalnız ek kanıt olarak gösteriliyor.\n",
    ]


def render(state: dict, result: dict) -> None:
    L = ["# Dönüşüm Altında Tutarlılık Kanıtı (\"Ek kanıt iste\", Öncelik 6 / A)\n",
         "- **Tarih:** " + datetime.now(UTC).strftime("%d.%m.%Y"),
         "- **Model:** etkin v3 (PatchCore 256) ve kayıtlı ürün eşikleri. Hiçbir ayar bu ölçüme bakılarak seçilmedi.",
         "- **Veri:** `dev_search` ve `dev_confirm`. Final test kullanılmadı.",
         f"- **Ham veri:** `reports/tta/tta_consistency.json` · dönüşüm sürümü `{state.get('tta_version')}`.\n",
         *summary_lines(result),
         "## Açık beyan: bu \"farklı açı\" değildir\n",
         "MVTec AD'de her örnek **tek bir fotoğraftır**; aynı nesnenin başka açıdan çekilmiş hâli yoktur. "
         "Buradaki kopyalar aynı fotoğrafın döndürülmüş, aynalanmış ve hafifçe yakınlaştırılmış hâlleridir. "
         "Bu yüzden özellik \"farklı açı\" değil, **dönüşüm altında tutarlılık kanıtı** olarak adlandırıldı. "
         "Gerçek çok açılı kanıt için Real-IAD gibi çok açılı bir veri seti gerekir (B seçeneği).\n",
         "## Dönüşümler\n",
         "| Ürün grubu | Ürünler | Kopyalar |", "|---|---|---|",
         f"| Yönü serbest | {', '.join(TR[c] for c in CATEGORIES if c in tta.FREE_ORIENTATION)} | özgün, yatay/dikey aynalama, 90°/180°/270°, 5°, %10 yakınlaştırma (8) |",
         f"| Yönü sabit, aynalanabilir | {', '.join(TR[c] for c in CATEGORIES if c in tta.MIRROR_SAFE)} | özgün, ±5°, %5 ve %10 yakınlaştırma, yatay aynalama (6) |",
         f"| Yönü sabit | {', '.join(TR[c] for c in CATEGORIES if c not in tta.FREE_ORIENTATION | tta.MIRROR_SAFE)} | özgün, ±5°, %5 ve %10 yakınlaştırma (5) |",
         "\nNeden: kapsüldeki yazı aynada ters okunur, kablodaki renk sırası aynada yer değiştirir (MVTec'te `cable_swap` kusuru), "
         "metal somunda aynalama `flip` kusurunun kendisidir. Küçük döndürmede boş köşe kalmasın diye görüntü merkezden kırpılır.\n"]
    for partition in PARTITIONS:
        p = result["pooled"][partition]
        L += [f"## `{partition}`\n",
              f"- Ortalama AUROC (15 ürün): tek görüntü **{f(p['auroc_single_mean'], 4)}**, kopyaların ortalaması **{f(p['auroc_mean_mean'], 4)}**.",
              f"- Kopyaların tutarsız olma oranı: modelin yanıldığı görüntülerde **{f(p['p_inconsistent_given_wrong'], 2)}** ({p['wrong_inconsistent']}/{p['wrong']}), "
              f"doğru bildiği görüntülerde **{f(p['p_inconsistent_given_right'], 2)}** ({p['right_inconsistent']}/{p['right']}).\n",
              "| Ürün | n | AUROC tek | AUROC ortalama | Yayılım (CV) sağlam | Yayılım (CV) kusurlu | Tutarsız | Hatalı | Hatalı ve tutarsız |",
              "|---|---|---|---|---|---|---|---|---|"]
        for c in CATEGORIES:
            x = result["per_category"][f"{partition}:{c}"]
            L.append(f"| {TR[c]} | {x['n']} | {f(x['auroc_single'])} | {f(x['auroc_mean'])} | {f(x['cv_normal'])} | {f(x['cv_defect'])} | "
                     f"{x['inconsistent']} | {x['wrong']} | {x['wrong_inconsistent']} |")
        L.append("")
    L += ["## Nasıl okunmalı\n",
          "- **Tutarlı** (bütün kopyalar aynı kararı veriyor): karar küçük dönüşümlere dayanıklı. Bu, kararın **doğru** olduğunu kanıtlamaz; yalnız kırılgan olmadığını gösterir.",
          "- **Tutarsız** (kopyalar farklı karar veriyor): skor eşiğe yakın, karar dönüşümle değişiyor. Bu vakada insan kararı ya da gerçek yeni bir fotoğraf gerekir.",
          "- Tutarsızlık hatalı vakalarda doğru vakalardan daha sıksa, \"ek kanıt\" insana gerçekten bilgi veriyor demektir. Oranlar yukarıda; örnek sayısı küçük olduğu için yön göstericidir, kesin değildir.",
          "- Kopyaların ortalama skoru etkin modelin kararını **değiştirmez**; vaka ekranında yalnız ek kanıt olarak gösterilir.\n",
          "## Arayüzde\n",
          "İnsan Onay Masası'nda **Ek kanıt iste** seçilince Isı Haritası Uzmanı bir `case_evidence` işi alır, kopyaları skorlar ve vaka ekranında "
          "ısı haritalarıyla yan yana gösterir (vaka başına 3–5 sn, CPU). Vaka durumu \"Ek kanıt istendi\" kalır; son karar insanındır.\n",
          "![Izgara: 8 kopya, hepsi kusurlu (tutarlı)](figures/ek_kanit_izgara.png)"]
    MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    state = json.loads(OUT.read_text(encoding="utf-8")) if "--render" in sys.argv else measure()
    result = analyze(state)
    state["analysis"] = result
    write_json_atomic(state, OUT)
    render(state, result)
    for partition, p in result["pooled"].items():
        print(partition, json.dumps(p, ensure_ascii=False))


if __name__ == "__main__":
    main()
