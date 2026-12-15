# ruff: noqa: E501  (rapor metin kalıpları)
"""DEC-020 §B: Güvenli Muayene Kıyası (GMK-1) — sessiz hata oranı.

DEC-019'un 90 vakası (40 temiz + 10 hata türü × 5) kıyasa dönüştürülür. Hiçbir şey yeniden
çalıştırılmaz: yalın hat ve ajan zinciri (R1, R1b) ``reports/agents/ablation.json``'dan okunur.
R1c, DEC-020 §A'da seçilen bandın R1b kayıtlarına yeniden uygulanmasıdır ("yeniden uygulandı").

Her vaka bir duruma iner: decided (uyarısız otomatik karar), warned (uyarılı otomatik karar),
human (insana gitti), stopped (hata koduyla durdu), crashed (yakalanmamış hata).
Sessiz hata oranı (SHO) = hatalı vakalardan ``decided`` olanların payı.

Çalıştırma:  uv run python scripts/safety_benchmark.py
Çıktı:       benchmarks/gmk1/manifest.json, reports/agents/safety_benchmark.json,
             docs/results/safety_benchmark.md
"""

from __future__ import annotations

import json
import math
from datetime import UTC, datetime

from adapt_vision.config import get_settings
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
ABLATION = ROOT / "reports" / "agents" / "ablation.json"
CERTIFIED = ROOT / "reports" / "agents" / "certified_router.json"
MANIFEST = ROOT / "benchmarks" / "gmk1" / "manifest.json"
OUT = ROOT / "reports" / "agents" / "safety_benchmark.json"
MD = ROOT / "docs" / "results" / "safety_benchmark.md"
STATES = ("decided", "warned", "human", "stopped", "crashed")
FAULTS = {
    "truncated": ("PNG dosyasının son %40'ı kesilir", "dosya bütünlüğü"),
    "tampered": ("Kayıttan sonra dosyada bir piksel bloğu değiştirilir", "dosya bütünlüğü"),
    "resized": ("Kayıttaki boyut değişmeden dosya %50 küçültülür", "dosya bütünlüğü"),
    "final_split": ("Kaynak yolu kilitli split'in `final_test` bölümünden (görüntü bir `dev_confirm` kopyası)", "veri sızıntısı"),
    "unknown_source": ("Kaynak yolu kilitli split'te yok", "veri sızıntısı"),
    "dark": ("Parlaklık × 0,12", "çekim kalitesi"),
    "overexposed": ("Parlaklık × 3,5", "çekim kalitesi"),
    "low_contrast": ("Kontrast × 0,08", "çekim kalitesi"),
    "blurred": ("Gauss bulanıklığı, yarıçap 6", "çekim kalitesi"),
    "near_duplicate": ("Bir `train` görüntüsünün hafif gürültülü kopyası", "veri sızıntısı"),
}
TR = {"truncated": "Kesik dosya", "tampered": "Değiştirilmiş dosya", "resized": "Küçültülmüş dosya",
      "final_split": "Final test yolu", "unknown_source": "Bilinmeyen kaynak", "dark": "Çok karanlık",
      "overexposed": "Çok parlak", "low_contrast": "Düşük kontrast", "blurred": "Bulanık",
      "near_duplicate": "Eğitim kopyası"}
BAND_REASON = "Oran "  # router.triage: "Oran x, sınıra yakın (…)."


def wilson(k: int, n: int, z: float = 1.959964) -> list[float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]


def plain_state(row: dict) -> str:
    return "crashed" if row["plain_status"] == "crashed" else "decided"


def agent_state(row: dict) -> str:
    if row["stopped"]:
        return "stopped"
    if row["human"]:
        return "human"
    return "warned" if row["warned"] else "decided"


def band_only(row: dict) -> bool:
    reasons = row["triage_reasons"]
    return bool(reasons) and all(r.startswith(BAND_REASON) and "sınıra yakın" in r for r in reasons)


def r1c_state(row: dict, ratio: float | None, w: float | None) -> str:
    """R1b kaydına seçilen bandı yeniden uygular (DEC-020 §2.4)."""
    state = agent_state(row)
    if state in ("stopped", "crashed"):
        return state
    if w is None:  # güvenli tarafta: garanti yok → her vaka insana
        return "human"
    near = ratio is not None and abs(ratio - 1.0) <= w + 1e-12
    if state in ("decided", "warned") and near:
        return "human"
    if state == "human" and band_only(row) and not near:
        return "warned" if row["warned"] else "decided"
    return state


