# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 7 / DEC-018 §2.2: geri besleme döngüsünün (aktif öğrenme) geliştirme verisinde simülasyonu.

Her üründe ``dev_search`` sağlam görüntüleri sabit tohumla ikiye bölünür: akış yarısı ve kalibrasyon
yarısı. Akış yarısında v3'ün insana göndereceği (oran ≥ 0,85) sağlamlar "insan onaylı sağlam"
sayılır ve bellek bankasına eklenir. Eşik kalibrasyon yarısında (eklenenler hariç) Youden ile
yeniden seçilir. Üç durum ``dev_confirm``'de karşılaştırılır:

    A  v3 (kayıtlı banka ve eşik)
    B  aynı banka, eşik kalibrasyon yarısında (ek yok)
    C  banka + insan onaylı adaylar, eşik kalibrasyon yarısında

Birincil karşılaştırma C − B. ``dev_confirm`` görüntüsü bankaya eklenmez; final test kullanılmaz.
Etkin model değişmez.

Çalıştırma:  uv run python scripts/feedback_loop_sim.py            (ölç + raporla)
             uv run python scripts/feedback_loop_sim.py --render   (yalnız raporla)
Çıktı:       reports/hitl/feedback_loop.json, docs/results/feedback_loop.md
"""

from __future__ import annotations

import json
import random
import statistics
import sys
import time
from datetime import UTC, datetime

from adapt_vision.config import get_settings
from adapt_vision.evaluation.metrics import image_metrics
from adapt_vision.evaluation.model_search import labelled
from adapt_vision.evaluation.thresholds import threshold_metrics, youden_threshold
from adapt_vision.files import write_json_atomic
from adapt_vision.vision.patchcore import features_for, fit

ROOT = get_settings().project_root
TTA = ROOT / "reports" / "tta" / "tta_consistency.json"
OUT = ROOT / "reports" / "hitl" / "feedback_loop.json"
MD = ROOT / "docs" / "results" / "feedback_loop.md"
SEED = 20261213
CANDIDATE_RATIO = 0.85
CATEGORIES = ("bottle", "cable", "capsule", "carpet", "grid", "hazelnut", "leather", "metal_nut",
              "pill", "screw", "tile", "toothbrush", "transistor", "wood", "zipper")
TR = {"bottle": "şişe", "cable": "kablo", "capsule": "kapsül", "carpet": "halı", "grid": "ızgara",
      "hazelnut": "fındık", "leather": "deri", "metal_nut": "metal somun", "pill": "hap", "screw": "vida",
      "tile": "fayans", "toothbrush": "diş fırçası", "transistor": "transistör", "wood": "ahşap", "zipper": "fermuar"}


def _metrics(labels, scores, threshold) -> dict:
    m = threshold_metrics(labels, scores, threshold)
    return {"threshold": threshold, "auroc": image_metrics(labels, scores)["auroc"],
            "balanced_accuracy": m["balanced_accuracy"], "specificity": m["specificity"],
            "recall": m["recall"], "accuracy": m["accuracy"],
            "fp": m["confusion"]["fp"], "fn": m["confusion"]["fn"]}


def split_stream(category: str, normals: list[int]) -> tuple[list[int], list[int]]:
    """Sağlam dizinlerini akış / kalibrasyon yarılarına böler (deterministik)."""
    order = sorted(normals)
    random.Random(f"{SEED}:{category}").shuffle(order)
    half = len(order) // 2
    return sorted(order[:half]), sorted(order[half:])


def measure() -> dict:
    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.execution.worker import analyzer_paths

    tools = RealCaseTools(analyzer_paths(get_settings()))
    analyzer = tools.analyzer
    if not tools.patchcore:
        raise SystemExit("Etkin model PatchCore değil.")
    tta_rows = json.loads(TTA.read_text(encoding="utf-8"))["rows"]
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {"cells": {}}
    cache = tools.paths.cache_dir
    for category in CATEGORIES:
        if category in state["cells"]:
            continue
        t0 = time.perf_counter()
        search = labelled(analyzer.guard, category, "dev_search")
        confirm = labelled(analyzer.guard, category, "dev_confirm")
        s_prev, c_prev = tta_rows[f"dev_search:{category}"], tta_rows[f"dev_confirm:{category}"]
        assert [y for _, y, _ in search] == [r["y"] for r in s_prev]
        assert [y for _, y, _ in confirm] == [r["y"] for r in c_prev]
        threshold = s_prev[0]["threshold"]
        s_scores = [r["scores"][0] for r in s_prev]
        c_scores = [r["scores"][0] for r in c_prev]
        s_y = [y for _, y, _ in search]
        c_y = [y for _, y, _ in confirm]
        stream, calib_normals = split_stream(category, [i for i, y in enumerate(s_y) if y == 0])
        candidates = [i for i in stream if s_scores[i] / threshold >= CANDIDATE_RATIO]
        calib = sorted(calib_normals + [i for i, y in enumerate(s_y) if y == 1])
        cal_y = [s_y[i] for i in calib]

        a = _metrics(c_y, c_scores, threshold)
        b_thr = youden_threshold(cal_y, [s_scores[i] for i in calib])
        b = _metrics(c_y, c_scores, b_thr)
        if candidates:
            extra = tuple(search[i][0] for i in candidates)
            model = fit(category, analyzer.train_paths(category), analyzer.encoder, cache, extra_bank=extra)
            new_cal = [model.score(features_for(analyzer.encoder, search[i][0], cache))[0] for i in calib]
            new_conf = [model.score(features_for(analyzer.encoder, p, cache))[0] for p, _, _ in confirm]
            c_thr = youden_threshold(cal_y, new_cal)
            c = _metrics(c_y, new_conf, c_thr)
            c["bank_key"] = model.meta["key"]
        else:
            c = {**b, "same_as_B": True}
        state["cells"][category] = {
            "n_search_normal": s_y.count(0), "n_stream": len(stream), "n_calibration_normal": len(calib_normals),
            "n_candidates": len(candidates),
            "candidates": [search[i][0].relative_to(tools.paths.raw_root).as_posix() for i in candidates],
            "n_confirm": len(c_y), "n_confirm_normal": c_y.count(0), "A": a, "B": b, "C": c,
            "seconds": round(time.perf_counter() - t0, 1)}
        state["updated_at"] = datetime.now(UTC).isoformat(timespec="seconds")
        write_json_atomic(state, OUT)
        print(f"{category:11} aday {len(candidates):2} · dengeli doğruluk A {a['balanced_accuracy']:.3f} B {b['balanced_accuracy']:.3f} "
              f"C {c['balanced_accuracy']:.3f} · AUROC A {a['auroc']:.3f} C {c['auroc']:.3f} · {time.perf_counter() - t0:.0f} sn", flush=True)
    return state


def pooled(state: dict) -> dict:
    cells = [state["cells"][c] for c in CATEGORIES]
    out = {}
    for k in ("A", "B", "C"):
        out[k] = {m: statistics.fmean(c[k][m] for c in cells) for m in ("auroc", "balanced_accuracy", "specificity", "recall")}
        out[k]["fp"] = sum(c[k]["fp"] for c in cells)
        out[k]["fn"] = sum(c[k]["fn"] for c in cells)
    with_cand = [c for c in cells if c["n_candidates"]]
    out["n_candidates"] = sum(c["n_candidates"] for c in cells)
    out["n_categories_with_candidates"] = len(with_cand)
    out["c_minus_b_balanced"] = statistics.fmean(c["C"]["balanced_accuracy"] - c["B"]["balanced_accuracy"] for c in cells)
    out["c_minus_b_auroc"] = statistics.fmean(c["C"]["auroc"] - c["B"]["auroc"] for c in cells)
    out["improved"] = sum(c["C"]["balanced_accuracy"] > c["B"]["balanced_accuracy"] + 1e-9 for c in cells)
    out["worsened"] = sum(c["C"]["balanced_accuracy"] < c["B"]["balanced_accuracy"] - 1e-9 for c in cells)
    return out


def f(x, n=3) -> str:
    return "—" if x is None else f"{x:.{n}f}".replace(".", ",")


def sf(x, n=3) -> str:
    return ("+" if x >= 0 else "−") + f(abs(x), n)


def render(state: dict, p: dict) -> None:
    L = ["# İnsan Döngüde: Geri Besleme Döngüsü Simülasyonu (Öncelik 7, DEC-018 §2)\n",
         "- **Tarih:** " + datetime.now(UTC).strftime("%d.%m.%Y"),
         "- **Model:** etkin v3.2 (PatchCore 256). Simülasyon etkin modeli **değiştirmedi**.",
         "- **Veri:** bankaya yalnız `dev_search` sağlamları eklendi; değerlendirme `dev_confirm`'de (hiçbir `dev_confirm` görüntüsü bankaya girmedi). **Final test kullanılmadı.**",
         f"- **Protokol (ön kayıtlı):** `dev_search` sağlamları tohum {SEED} ile akış / kalibrasyon yarılarına bölündü. Akış yarısında oranı ≥ {f(CANDIDATE_RATIO, 2)} olan (insana giden) sağlamlar \"insan onaylı sağlam\" sayıldı ve bankaya eklendi; eşik kalibrasyon yarısında Youden ile yeniden seçildi. İnsanın doğru karar verdiği varsayıldı.",
         "- **Ham veri:** `reports/hitl/feedback_loop.json`.\n",
         "## Kısa sonuç\n",
         f"- {p['n_categories_with_candidates']} üründe toplam {p['n_candidates']} görüntü bankaya eklendi.",
         f"- **Bankaya eklemenin etkisi (C − B), 15 ürün ortalaması:** dengeli doğruluk {sf(p['c_minus_b_balanced'])}, AUROC {sf(p['c_minus_b_auroc'], 4)}. "
         f"{p['improved']} üründe dengeli doğruluk arttı, {p['worsened']} üründe düştü.",
         f"- Yanlış alarm (sağlama \"kusurlu\"): A {p['A']['fp']}, B {p['B']['fp']}, C {p['C']['fp']}; kaçan kusur: A {p['A']['fn']}, B {p['B']['fn']}, C {p['C']['fn']} (`dev_confirm`, 15 ürün toplamı).",
         f"- **Yorum:** toplam hata B'de {p['B']['fp'] + p['B']['fn']}, C'de {p['C']['fp'] + p['C']['fn']}. AUROC neredeyse aynı kaldı: bankaya eklemek sıralamayı bozmadı, ama "
         "eşik az sayıda sağlam görüntüyle yeniden seçilince tek tek görüntüler sınırın öbür yanına geçebiliyor (kabloda kaçan kusur azaldı; vida, fayans ve ahşapta yanlış alarm arttı). "
         "**Bu veride geri besleme ölçülebilir bir doğruluk kazancı getirmedi.** Bu yüzden üründe yeni sürüm `dev_confirm` güvenlik kapısını geçmeden etkinleşmez.\n",
         "## Ortalama (`dev_confirm`, 15 ürün)\n",
         "| Durum | AUROC | Dengeli doğruluk | Özgüllük (sağlam doğru) | Duyarlılık (kusur yakalama) | Yanlış alarm | Kaçan kusur |",
         "|---|---|---|---|---|---|---|"]
    names = {"A": "A. v3 (kayıtlı)", "B": "B. eşik kalibrasyon yarısında, ek yok", "C": "C. geri beslemeli (banka + adaylar)"}
    for k, name in names.items():
        x = p[k]
        L.append(f"| {name} | {f(x['auroc'], 4)} | {f(x['balanced_accuracy'])} | {f(x['specificity'])} | {f(x['recall'])} | {x['fp']} | {x['fn']} |")
    L += ["", "## Ürün başına (`dev_confirm`)\n",
          "| Ürün | Eklenen | AUROC B → C | Dengeli doğruluk A / B / C | Yanlış alarm A / B / C |", "|---|---|---|---|---|"]
    for cat in CATEGORIES:
        c = state["cells"][cat]
        L.append(f"| {TR[cat]} | {c['n_candidates']} | {f(c['B']['auroc'])} → {f(c['C']['auroc'])} | "
                 f"{f(c['A']['balanced_accuracy'])} / {f(c['B']['balanced_accuracy'])} / {f(c['C']['balanced_accuracy'])} | "
                 f"{c['A']['fp']} / {c['B']['fp']} / {c['C']['fp']} |")
    L += ["", "## Nasıl okunmalı\n",
          "- **B ile C arasındaki tek fark bankaya eklenen görüntülerdir**; ikisinde de eşik aynı (küçültülmüş) kalibrasyon kümesinde seçildi. Bu yüzden C − B, geri beslemenin kendi etkisidir.",
          "- A ile B arasındaki fark yalnız kalibrasyon kümesinin yarıya inmesinden gelir (eşik daha az veriyle seçilir).",
          "- Ürün başına sağlam örnek sayısı küçüktür (`dev_confirm`'de 4–12); tek bir görüntü dengeli doğruluğu 0,05–0,1 oynatabilir. Sonuçlar yön göstericidir.",
          "- Simülasyon insanın her zaman doğru karar verdiğini varsayar. Yanlış bir \"sağlam\" onayı bankayı kirletir; bu yüzden üründe aday kuyruğu ayrı bir insan onayı ister ve yeni sürüm yalnız `dev_confirm` güvenlik kapısını geçerse etkin olur.\n",
          "## Üründe akış\n",
          "1. İnsan, modelin kusurlu dediği vakayı **\"Reddet: bu aslında sağlam\"** ile kapatır → görüntü **aday kuyruğuna** girer.",
          "2. Proje ekranındaki **Aday kuyruğu**nda insan adayı onaylar ya da geri çevirir.",
          "3. Onaylanan aday için banka güncelleme işi çalışır: SplitGuard denetimi (final test asla), bankaya ekleme, `dev_search` Youden eşiği (eklenenler hariç), yeni kayıt sürümü, `dev_confirm` güvenlik kapısı. Kapıyı geçemeyen sürüm etkin olmaz; geri alma her zaman mümkündür."]
    MD.write_text("\n".join(L) + "\n", encoding="utf-8")


def main() -> None:
    state = json.loads(OUT.read_text(encoding="utf-8")) if "--render" in sys.argv else measure()
    p = pooled(state)
    state["pooled"] = p
    write_json_atomic(state, OUT)
    render(state, p)
    print(json.dumps(p, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
