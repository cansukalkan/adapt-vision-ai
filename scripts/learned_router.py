# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 8 / DEC-019 §2 ve §1.5: öğrenen yönlendirici ve R1b güvenlik eki (geliştirme verisi).

Hedef: v3'ün kararı yanlış mı ("ek ajan / insan faydalı olur"). Öznitelikler karar anında
var olan ucuz sayılardır: skor/eşik oranı, |log oran|, klasik model oranı, modeller çelişiyor mu,
dönüşüm altında tutarlı mı, parlaklık, kontrast, normalize keskinlik. Ürün kimliği yok.

Eğitim yalnız dev_search; değerlendirme dev_confirm (bir kez). Olasılık eşiği dev_search'te
katlama dışı (5 katlı, tohumlu) olasılıklarla seçilir: otomatik doğruluk R1'in dev_search
otomatik doğruluğundan düşük olmamak koşuluyla otomatik oranı en büyük. Final test açılmaz.

v3 ve klasik skorlar ``reports/hitl/routing.json``'dan gelir (yeniden hesaplanmaz). Kalite
ölçümleri ve yakın tekrar denetimi dev görüntülerinde bir kez hesaplanıp önbelleğe yazılır.

Çalıştırma:  uv run python scripts/learned_router.py [--render]
Çıktı:       reports/agents/learned_router.json, docs/results/learned_router.md
"""

from __future__ import annotations

import json
import math
import sys
from datetime import UTC, datetime

import numpy as np

from adapt_vision.agents import router
from adapt_vision.config import get_settings
from adapt_vision.files import write_json_atomic

SEED = 20261214
ROOT = get_settings().project_root
ROUTING = ROOT / "reports" / "hitl" / "routing.json"
FEATURES = ROOT / "reports" / "agents" / "router_features.json"
OUT = ROOT / "reports" / "agents" / "learned_router.json"
MD = ROOT / "docs" / "results" / "learned_router.md"
NAMES = ("ratio", "abs_log_ratio", "classic_ratio", "models_disagree", "tta_inconsistent",
         "brightness", "contrast", "norm_sharpness")
NAMES_TR = {"ratio": "skor/eşik oranı", "abs_log_ratio": "|log oran|", "classic_ratio": "klasik model oranı",
            "models_disagree": "modeller çelişiyor", "tta_inconsistent": "dönüşümde tutarsız",
            "brightness": "parlaklık", "contrast": "kontrast", "norm_sharpness": "normalize keskinlik"}
QUALITY_FLAGS = ("underexposed", "overexposed", "low_contrast")


def measure_extras() -> dict:
    """Dev görüntülerinde kalite ölçümleri (v2 kuralı) ve yakın tekrar denetimi (güvenilir ürünlerde)."""
    from PIL import Image

    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.agents.data_checks import (
        measure_quality,
        normalized_sharpness,
        quality_flags_v2,
    )
    from adapt_vision.execution.worker import analyzer_paths

    tools = RealCaseTools(analyzer_paths(get_settings()))
    rows = json.loads(ROUTING.read_text(encoding="utf-8"))["rows"]
    state = json.loads(FEATURES.read_text(encoding="utf-8")) if FEATURES.is_file() else {"rows": {}}
    for key, items in rows.items():
        if key in state["rows"]:
            continue
        category = key.split(":")[1]
        health = ROOT / "reports" / "health" / f"{category}_health.json"
        calibration = None
        if health.is_file():
            summary = json.loads(health.read_text(encoding="utf-8"))
            summary = summary.get("summary", summary)
            cal = summary.get("near_duplicate_calibration") or {}
            if "threshold" in cal:
                calibration = {"threshold": cal["threshold"],
                               "reliable": (summary.get("near_duplicate") or {}).get("reliable", False)}
        out = []
        for row in items:
            path = tools.paths.raw_root / row["path"]
            tools.analyzer.guard.assert_research_access(path)  # final test → hata
            with Image.open(path) as image:
                m = measure_quality(image)
            flags, _ = quality_flags_v2(m, category)
            dup = tools.duplicates(path, category, calibration)
            out.append({"brightness": m["mean_brightness"], "contrast": m["contrast_std"],
                        "norm_sharpness": normalized_sharpness(m), "flags": flags,
                        "duplicate": bool(dup.get("duplicate")), "duplicate_checked": bool(dup.get("checked"))})
        state["rows"][key] = out
        write_json_atomic(state, FEATURES)
        print(f"{key:24} {len(out)} görüntü", flush=True)
    return state


def dataset(partition: str) -> list[dict]:
    rows = json.loads(ROUTING.read_text(encoding="utf-8"))["rows"]
    extras = json.loads(FEATURES.read_text(encoding="utf-8"))["rows"]
    out = []
    for key, items in rows.items():
        if not key.startswith(partition + ":"):
            continue
        for row, extra in zip(items, extras[key], strict=True):
            ratio = row["score"] / row["threshold"]
            above = row["score"] > row["threshold"]
            out.append({**row, **extra, "category": key.split(":")[1], "ratio": ratio, "above": above,
                        "wrong": above != bool(row["y"]),
                        "x": [ratio, abs(math.log(max(ratio, 1e-6))),
                              row["classic_score"] / max(row["classic_reference"], 1e-9),
                              float(above != row["classic_above"]), float(not row["tta_consistent"]),
                              extra["brightness"], extra["contrast"], extra["norm_sharpness"]]})
    return out


def rule_human(row: dict, rule: str) -> bool:
    """R1 (ürün kuralı: bant ∨ çelişki ∨ bulanık) ve R1b (R1 ∨ kalite uyarısı ∨ yakın tekrar)."""
    r1 = (router.is_ambiguous(row["ratio"]) or row["above"] != row["classic_above"]
          or "blur_warning" in row["flags"])
    if rule == "R1":
        return r1
    if rule == "R1b":
        return r1 or any(f in QUALITY_FLAGS for f in row["flags"]) or row["duplicate"]
    raise ValueError(rule)


def cell(rows: list[dict], human: list[bool]) -> dict:
    n = len(rows)
    human = [bool(h) for h in human]
    auto = [not h for h in human]
    n_auto = sum(auto)
    auto_right = sum(a and not r["wrong"] for a, r in zip(auto, rows, strict=True))
    wrong = sum(r["wrong"] for r in rows)
    caught = sum(h and r["wrong"] for h, r in zip(human, rows, strict=True))
    return {"n": n, "n_auto": n_auto, "auto_share": n_auto / n, "auto_accuracy": auto_right / n_auto if n_auto else None,
            "auto_errors": n_auto - auto_right, "v3_errors": wrong, "errors_routed_to_human": caught}


def models():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.tree import DecisionTreeClassifier

    return {
        "logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=2000)),
        "tree": lambda: DecisionTreeClassifier(max_depth=3, class_weight="balanced", min_samples_leaf=10, random_state=SEED),
    }


def choose_threshold(probs: np.ndarray, rows: list[dict], floor: float) -> float:
    """Otomatik doğruluk ≥ floor iken otomatik oranı en büyük yapan eşik (p ≥ t → insan)."""
    best_t, best_share = 0.0, -1.0
    for t in sorted(set(np.round(probs, 6).tolist()) | {1.01}):
        human = [p >= t for p in probs]
        c = cell(rows, human)
        if c["n_auto"] and c["auto_accuracy"] >= floor and c["auto_share"] > best_share:
            best_t, best_share = t, c["auto_share"]
    return float(best_t)


def analyze() -> dict:
    from sklearn.model_selection import StratifiedKFold, cross_val_predict

    search, confirm = dataset("dev_search"), dataset("dev_confirm")
    xs, ys = np.array([r["x"] for r in search]), np.array([int(r["wrong"]) for r in search])
    xc = np.array([r["x"] for r in confirm])
    rules = {part: {rule: cell(rows, [rule_human(r, rule) for r in rows]) for rule in ("R1", "R1b")}
             for part, rows in (("dev_search", search), ("dev_confirm", confirm))}
    floor = rules["dev_search"]["R1"]["auto_accuracy"]
    out = {"rules": rules, "floor_auto_accuracy": floor, "learned": {}}
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    for name, make in models().items():
        oof = cross_val_predict(make(), xs, ys, cv=folds, method="predict_proba")[:, 1]
        t = choose_threshold(oof, search, floor)
        model = make().fit(xs, ys)
        pc = model.predict_proba(xc)[:, 1]
        entry = {"threshold": t,
                 "dev_search_oof": cell(search, [p >= t for p in oof]),
                 "dev_confirm": cell(confirm, [p >= t for p in pc])}
        if name == "logistic":
            coefs = model[-1].coef_[0]
            entry["coefficients"] = {n: round(float(c), 4) for n, c in zip(NAMES, coefs, strict=True)}
        else:
            from sklearn.tree import export_text

            entry["tree"] = export_text(model, feature_names=list(NAMES))
            entry["importances"] = {n: round(float(v), 4) for n, v in zip(NAMES, model.feature_importances_, strict=True)}
        r1 = rules["dev_confirm"]["R1"]
        c = entry["dev_confirm"]
        entry["adopt"] = bool(c["auto_share"] - r1["auto_share"] >= 0.05
                              and (c["auto_accuracy"] or 0) >= r1["auto_accuracy"]
                              and c["errors_routed_to_human"] >= r1["errors_routed_to_human"])
        out["learned"][name] = entry
    r1, r1b = rules["dev_confirm"]["R1"], rules["dev_confirm"]["R1b"]
    out["r1b_adopt"] = bool(r1["auto_share"] - r1b["auto_share"] <= 0.02)
    out["counts"] = {"dev_search": len(search), "dev_confirm": len(confirm),
                     "dev_search_errors": int(ys.sum()), "dev_confirm_errors": int(sum(r["wrong"] for r in confirm))}
    return out


def pct(x: float | None) -> str:
    return "—" if x is None else f"%{100 * x:.1f}".replace(".", ",")


def render(state: dict) -> None:
    a = state["analysis"]
    lines = ["# Öğrenen yönlendirici ve R1b güvenlik eki (DEC-019 §2, §1.5)", "",
             f"Ölçüm: {state['measured_at']} · eğitim dev_search ({a['counts']['dev_search']} görüntü, {a['counts']['dev_search_errors']} v3 hatası) · "
             f"değerlendirme dev_confirm ({a['counts']['dev_confirm']} görüntü, {a['counts']['dev_confirm_errors']} v3 hatası) · final test açılmadı.", "",
             "Hedef: v3'ün yanlış olduğu vakayı insana göndermek. R1 = ürün kuralı (bant ∨ modeller çelişiyor ∨ bulanık). "
             "Öğrenen sürümlerin eşiği dev_search'te katlama dışı olasılıklarla, otomatik doğruluk R1'den düşük kalmayacak biçimde seçildi.", "",
             "## dev_confirm (birincil)", "",
             "| Yönlendirici | Otomatik karar | Otomatik doğruluk | Otomatik hatalı | İnsana giden v3 hatası |", "|---|---|---|---|---|"]

    def row(label: str, c: dict) -> str:
        return f"| {label} | {pct(c['auto_share'])} ({c['n_auto']}/{c['n']}) | {pct(c['auto_accuracy'])} | {c['auto_errors']} | {c['errors_routed_to_human']}/{c['v3_errors']} |"

    lines.append(row("R1 (kural, ürün)", a["rules"]["dev_confirm"]["R1"]))
    lines.append(row("R1b (R1 + kalite/tekrar uyarısı)", a["rules"]["dev_confirm"]["R1b"]))
    for name, label in (("logistic", "Lojistik regresyon"), ("tree", "Karar ağacı (derinlik 3)")):
        lines.append(row(f"{label} (eşik {a['learned'][name]['threshold']:.3f})".replace(".", ","), a["learned"][name]["dev_confirm"]))
    lines += ["", "## dev_search (eğitim verisi; öğrenenler için katlama dışı)", "",
              "| Yönlendirici | Otomatik karar | Otomatik doğruluk | Otomatik hatalı | İnsana giden v3 hatası |", "|---|---|---|---|---|"]
    lines.append(row("R1", a["rules"]["dev_search"]["R1"]))
    lines.append(row("R1b", a["rules"]["dev_search"]["R1b"]))
    for name, label in (("logistic", "Lojistik regresyon"), ("tree", "Karar ağacı")):
        lines.append(row(label, a["learned"][name]["dev_search_oof"]))
    coef = a["learned"]["logistic"]["coefficients"]
    imp = a["learned"]["tree"]["importances"]
    lines += ["", "## Öğrenen modeller neye bakıyor", "",
              "Lojistik regresyon katsayıları (standartlaştırılmış): " + ", ".join(f"{NAMES_TR[k]} {v:+.2f}" for k, v in sorted(coef.items(), key=lambda kv: -abs(kv[1]))).replace(".", ",") + ".", "",
              "Karar ağacı önemleri: " + ", ".join(f"{NAMES_TR[k]} {v:.2f}" for k, v in sorted(imp.items(), key=lambda kv: -kv[1]) if v > 0).replace(".", ",") + ".", "",
              "```", a["learned"]["tree"]["tree"].rstrip(), "```", "", "## Karar (ön kayıttaki kurala göre)", ""]
    for name, label in (("logistic", "Lojistik regresyon"), ("tree", "Karar ağacı")):
        lines.append(f"- {label}: {'ürün kuralı olur' if a['learned'][name]['adopt'] else 'ürün kuralı olmaz; kural tabanlı R1 kalır'} "
                     "(koşul: dev_confirm'de otomatik oran ≥ R1 + 5 puan, otomatik doğruluk ≥ R1, yakalanan hata ≥ R1).")
    r1, r1b = a["rules"]["dev_confirm"]["R1"], a["rules"]["dev_confirm"]["R1b"]
    for name, label in (("logistic", "Lojistik regresyon"), ("tree", "Karar ağacı")):
        if a["learned"][name]["dev_search_oof"]["n_auto"] == 0:
            lines.append(f"- {label}: dev_search'te hiçbir olasılık eşiği R1'in otomatik doğruluğunu "
                         f"({pct(a['floor_auto_accuracy'])}) tutturamadı; bu yüzden her vaka insana gider (otomatik oran %0).")
    lr, c1 = a["learned"]["logistic"]["dev_confirm"], r1
    lines.append(f"- Ödünleşim: lojistik regresyon otomatik oranı {pct(c1['auto_share'])} → {pct(lr['auto_share'])} çıkarıyor "
                 f"(insan iş yükü yaklaşık %{100 * (c1['n'] - c1['n_auto'] - (lr['n'] - lr['n_auto'])) / max(c1['n'] - c1['n_auto'], 1):.0f} azalır), "
                 f"ama {c1['errors_routed_to_human'] - lr['errors_routed_to_human']} v3 hatasını daha otomatik geçirir. Ürün güvenliği öncelikli olduğu için R1 kalır; "
                 "bu, gelecekte daha çok etiketli hatayla yeniden denenecek bir seçenektir.")
    lines.append("- Karar ağacının öğrendiği tek ölçüt skor/eşik oranıdır ve öğrendiği bölge (yaklaşık 0,84–1,00 → hata riski) kural tabanlı bandın "
                 "(0,85–1,15) eşiğin altındaki yarısıdır: veriden öğrenilen kural, elle yazılan kuralı büyük ölçüde doğruluyor.")
    drop = 100 * (r1["auto_share"] - r1b["auto_share"])
    lines.append(f"- R1b güvenlik eki: temiz dev_confirm'de otomatik oranı {drop:.1f} puan düşürüyor → ".replace(".", ",")
                 + ("**ürün kuralı olur** (sınır 2 puan)." if a["r1b_adopt"] else "ürün kuralı olmaz (sınır 2 puan)."))
    lines.append(f"- v3 hata sayısı küçük ({a['counts']['dev_search_errors']} / {a['counts']['dev_confirm_errors']}); sonuç keşifseldir.")
    MD.parent.mkdir(parents=True, exist_ok=True)
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    if "--render" not in sys.argv:
        measure_extras()
    state = {"measured_at": datetime.now(UTC).isoformat(timespec="seconds"), "seed": SEED, "decision": "DEC-019",
             "analysis": analyze()}
    write_json_atomic(state, OUT)
    render(state)
    print(MD.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
