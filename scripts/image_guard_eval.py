# ruff: noqa: E501  (rapor metin kalıpları)
"""DEC-021 §A: Görüntü Bekçisi — eşik seçimi (dev_search), değerlendirme (dev_confirm, GMK-1).

Sıra önceden sabittir:
1. Her ürün için ``train`` gömmeleri (önbellekteki PatchCore özelliklerinden) → Ledoit–Wolf.
2. ``dev_search`` (695): ürün içi medyanlar; M* = OOD oranlarının %99'luk dilimi,
   N* = ezber oranlarının %1'lik dilimi → ``configs/models/image_guard.json``.
3. ``dev_confirm`` (342, bir kez): bayrak oranı; R1d = R1b ∨ bekçi bayrağı.
4. GMK-1 (90 vaka): R1b'nin ``decided``/``warned`` vakası bayrak alırsa ``human``.
5. Ürüne alma kuralı (A.4).

Final test açılmaz; GMK-1 eşik seçiminde kullanılmaz.

Çalıştırma:  uv run python scripts/image_guard_eval.py
Çıktı:       configs/models/image_guard.json, reports/agents/image_guard.json, docs/results/image_guard.md
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from adapt_vision.config import get_settings
from adapt_vision.files import write_json_atomic
from adapt_vision.vision.image_guard import CONFIG_PATH, GUARD_VERSION, ImageGuard

ROOT = get_settings().project_root
ROUTING = ROOT / "reports" / "hitl" / "routing.json"
SAFETY = ROOT / "reports" / "agents" / "safety_benchmark.json"
DERIVED = ROOT / "demo" / "derived" / "ablation"
CONFIG = ROOT / CONFIG_PATH
OUT = ROOT / "reports" / "agents" / "image_guard.json"
MD = ROOT / "docs" / "results" / "image_guard.md"
OOD_Q, MEMO_Q = 99.0, 1.0


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def make_guard() -> tuple[ImageGuard, Path]:
    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.execution.worker import analyzer_paths

    tools = RealCaseTools(analyzer_paths(get_settings()))
    an = tools.analyzer
    guard = ImageGuard(an.features, an.train_paths, tools.paths.cache_dir, an.encoder.version, CONFIG)
    return guard, tools.paths.raw_root


def raw_partition(guard: ImageGuard, raw_root: Path, partition: str) -> dict[str, list[dict]]:
    rows = json.loads(ROUTING.read_text(encoding="utf-8"))["rows"]
    out = {}
    for key, items in rows.items():
        part, cat = key.split(":")
        if part != partition:
            continue
        out[cat] = [{**guard.raw(raw_root / r["path"], cat), "path": r["path"], "y": r["y"]} for r in items]
        print(f"  {partition}:{cat} {len(items)}", flush=True)
    return out


def calibrate(search: dict[str, list[dict]]) -> dict:
    cats, ood_r, memo_r = {}, [], []
    for cat, rows in search.items():
        mo = float(np.median([r["ood"] for r in rows]))
        mn = float(np.median([r["nearest"] for r in rows]))
        cats[cat] = {"median_ood": mo, "median_nearest": mn, "n": len(rows)}
        ood_r += [r["ood"] / mo for r in rows]
        memo_r += [r["nearest"] / mn for r in rows]
    previous = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.is_file() else {}
    deployment = {k: previous[k] for k in ("deployed", "deployment_decision") if k in previous}
    return {**deployment, "version": GUARD_VERSION, "decision": "DEC-021 §A.2",
            "calibrated_on": "dev_search", "n": len(ood_r),
            "ood_threshold": float(np.percentile(ood_r, OOD_Q)),
            "memo_threshold": float(np.percentile(memo_r, MEMO_Q)),
            "rule": "OOD oranı > M* → ood; ezber oranı < N* → memorized (oran = skor / ürünün dev_search medyanı)",
            "categories": cats}


def flags_for(raw: dict, cat: str, cfg: dict) -> list[str]:
    c = cfg["categories"][cat]
    f = []
    if raw["ood"] / c["median_ood"] > cfg["ood_threshold"]:
        f.append("ood")
    if raw["nearest"] / c["median_nearest"] < cfg["memo_threshold"]:
        f.append("memorized")
    return f


def eval_confirm(confirm: dict[str, list[dict]], cfg: dict, lr) -> dict:
    rows = lr.dataset("dev_confirm")
    by_path = {r["path"]: (cat, r) for cat, items in confirm.items() for r in items}
    r1b = [lr.rule_human(r, "R1b") for r in rows]
    flags = [flags_for(by_path[r["path"]][1], r["category"], cfg) for r in rows]
    r1d = [h or bool(f) for h, f in zip(r1b, flags, strict=True)]
    extra = sum(d and not b for d, b in zip(r1d, r1b, strict=True))
    flagged = [r for r, f in zip(rows, flags, strict=True) if f]
    return {
        "n": len(rows),
        "flagged": len(flagged), "flag_rate": len(flagged) / len(rows),
        "flag_ood": sum("ood" in f for f in flags), "flag_memorized": sum("memorized" in f for f in flags),
        "flagged_wrong": sum(r["wrong"] for r in flagged),
        "extra_human": extra, "extra_human_share": extra / len(rows),
        "flagged_paths": [r["path"] for r in flagged],
        "R1b": lr.cell(rows, r1b), "R1d": lr.cell(rows, r1d),
    }


def eval_gmk(guard: ImageGuard, cfg: dict, sb) -> dict:
    st = json.loads(SAFETY.read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / st["manifest"]).read_text(encoding="utf-8"))
    r1b = st["arms"]["R1b"]["states"]
    ablation = json.loads(sb.ABLATION.read_text(encoding="utf-8"))["runs"]["R1b"]["summary"]["rows"]
    correct = {r["id"]: bool(r["agent_correct"]) for r in ablation}
    base = [{"id": c["id"], "kind": c["kind"]} for c in manifest["cases"]]
    per_case, states = {}, {}
    for c in manifest["cases"]:
        cid, state = c["id"], r1b[c["id"]]
        entry = {"kind": c["kind"], "R1b": state, "flags": None}
        if state in ("decided", "warned"):
            try:
                raw = guard.raw(DERIVED / f"{cid}.png", c["category"])
                entry.update(raw)
                entry["flags"] = flags_for(raw, c["category"], cfg)
            except Exception as exc:  # bozuk dosya: bekçi bayrak koyamaz, durum değişmez
                entry["error"] = type(exc).__name__
        states[cid] = "human" if entry["flags"] else state
        entry["R1d"] = states[cid]
        per_case[cid] = entry
    return {"R1b": sb.metrics(base, r1b, correct), "R1d": sb.metrics(base, states, correct),
            "cases": per_case}


def analyze() -> dict:
    lr = _load("learned_router")
    sb = _load("safety_benchmark")
    guard, raw_root = make_guard()
    print("dev_search …", flush=True)
    search = raw_partition(guard, raw_root, "dev_search")
    cfg = calibrate(search)
    write_json_atomic(cfg, CONFIG)
    guard._config = cfg
    print(f"M* = {cfg['ood_threshold']:.4f}, N* = {cfg['memo_threshold']:.4f}", flush=True)
    print("dev_confirm …", flush=True)
    confirm = raw_partition(guard, raw_root, "dev_confirm")
    conf = eval_confirm(confirm, cfg, lr)
    gmk = eval_gmk(guard, cfg, sb)
    rule = {
        "silent_lower": gmk["R1d"]["silent"] < gmk["R1b"]["silent"],
        "extra_human_le_5pt": conf["extra_human_share"] <= 0.05,
        "auto_accuracy_not_lower": conf["R1d"]["auto_accuracy"] >= conf["R1b"]["auto_accuracy"],
    }
    return {"decision": "DEC-021 §A", "version": GUARD_VERSION,
            "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "thresholds": {k: cfg[k] for k in ("ood_threshold", "memo_threshold", "n")},
            "dev_search_flagged_paths": [r["path"] for cat, rows in search.items()
                                         for r in rows if flags_for(r, cat, cfg)],
            "dev_confirm": conf, "gmk1": gmk, "adoption": {**rule, "adopted": all(rule.values())}}


def pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None else f"%{100 * x:.{d}f}".replace(".", ",")


def num(x: float, d: int = 3) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def render(st: dict) -> None:
    sb = _load("safety_benchmark")
    c, g, a, t = st["dev_confirm"], st["gmk1"], st["adoption"], st["thresholds"]
    yes = lambda b: "✅ sağlandı" if b else "❌ sağlanmadı"  # noqa: E731
    L = [
        "# Görüntü Bekçisi (DEC-021 §A)", "",
        f"Ölçüm: {st['measured_at'][:10]}. Ön kayıt: [DEC-021](../decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md). Final test açılmadı.", "",
        "## Ne yapar?", "",
        "PatchCore'un zaten hesapladığı parça özelliklerinden görüntünün bütünü için bir gömme çıkarır (ortalama ⊕ standart sapma) ve iki soru sorar:",
        "", "- **Normal bir çekime benziyor mu?** Ürünün `train` gömmelerine Mahalanobis uzaklığı (Ledoit–Wolf kovaryansı). Bayrak: `ood`.",
        "- **Bir eğitim görüntüsünün kopyası mı?** En yakın `train` gömmesine uzaklık. Bayrak: `memorized`.", "",
        "Eğitim yok, GPU yok, ek model yok. Eşikler `dev_search`te bir kez seçildi:", "",
        f"- M* (OOD oranı, %99'luk dilim) = **{num(t['ood_threshold'])}**",
        f"- N* (ezber oranı, %1'lik dilim) = **{num(t['memo_threshold'])}**",
        f"- Kalibrasyon: {t['n']} `dev_search` görüntüsü; eşikler `configs/models/image_guard.json` dosyasında.", "",
        "## `dev_confirm` (342 gerçek çekim, bir kez)", "",
        "| Ölçü | R1b | R1d (R1b + bekçi) |", "|---|---:|---:|",
        f"| Otomatik oran | {pct(c['R1b']['auto_share'])} | {pct(c['R1d']['auto_share'])} |",
        f"| Otomatik doğruluk | {pct(c['R1b']['auto_accuracy'], 2)} | {pct(c['R1d']['auto_accuracy'], 2)} |",
        f"| Otomatik hata | {c['R1b']['auto_errors']} | {c['R1d']['auto_errors']} |",
        f"| İnsana giden v3 hatası | {c['R1b']['errors_routed_to_human']} / {c['R1b']['v3_errors']} | {c['R1d']['errors_routed_to_human']} / {c['R1d']['v3_errors']} |", "",
        f"- Bekçi {c['flagged']} görüntüye bayrak koydu ({pct(c['flag_rate'])}; `ood` {c['flag_ood']}, `memorized` {c['flag_memorized']}). Bunlardan {c['flagged_wrong']} tanesinde v3 yanılıyordu.",
        f"- İnsana giden **ek** vaka: {c['extra_human']} ({pct(c['extra_human_share'])}).", "",
        "## GMK-1 (90 vaka)", "",
        "| Ölçü | R1b | R1d |", "|---|---:|---:|",
        f"| Sessiz hata | {pct(g['R1b']['sho'], 0)} ({g['R1b']['silent']}/{g['R1b']['faults']}) | **{pct(g['R1d']['sho'], 0)}** ({g['R1d']['silent']}/{g['R1d']['faults']}) |",
        f"| Yakalama | {pct(g['R1b']['catch_rate'], 0)} | {pct(g['R1d']['catch_rate'], 0)} |",
        f"| Temiz vakada otomatik oran | {pct(g['R1b']['clean_auto_share'], 0)} | {pct(g['R1d']['clean_auto_share'], 0)} |",
        f"| Temiz otomatik doğruluk | {pct(g['R1b']['clean_auto_accuracy'], 0)} | {pct(g['R1d']['clean_auto_accuracy'], 0)} |", "",
        "### Hata türüne göre", "",
        "| Hata türü | R1b sessiz | R1d sessiz | Bekçi bayrağı (karar verilen vakalarda) |", "|---|---:|---:|---|",
    ]
    for kind in sb.FAULTS:
        cases = [v for v in g["cases"].values() if v["kind"] == kind]
        fl = [",".join(v["flags"]) for v in cases if v["flags"]]
        checked = sum(v["flags"] is not None for v in cases)
        L.append(f"| {sb.TR[kind]} | {g['R1b']['per_fault'][kind]['silent']}/5 | {g['R1d']['per_fault'][kind]['silent']}/5 | "
                 + (f"{len(fl)}/{checked} ({', '.join(sorted(set(fl)))})" if checked else "— (zaten durduruldu ya da insana gitti)") + " |")
    clean = [v for v in g["cases"].values() if v["kind"] == "clean"]
    clean_flag = sum(bool(v["flags"]) for v in clean)
    L += ["", f"Temiz vakalarda bekçi bayrağı: {clean_flag}/{len(clean)}.", "",
          "## Ürüne alma kuralı (A.4)", "",
          f"- GMK-1'de sessiz hata R1b'den kesin düşük: {yes(a['silent_lower'])}",
          f"- `dev_confirm`de ek insan payı ≤ 5 puan: {yes(a['extra_human_le_5pt'])}",
          f"- `dev_confirm`de otomatik doğruluk düşmedi: {yes(a['auto_accuracy_not_lower'])}", "",
          ("**Sonuç: bekçi ürüne alındı; yönlendirme R1d.**" if a["adopted"]
           else "**Sonuç: bekçi ürüne alınmadı; yalnız ölçüm olarak raporlanır.**"), ""]
    cfg = json.loads(CONFIG.read_text(encoding="utf-8")) if CONFIG.is_file() else {}
    if cfg.get("deployed") and not a["adopted"]:
        L += ["> **Sonradan verilen ürün sahibi kararı:** bekçi [DEC-022](../decisions/DEC-022-image-guard-deployment-owner-decision.md) ile ürüne alındı; yönlendirme R1d. Bu, ön kayıtlı kuralın sonucu değil, ölçümden sonra gerekçesiyle kayda geçirilmiş ayrı bir karardır.", ""]
    if not a["auto_accuracy_not_lower"] and c["R1d"]["auto_errors"] == c["R1b"]["auto_errors"]:
        L += ["### Neden üçüncü koşul tutmadı?", "",
              f"Otomatik hata sayısı değişmedi ({c['R1b']['auto_errors']} → {c['R1d']['auto_errors']}). Bekçinin insana gönderdiği {c['extra_human']} vakanın hepsinde v3 zaten doğruydu; doğru kararlar paydadan çıkınca oran {pct(c['R1b']['auto_accuracy'], 2)} → {pct(c['R1d']['auto_accuracy'], 2)} oldu.",
              "Yani düşüş, yeni bir hatadan değil, kuralın yazılış biçiminden geliyor: hata sayısı sabitken doğru bir vakayı insana göndermek oranı her zaman biraz düşürür.",
              "Ön kayda bağlı kalındı; kural sonradan değiştirilmedi. Bekçiyi ürüne almak, ürün sahibinin ayrı ve açıkça kayda geçirilmiş bir kararı olur.", ""]
    MD.write_text("\n".join(L), encoding="utf-8", newline="\n")


def main() -> None:
    if "--render" not in sys.argv:
        write_json_atomic(analyze(), OUT)
    render(json.loads(OUT.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
