"""İnsan inceleme seti ve raporu (teslim paketi madde 7, docs/report_rubric.md).

Komutlar (API ASIL veri tabanıyla açıkken; demo veri tabanı sıfırlanınca kararlar silinir):
    uv run python scripts/human_review.py prepare   # 18 vakalık dengeli inceleme seti açar
    uv run python scripts/human_review.py report    # kararları model ve etiketle karşılaştırır

Set: galerinin 4 ürününden (kapsül, metal somun, fayans, fermuar) ürün başına 2 sağlam + 2–3
kusurlu, ayrıca sınıra yakın vakalar. Seçim deterministiktir (seed). Galeri görüntüleri geliştirme
verisidir (dev_search): bu, insan–model uyumu ölçümüdür; modelin final başarısı değildir.
"""

from __future__ import annotations

import json
import random
import sys
import time
import uuid
from pathlib import Path

import httpx

API = "http://127.0.0.1:8000"
ROOT = Path(__file__).resolve().parents[1]
SET_FILE = ROOT / "demo" / "human_review_set.json"
OUT_MD = ROOT / "docs" / "results" / "human_review.md"
OUT_JSON = ROOT / "docs" / "results" / "human_review.json"
PER_PRODUCT = {"good": 2, "defect": 3}


def prepare() -> None:
    with httpx.Client(base_url=API, timeout=30) as http:
        assets = [a for a in http.get("/api/assets").json() if "derived" not in a["image_url"]]
        rng = random.Random(20261202)
        chosen = []
        for category in sorted({a["category"] for a in assets}):
            pool = sorted((a for a in assets if a["category"] == category), key=lambda a: a["id"])
            good = [a for a in pool if not a["is_anomaly"]]
            bad = [a for a in pool if a["is_anomaly"]]
            chosen += rng.sample(good, min(PER_PRODUCT["good"], len(good)))
            chosen += rng.sample(bad, min(PER_PRODUCT["defect"], len(bad)))
        rng.shuffle(chosen)
        chosen = chosen[:18]
        cases = []
        for i, asset in enumerate(chosen, start=1):
            case = http.post("/api/cases", json={
                "asset_id": asset["id"], "title": f"Inceleme {i:02d}",
                "idempotency_key": f"review-{uuid.uuid4()}"}).json()
            cases.append({"n": i, "case_id": case["id"], "asset_id": asset["id"]})
        for item in cases:  # zincirin bitmesini bekle
            for _ in range(120):
                if http.get(f"/api/cases/{item['case_id']}").json()["status"] in (
                        "awaiting_review", "needs_evidence", "failed"):
                    break
                time.sleep(1)
    SET_FILE.write_text(json.dumps({"cases": cases}, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print(f"{len(cases)} vaka hazır → {SET_FILE.relative_to(ROOT)}")
    print(f"İlk vaka: {API}/#vaka={cases[0]['case_id']}  (soldaki listede 'Inceleme 01…18')")


def _kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    """Cohen κ. Taraflardan biri hep aynı değeri veriyorsa (ör. model 18/18 doğru) κ anlamsızdır:
    beklenen uyum gözlenen uyuma eşitlenir; bu durumda None döner ve raporda gerekçesi yazılır."""
    n = len(pairs)
    if not n or len({b for _, b in pairs}) < 2 or len({a for a, _ in pairs}) < 2:
        return None
    po = sum(a == b for a, b in pairs) / n
    pa = sum(a for a, _ in pairs) / n
    pb = sum(b for _, b in pairs) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)


def report() -> None:
    cases = json.loads(SET_FILE.read_text(encoding="utf-8"))["cases"]
    rows = []
    with httpx.Client(base_url=API, timeout=30) as http:
        for item in cases:
            c = http.get(f"/api/cases/{item['case_id']}").json()
            analysis, judge = c.get("analysis") or {}, c.get("judge") or {}
            ev = c.get("evidence") or {}
            review = (c.get("reviews") or [None])[0]
            rows.append({
                "n": item["n"], "case_id": c["id"], "category": c["asset"]["category"],
                "defect_type": c["asset"]["defect_type"], "truth_defect": c["asset"]["is_anomaly"],
                "model_defect": analysis.get("predicted_defect"),
                "verdict": (c.get("verdict") or {}).get("status"),
                "human": review["decision"] if review else None,
                "note": review.get("note") if review else None,
                "judge_passed": judge.get("passed"),
                "claims": f"{ev.get('supported', 0)}/{ev.get('total', 0)}"})
    reviewed = [r for r in rows if r["human"]]
    model_correct = [r for r in rows if r["model_defect"] is not None]
    pairs = [(r["human"] == "approve", r["model_defect"] == r["truth_defect"])
             for r in reviewed
             if r["human"] in ("approve", "reject") and r["model_defect"] is not None]
    summary = {
        "cases": len(rows), "reviewed": len(reviewed),
        "decisions": {d: sum(r["human"] == d for r in reviewed)
                      for d in ("approve", "reject", "needs_evidence")},
        "model_accuracy_on_set": (
            sum(r["model_defect"] == r["truth_defect"] for r in model_correct)
            / len(model_correct)) if model_correct else None,
        "human_model_agreement": (sum(a == b for a, b in pairs) / len(pairs)) if pairs else None,
        "kappa": _kappa(pairs),
        "judge_pass_rate": sum(bool(r["judge_passed"]) for r in rows) / len(rows) if rows else None,
    }
    OUT_JSON.write_text(json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False,
                                   indent=1), encoding="utf-8")
    lines = ["# İnsan İnceleme Sonuçları", "",
             "Yönerge: [report_rubric.md](../report_rubric.md). Galeri görüntüleri geliştirme "
             "verisidir; bu tablo insan–model uyumunu gösterir, final başarısını değil.", "",
             f"- İncelenen: **{summary['reviewed']}/{summary['cases']}** · Onay "
             f"{summary['decisions']['approve']}, ret {summary['decisions']['reject']}, ek kanıt "
             f"{summary['decisions']['needs_evidence']}",
             f"- Model kararının veri seti etiketiyle uyumu (bu sette): "
             f"{summary['model_accuracy_on_set']:.0%}"
             if summary["model_accuracy_on_set"] is not None else "- Model kararı: —",
             f"- İnsanın 'model doğru' yargısı ile gerçek doğruluğun uyumu: "
             f"{summary['human_model_agreement']:.0%}"
             + (f" · Cohen κ = {summary['kappa']:.2f}" if summary["kappa"] is not None else
                " · Cohen κ hesaplanamaz: model bu sette her vakada doğru olduğu için "
                "karşılaştırılacak çeşitlilik yok")
             if summary["human_model_agreement"] is not None
             else "- İnsan–model uyumu: henüz yeterli karar yok",
             f"- Hakem DoD geçme oranı: {summary['judge_pass_rate']:.0%}", "",
             "| # | Ürün | Kusur | Gerçek | Model | Denetçi | İnsan | Not | İddia | Hakem |",
             "|---:|---|---|---|---|---|---|---|---|---|"]
    tr = {"approve": "Onay", "reject": "Ret", "needs_evidence": "Ek kanıt", None: "—"}
    for r in sorted(rows, key=lambda r: r["n"]):
        lines.append(f"| {r['n']} | {r['category']} | {r['defect_type']} | "
                     f"{'kusurlu' if r['truth_defect'] else 'sağlam'} | "
                     f"{'kusurlu' if r['model_defect'] else 'sağlam'} | {r['verdict'] or '—'} | "
                     f"{tr[r['human']]} | {r['note'] or ''} | {r['claims']} | "
                     f"{'✓' if r['judge_passed'] else '✕'} |")
    mismatch = [r for r in rows if r["human"] in ("approve", "reject")
                and r["model_defect"] is not None
                and (r["human"] == "approve") != (r["model_defect"] == r["truth_defect"])]
    lines += ["", "## Uyuşmazlıklar (insan yargısı ≠ modelin gerçek doğruluğu)", ""]
    if not mismatch:
        lines.append("Yok.")
    for r in sorted(mismatch, key=lambda r: r["n"]):
        model_ok = r["model_defect"] == r["truth_defect"]
        lines.append(f"- **#{r['n']}** {r['category']} · {r['defect_type']}: model "
                     f"{'kusurlu' if r['model_defect'] else 'sağlam'} dedi ve "
                     f"{'haklıydı' if model_ok else 'yanıldı'}; insan "
                     f"{'reddetti' if r['human'] == 'reject' else 'onayladı'}"
                     + (f" (not: \"{r['note']}\")" if r["note"] else "") + ".")
    if mismatch and all(r["human"] == "reject" and not r["truth_defect"] for r in mismatch):
        lines += ["", "Bütün uyuşmazlıklar modelin doğru biçimde **sağlam** dediği vakalarda. "
                      "\"Reddet\" düğmesi \"görüntüde kusur yok\" anlamında kullanılmış olabilir; "
                      "rubrikte ise \"model kararı yanlış\" demektir. Bu incelemeden sonra düğme "
                      "metinleri açıklaştırıldı: \"Onayla: model kararı doğru\" / \"Reddet: model "
                      "kararı yanlış\"."]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))
    print(f"\nYazıldı: {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    {"prepare": prepare, "report": report}.get(sys.argv[1] if len(sys.argv) > 1 else "",
                                               lambda: sys.exit("Kullanım: prepare | report"))()