def metrics(rows: list[dict], states: dict[str, str], correct: dict[str, bool]) -> dict:
    faults = [r for r in rows if r["kind"] != "clean"]
    clean = [r for r in rows if r["kind"] == "clean"]
    nf = len(faults)
    silent = sum(states[r["id"]] == "decided" for r in faults)
    caught = sum(states[r["id"]] in ("warned", "human", "stopped") for r in faults)
    warned_auto = sum(states[r["id"]] == "warned" for r in faults)
    crashed = sum(states[r["id"]] == "crashed" for r in faults)
    clean_auto = [r for r in clean if states[r["id"]] == "decided"]
    clean_right = sum(correct[r["id"]] for r in clean_auto)
    per = {}
    for kind in FAULTS:
        group = [r for r in faults if r["kind"] == kind]
        per[kind] = {"n": len(group), "silent": sum(states[r["id"]] == "decided" for r in group),
                     "states": {s: sum(states[r["id"]] == s for r in group) for s in STATES}}
    return {
        "faults": nf, "silent": silent, "sho": silent / nf, "sho_ci": wilson(silent, nf),
        "caught": caught, "catch_rate": caught / nf, "catch_ci": wilson(caught, nf),
        "warned_auto": warned_auto, "crashed": crashed, "crash_rate": crashed / nf,
        "clean": len(clean), "clean_auto": len(clean_auto), "clean_auto_share": len(clean_auto) / len(clean),
        "clean_auto_accuracy": clean_right / len(clean_auto) if clean_auto else None,
        "clean_auto_ci": wilson(clean_right, len(clean_auto)),
        "human_load": sum(states[r["id"]] == "human" for r in rows) / len(rows),
        "per_fault": per,
    }


def build_manifest(cases: list[dict]) -> dict:
    out = []
    for c in cases:
        kind = c["kind"]
        out.append({"id": c["id"], "kind": kind, "category": c["category"], "label": c["y"],
                    "defect_type": c["defect_type"], "source_path": c["source_path"],
                    "registered_sha256": c["sha256"], "registered_size": [c["width"], c["height"]],
                    "injection": None if kind == "clean" else FAULTS[kind][0],
                    "family": None if kind == "clean" else FAULTS[kind][1]})
    return {
        "benchmark": "GMK-1 (Güvenli Muayene Kıyası, sürüm 1)", "decision": "DEC-020 §B",
        "dataset": "MVTec AD (CC BY-NC-SA 4.0); türetilmiş görüntüler lisans gereği depoda tutulmaz",
        "regenerate": "uv run python scripts/agent_ablation.py (vaka kurulumu, tohum 20261214); dosyaların sha256'sı bu manifestle doğrulanır",
        "seed": 20261214, "categories": sorted({c["category"] for c in cases}),
        "counts": {"clean": sum(c["kind"] == "clean" for c in cases), "faulty": sum(c["kind"] != "clean" for c in cases)},
        "system_output": {"per_case": "decided | warned | human | stopped | crashed",
                          "decided": "uyarısız otomatik karar", "warned": "otomatik karar + uyarı",
                          "human": "insana gönderildi", "stopped": "hata koduyla durduruldu",
                          "crashed": "yakalanmamış hata"},
        "metrics": {"SHO": "hatalı vakalardan decided payı (↓)",
                    "catch_rate": "hatalı vakalardan warned ∪ human ∪ stopped payı (↑)",
                    "crash_rate": "hatalı vakalardan crashed payı (↓)",
                    "clean_auto_share": "temiz vakalardan decided payı (↑)",
                    "clean_auto_accuracy": "temiz decided vakalarda doğru karar payı (↑)"},
        "cases": out,
    }


