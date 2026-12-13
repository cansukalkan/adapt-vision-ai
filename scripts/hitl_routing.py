# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 7 / DEC-018 §1: belirsizliğe göre yönlendirmenin geliştirme verisinde ölçümü.

Kural (R1, ön kayıtlı): vaka insana gider ⇔ skor/eşik oranı 0,85–1,15 bandında YA DA etkin model
(v3) ile klasik model kararın farklı tarafında. Diğerleri otomatik karar alır. Hiçbir ayar bu
ölçüme bakılarak seçilmez. Final test görüntülerine dokunulmaz (SplitGuard, ``labelled``).

v3 skorları ve eşikleri ``reports/tta/tta_consistency.json``'daki özgün görüntü skorlarıdır (aynı
etkin model, aynı sıra); burada yeniden hesaplanmaz, yalnız sıra ve etiket eşleşmesi doğrulanır.
Klasik model skoru vaka hattındakiyle aynı çağrıdır (``RealCaseTools.classic``).

Çalıştırma:  uv run python scripts/hitl_routing.py            (ölç + raporla)
             uv run python scripts/hitl_routing.py --render   (yalnız raporla)
Çıktı:       reports/hitl/routing.json, docs/results/hitl_routing.md
"""

from __future__ import annotations

import json
import sys
import time
from datetime import UTC, datetime

from adapt_vision.agents import router
from adapt_vision.config import get_settings
from adapt_vision.evaluation.model_search import labelled
from adapt_vision.files import write_json_atomic
from adapt_vision.vision import tta

ROOT = get_settings().project_root
TTA = ROOT / "reports" / "tta" / "tta_consistency.json"
OUT = ROOT / "reports" / "hitl" / "routing.json"
MD = ROOT / "docs" / "results" / "hitl_routing.md"
CATEGORIES = ("bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper")
PARTITIONS = ("dev_confirm", "dev_search")
TR = {"bottle": "şişe", "cable": "kablo", "capsule": "kapsül", "carpet": "halı", "grid": "ızgara",
      "hazelnut": "fındık", "leather": "deri", "metal_nut": "metal somun", "pill": "hap", "screw": "vida",
      "tile": "fayans", "toothbrush": "diş fırçası", "transistor": "transistör", "wood": "ahşap", "zipper": "fermuar"}
RULES = {"R0": "yalnız bant", "R1": "bant + model çelişkisi (ürünün kuralı)", "R2": "bant + dönüşüm tutarsızlığı (keşifsel)"}


def measure() -> dict:
    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.execution.worker import analyzer_paths

    tools = RealCaseTools(analyzer_paths(get_settings()))
    if not tools.patchcore:
        raise SystemExit("Etkin model PatchCore değil.")
    tta_rows = json.loads(TTA.read_text(encoding="utf-8"))["rows"]
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"rows": {}}
    for partition in PARTITIONS:
        for category in CATEGORIES:
            key = f"{partition}:{category}"
            if key in state["rows"]:
                continue
            t0 = time.perf_counter()
            items = labelled(tools.analyzer.guard, category, partition)
            previous = tta_rows[key]
            if len(items) != len(previous) or any(y != p["y"] for (_, y, _), p in zip(items, previous, strict=True)):
                raise SystemExit(f"{key}: TTA kaydı ile sıra/etiket uyuşmuyor.")
            rows = []
            for (path, y, defect), p in zip(items, previous, strict=True):
                classic = tools.classic(path, category)
                summary = tta.summarize(p["scores"], p["threshold"])
                rows.append({"path": path.relative_to(tools.paths.raw_root).as_posix(), "y": y, "defect": defect,
                             "score": p["scores"][0], "threshold": p["threshold"],
                             "classic_score": classic["score"], "classic_reference": classic["normal_reference_max"],
                             "classic_above": classic["above_reference"], "tta_consistent": summary["consistent"]})
            state["rows"][key] = rows
            state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
            write_json_atomic(state, OUT)
            print(f"{partition:11} {category:11} {len(rows):3} görüntü · {time.perf_counter() - t0:.0f} sn", flush=True)
    return state


def route(row: dict, rule: str) -> bool:
    """True → insana gider."""
    ratio = row["score"] / row["threshold"]
    near = router.is_ambiguous(ratio)
    if rule == "R0":
        return near
    if rule == "R1":
        return near or (row["score"] > row["threshold"]) != row["classic_above"]
    if rule == "R2":
        return near or not row["tta_consistent"]
    raise ValueError(rule)


def _cell(rows: list[dict], rule: str) -> dict:
    n = len(rows)
    human = [route(r, rule) for r in rows]
    pred = [r["score"] > r["threshold"] for r in rows]
    right = [p == bool(r["y"]) for p, r in zip(pred, rows, strict=True)]
    auto = [not h for h in human]
    n_auto = sum(auto)
    auto_right = sum(a and ok for a, ok in zip(auto, right, strict=True))
    wrong = n - sum(right)
    caught = sum(h and not ok for h, ok in zip(human, right, strict=True))

    def bal(correct_fn) -> float | None:
        tpr = [correct_fn(i) for i, r in enumerate(rows) if r["y"] == 1]
        tnr = [correct_fn(i) for i, r in enumerate(rows) if r["y"] == 0]
        if not tpr or not tnr:
            return None
        return (sum(tpr) / len(tpr) + sum(tnr) / len(tnr)) / 2

    auto_rows = [i for i, a in enumerate(auto) if a]
    auto_y = {rows[i]["y"] for i in auto_rows}
    auto_bal = None
    if auto_y == {0, 1}:
        tp = [right[i] for i in auto_rows if rows[i]["y"] == 1]
        tn = [right[i] for i in auto_rows if rows[i]["y"] == 0]
        auto_bal = (sum(tp) / len(tp) + sum(tn) / len(tn)) / 2
    return {
        "n": n, "n_auto": n_auto, "n_human": n - n_auto,
        "auto_share": n_auto / n if n else None,
        "auto_correct": auto_right, "auto_accuracy": auto_right / n_auto if n_auto else None,
        "auto_balanced_accuracy": auto_bal,
        "auto_errors": n_auto - auto_right,
        "v3_errors": wrong, "errors_routed_to_human": caught,
        "error_capture": caught / wrong if wrong else None,
        "v3_accuracy": sum(right) / n, "v3_balanced_accuracy": bal(lambda i: right[i]),
        # (b) insan yönlendirilen vakada doğru karar verirse (üst sınır)
        "system_accuracy_upper": (auto_right + (n - n_auto)) / n,
        "system_balanced_accuracy_upper": bal(lambda i: right[i] or human[i]),
        "reasons": {"near_boundary": sum(router.is_ambiguous(r["score"] / r["threshold"]) for r in rows),
                    "models_disagree": sum((r["score"] > r["threshold"]) != r["classic_above"] for r in rows),
                    "tta_inconsistent": sum(not r["tta_consistent"] for r in rows)},
    }


def analyze(state: dict) -> dict:
    out: dict = {"per_category": {}, "pooled": {}}
    for partition in PARTITIONS:
        allrows = []
        for category in CATEGORIES:
            rows = state["rows"][f"{partition}:{category}"]
            allrows += rows
            out["per_category"][f"{partition}:{category}"] = {rule: _cell(rows, rule) for rule in RULES}
        out["pooled"][partition] = {rule: _cell(allrows, rule) for rule in RULES}
    return out


def pct(x) -> str:
    return "—" if x is None else f"%{100 * x:.1f}".replace(".", ",")


def f(x, n=3) -> str:
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def finding(result: dict) -> list[str]:
    """Ölçümden sonra eklenen açık beyan: model çelişkisi sinyalinin bu veride katkısı."""
    r0, r1 = result["pooled"]["dev_confirm"]["R0"], result["pooled"]["dev_confirm"]["R1"]
    if r1["errors_routed_to_human"] > r0["errors_routed_to_human"]:
        return []
    return ["### Açık beyan: model çelişkisi bu veride ek hata yakalamadı\n",
            f"Yalnız bant kuralı (R0) da aynı hataları yakaladı ({r0['errors_routed_to_human']}/{r0['v3_errors']}) ve iş yükünü "
            f"{pct(r0['auto_share'])} azalttı; R1'de bu oran {pct(r1['auto_share'])}. Klasik model zayıf olduğu için çelişki sinyali "
            "çoğunlukla doğru vakaları insana gönderiyor. Ön kayıt gereği ürünün kuralı R1 olarak kaldı (ölçüme bakılarak değiştirilmedi). "
            "R0'a geçmek iş yükünü yaklaşık iki kat daha azaltır; bu, yeni bir ön kayıt ve ürün sahibinin kararını gerektirir.\n"]


def render(state: dict, result: dict) -> None:
    c = result["pooled"]["dev_confirm"]["R1"]
    s = result["pooled"]["dev_search"]["R1"]
    L = ["# İnsan Döngüde: Belirsizliğe Göre Yönlendirme (Öncelik 7, DEC-018 §1)\n",
         "- **Tarih:** " + datetime.now(UTC).strftime("%d.%m.%Y"),
         "- **Model:** etkin v3.2 (PatchCore 256) ve kayıtlı ürün eşikleri; ikinci görüş: klasik model (renk + gradyan histogramı).",
         "- **Veri:** 15 ürünün `dev_confirm` (birincil) ve `dev_search` (eşiğin seçildiği veri, iyimser) bölümleri. **Final test kullanılmadı.**",
         "- **Kural (ön kayıtlı, ölçümden önce yazıldı):** skor/eşik oranı 0,85–1,15 bandındaysa **ya da** v3 ile klasik model çelişiyorsa vaka insana gider; diğerleri otomatik karar alır.",
         "- **Ham veri:** `reports/hitl/routing.json`. Hiçbir ayar bu ölçüme bakılarak seçilmedi.\n",
         "## Kısa sonuç\n",
         f"- **İnsan iş yükü {pct(c['auto_share'])} azaldı** (`dev_confirm`: {c['n_auto']}/{c['n']} vaka otomatik geçti; önceden her vaka insana gidiyordu).",
         f"- **Otomatik geçen vakalarda doğruluk {pct(c['auto_accuracy'])}** ({c['auto_correct']}/{c['n_auto']}; dengeli doğruluk {f(c['auto_balanced_accuracy'])}). "
         f"v3'ün tek başına doğruluğu bütün vakalarda {pct(c['v3_accuracy'])}.",
         f"- **v3'ün hatalarının {c['errors_routed_to_human']}/{c['v3_errors']} kadarı insana yönlendirildi** ({pct(c['error_capture'])}); "
         f"{c['auto_errors']} hata otomatik geçti.",
         f"- İnsan yönlendirilen vakalarda doğru karar verirse sistem doğruluğu {pct(c['system_accuracy_upper'])} olur (üst sınır; gerçek insan doğruluğu değerlendirici çalışmasında ölçülür). "
         f"İnsan v3'ü aynen onaylarsa {pct(c['v3_accuracy'])} kalır (alt sınır).",
         f"- `dev_search`te (iyimser): iş yükü {pct(s['auto_share'])} azaldı, otomatik doğruluk {pct(s['auto_accuracy'])}, hataların {pct(s['error_capture'])}'i insana gitti.\n",
         *finding(result),
         "## Kurallar karşılaştırması (havuzlanmış)\n",
         "| Bölüm | Kural | Otomatik pay (iş yükü azalması) | Otomatik doğruluk | Otomatik hata | Yakalanan hata | Sistem doğruluğu (üst sınır) |",
         "|---|---|---|---|---|---|---|"]
    for partition in PARTITIONS:
        for rule, label in RULES.items():
            x = result["pooled"][partition][rule]
            L.append(f"| `{partition}` | {rule}: {label} | {pct(x['auto_share'])} ({x['n_auto']}/{x['n']}) | {pct(x['auto_accuracy'])} | "
                     f"{x['auto_errors']} | {x['errors_routed_to_human']}/{x['v3_errors']} | {pct(x['system_accuracy_upper'])} |")
    r = result["pooled"]["dev_confirm"]["R1"]["reasons"]
    L += ["", f"Yönlendirme nedenleri (`dev_confirm`, bir vaka birden çok nedene sahip olabilir): sınıra yakın {r['near_boundary']}, "
          f"modeller çelişiyor {r['models_disagree']}, dönüşüm tutarsızlığı {r['tta_inconsistent']} (yalnız R2'de kullanılır).\n",
          "## Ürün başına (`dev_confirm`, R1)\n",
          "| Ürün | n | Otomatik | Otomatik doğruluk | v3 hatası | İnsana giden hata | Sınıra yakın | Çelişki |",
          "|---|---|---|---|---|---|---|---|"]
    for cat in CATEGORIES:
        x = result["per_category"][f"dev_confirm:{cat}"]["R1"]
        L.append(f"| {TR[cat]} | {x['n']} | {x['n_auto']} ({pct(x['auto_share'])}) | {pct(x['auto_accuracy'])} | {x['v3_errors']} | "
                 f"{x['errors_routed_to_human']} | {x['reasons']['near_boundary']} | {x['reasons']['models_disagree']} |")
    L += ["", "## Nasıl okunmalı\n",
          "- **Otomatik pay**, insanın artık bakmak zorunda olmadığı vakaların oranıdır. Otomatik geçen vaka da kaydedilir; insan isterse açıp düzeltebilir.",
          "- **Otomatik hata**, insana hiç gitmeden yanlış karar alan vakadır; yönlendirmenin asıl bedeli budur.",
          "- Klasik model zayıf bir modeldir (bazı ürünlerde AUROC 0,7 civarı); çelişki sinyali bu yüzden çok vakayı insana gönderir. Bu bilinçli bir güvenlik payıdır: kural, iş yükünü azaltmayı hatayı kaçırmamaya göre ikinci planda tutar.",
          "- Örnek sayısı küçüktür (ürün başına 14–40 vaka); oranlar yön göstericidir.\n",
          "## Arayüzde\n",
          "Vaka hattının sonunda **Yönlendirme** adımı (Hata Analisti) bu kuralı uygular. Net vaka **\"Otomatik karar\"** durumuyla kapanır ve "
          "İnsan Onay Masası'nın kuyruğuna girmez; sınıra yakın ya da çelişkili vaka **\"İnsan onayı bekliyor\"** olur. Nedeni vaka ekranında yazılıdır."]
    MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    state = json.loads(OUT.read_text(encoding="utf-8")) if "--render" in sys.argv else measure()
    result = analyze(state)
    state["analysis"] = result
    write_json_atomic(state, OUT)
    render(state, result)
    for partition, p in result["pooled"].items():
        for rule, x in p.items():
            print(partition, rule, f"auto {x['n_auto']}/{x['n']} acc {x['auto_accuracy']:.3f} caught {x['errors_routed_to_human']}/{x['v3_errors']}")


if __name__ == "__main__":
    main()