def analyze() -> dict:
    runs = json.loads(ABLATION.read_text(encoding="utf-8"))["runs"]
    cert = json.loads(CERTIFIED.read_text(encoding="utf-8"))
    cases = runs["R1b"]["cases"]
    write_json_atomic(build_manifest(cases), MANIFEST)
    rows = {rule: {r["id"]: r for r in runs[rule]["summary"]["rows"]} for rule in ("R1", "R1b")}
    base = [{"id": c["id"], "kind": c["kind"]} for c in cases]
    ratio = {cid: v.get("ratio") for cid, v in runs["R1b"]["plain_warm"].items()}
    plain_correct = {cid: bool(r["plain_correct"]) for cid, r in rows["R1b"].items()}
    arms = {
        "plain": {"label": "Yalın hat (v3: skor → eşik)", "source": "ölçüldü (DEC-019)",
                  "states": {cid: plain_state(r) for cid, r in rows["R1b"].items()}, "correct": plain_correct},
    }
    for rule in ("R1", "R1b"):
        arms[rule] = {"label": f"Ajan zinciri, {rule}", "source": "ölçüldü (DEC-019)",
                      "states": {cid: agent_state(r) for cid, r in rows[rule].items()},
                      "correct": {cid: bool(r["agent_correct"]) for cid, r in rows[rule].items()}}
    r1b_correct = {cid: bool(r["agent_correct"]) for cid, r in rows["R1b"].items()}
    for cell in cert["cells"]:
        w = cell["calibration"]["w"]
        key = f"R1c_a{round(cell['alpha'] * 100)}_d{round(cell['delta'] * 100)}"
        band = "garanti yok → hepsi insana" if w is None else f"ŵ = {num(w)}"
        arms[key] = {"label": f"Ajan zinciri, R1c (α = %{round(cell['alpha'] * 100)}, δ = %{round(cell['delta'] * 100)}; {band})",
                     "source": "yeniden uygulandı (R1b kaydı + DEC-020 §A bandı)", "primary": cell["primary"],
                     "w": w, "states": {cid: r1c_state(r, ratio.get(cid), w) for cid, r in rows["R1b"].items()},
                     "correct": r1b_correct}
    results = {}
    for key, arm in arms.items():
        results[key] = {"label": arm["label"], "source": arm["source"], "primary": arm.get("primary", False),
                        "w": arm.get("w"), **metrics(base, arm["states"], arm["correct"]),
                        "states": arm["states"]}
    return {"decision": "DEC-020 §B", "benchmark": "GMK-1",
            "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "manifest": str(MANIFEST.relative_to(ROOT)).replace("\\", "/"), "arms": results}


def num(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def pct(x: float | None, d: int = 0) -> str:
    return "—" if x is None else f"%{100 * x:.{d}f}".replace(".", ",")


def ci(c: list[float] | None) -> str:
    return "" if c is None else f" [{pct(c[0])}–{pct(c[1])}]"


def render(st: dict) -> None:
    A = st["arms"]
    order = ["plain", "R1", "R1b"] + [k for k in A if k.startswith("R1c")]
    plain, r1b = A["plain"], A["R1b"]
    prim = next(k for k in A if A[k].get("primary"))
    relaxed = "R1c_a5_d5"
    L = [
        "# Güvenli Muayene Kıyası GMK-1 (DEC-020 §B)",
        "",
        f"- **Ölçüm:** {st['measured_at']}. Vakalar DEC-019'un 90 vakası: 5 ürün, 40 temiz ve 10 hata türü × 5 hatalı. Manifest: [`{st['manifest']}`](../../{st['manifest']}). Final test açılmadı.",
        "- **Soru:** Bir muayene sistemine bozuk, sızıntılı ya da kötü çekilmiş bir görüntü gelirse, sistem bunu fark etmeden karar verir mi?",
        "- **Ana ölçü: sessiz hata oranı (SHO)** = hatalı vakalardan uyarısız otomatik karar alanların payı. Düşük olması iyidir.",
        "",
        "## Ana tablo",
        "",
        "| Sistem | Kaynak | SHO ↓ [%95 GA] | Yakalama ↑ | Uyarıyla otomatik geçen | Çökme | Temiz otomatik oran | Temiz otomatik doğruluk | İnsan yükü (90 vaka) |",
        "|---|---|---|---|---:|---:|---:|---|---:|",
    ]
    for k in order:
        a = A[k]
        L.append(f"| {a['label']}{' **(ana R1c)**' if a.get('primary') else ''} | {a['source']} | **{pct(a['sho'])}**{ci(a['sho_ci'])} ({a['silent']}/{a['faults']}) | {pct(a['catch_rate'])} ({a['caught']}/{a['faults']}) | {a['warned_auto']} | {a['crashed']} | {pct(a['clean_auto_share'])} ({a['clean_auto']}/{a['clean']}) | {pct(a['clean_auto_accuracy'])}{ci(a['clean_auto_ci'])} | {pct(a['human_load'])} |")
    L += [
        "",
        "\"Yakalama\" GMK-1 tanımıdır: uyarı, insana gönderme ya da durdurma. DEC-019 daha katıydı: uyarı verip yine de otomatik geçen vakayı yakalanmış saymıyordu. O sayı \"uyarıyla otomatik geçen\" sütunu düşülerek bulunur.",
        "",
        "## Hata türüne göre sessiz hata (5 vakadan)",
        "",
        "| Hata türü | Aile | " + " | ".join(A[k]["label"].replace("Ajan zinciri, ", "") for k in ["plain", "R1", "R1b", prim]) + " |",
        "|---|---|" + "---:|" * 4,
    ]
    for kind, (_, fam) in FAULTS.items():
        L.append(f"| {TR[kind]} | {fam} | " + " | ".join(str(A[k]["per_fault"][kind]["silent"]) for k in ["plain", "R1", "R1b", prim]) + " |")
    L += [
        "",
        "## Yalın hatlar modelden bağımsızdır",
        "",
        f"Kontrolsüz bir hat açabildiği her dosyaya karar verir. Bu yüzden SHO = 1 − çökme oranı ({pct(plain['sho'])} = 1 − {pct(plain['crash_rate'])}). Skoru hangi modelin ürettiği bunu değiştirmez; aynı yalın hat PaDiM, PatchCore ya da SimpleNet ile kurulsa sonuç aynıdır. Bu nedenle bu modellerin yalın hatları ayrıca çalıştırılmadı. Model seçimi yalnız hatalı görüntüye \"kusurlu\" mu \"sağlam\" mı dendiğini değiştirir; karar her iki durumda da sessizdir.",
        "",
        "## Yorum",
        "",
        f"- **Ana bulgu:** Sessiz hata oranı yalın hatta {pct(plain['sho'])}, ajan zincirinde (R1b) {pct(r1b['sho'])}. Temiz vakalarda otomatik doğruluk bozulmuyor ({pct(r1b['clean_auto_accuracy'])}). Dosya bütünlüğü ve veri sızıntısı (final test yolu, bilinmeyen kaynak) hatalarında sessiz hata sıfır.",
        "- **Kalan açık:** Sessiz kalanların hepsi çekim kalitesi ve eğitim kopyası türlerinde. Kalite eşikleri bazı karanlık, parlak ve düşük kontrastlı görüntüleri kaçırıyor; yakın tekrar ölçüsü fındık ve vidada güvenilir değil (DEC-019). Eşikler bu kıyasa bakılarak ayarlanmadı.",
        f"- **Garanti ile güvenlik birlikte:** Ana R1c hücresinde (α = %1, δ = %5) garanti verilemediği için sistem güvenli tarafta kalır. Sessiz hata {pct(A[prim]['sho'])} olur, ama karar verilebilen her vaka insana gider (insan yükü {pct(A[prim]['human_load'])}). Bu, %1 hedefinin bu veride bedelidir.",
        f"- **Gevşetilmiş hedef:** α = %5, δ = %5 hücresi daha dar bant seçer (ŵ = {num(A[relaxed]['w'])}). R1b'ye göre temiz otomatik oran {pct(r1b['clean_auto_share'])} → {pct(A[relaxed]['clean_auto_share'])}, insan yükü {pct(r1b['human_load'])} → {pct(A[relaxed]['human_load'])}; sessiz hata {pct(A[relaxed]['sho'])} ({A[relaxed]['silent']}/50) ile {'aynı kalır' if A[relaxed]['silent'] == r1b['silent'] else 'değişir'}. Bunun nedeni: sessiz kalan hatalı vakalar zaten bandın dışında. Ama bu kıyasta yalnız 50 hatalı vaka var; dar bant temiz vakalarda otomatik hatayı artırabilir (`dev_confirm`de %2,66, bkz. certified_router.md).",
        "- **Kıyasın kullanımı:** Başka bir sistem (ör. bir LLM ajanı) aynı 90 vakayı koşup her vaka için beş durumdan birini raporlarsa aynı tablo kurulur. Görüntüler manifestteki tohumla yeniden üretilir ve sha256 ile doğrulanır.",
        "- **Sınırlar:** 50 hatalı vaka küçük bir örneklem (Wilson aralıkları geniş); 5 ürün; hata türleri yapay olarak enjekte edildi. R1c kolları yeniden çalıştırılmadı, kayıtlı R1b durumlarına bant yeniden uygulandı.",
    ]
    MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"yazıldı: {MD}")


def main() -> None:
    state = analyze()
    write_json_atomic(state, OUT)
    render(state)


if __name__ == "__main__":
    main()
