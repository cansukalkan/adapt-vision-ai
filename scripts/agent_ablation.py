# ruff: noqa: E501  (rapor metin kalıpları)
"""Öncelik 8 / DEC-019 §1: düz hat ile ajan zinciri aynı vakalarda (ablasyon + hata enjeksiyonu).

(a) Düz hat: görüntü → v3.2 PatchCore skoru → ürün eşiği → karar (kontrol yok, yönlendirme yok).
(b) Ajan zinciri: ürünün vaka zinciri (``CasePipeline``, gerçek araçlar, R1 yönlendirme) — yalnız
    ``adapt_ablation`` veri tabanında. Ana veri tabanına ve çalışan siteye dokunulmaz.

Final test görüntüsünün pikseline dokunulmaz: "final_split" hatası bir dev_confirm kopyasıdır,
kaydında yalnız kaynak yolu final_test'teki bir yol olarak yazılır (yol, split kilit dosyasından
okunur; görüntü açılmaz).

Çalıştırma (ablasyon veri tabanıyla):
    ADAPT_DATABASE_URL=.../adapt_ablation uv run python scripts/agent_ablation.py
    uv run python scripts/agent_ablation.py --render      (yalnız raporla)
Çıktı: reports/agents/ablation.json, docs/results/agent_ablation.md
"""

from __future__ import annotations

import hashlib
import json
import shutil
import statistics
import sys
import time
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from adapt_vision.config import get_settings
from adapt_vision.files import write_json_atomic

SEED = 20261214
CATEGORIES = ("bottle", "hazelnut", "screw", "tile", "zipper")
FAULTS = ("truncated", "tampered", "resized", "final_split", "unknown_source", "dark",
          "overexposed", "low_contrast", "blurred", "near_duplicate")
SCORED_FAULTS = ("dark", "overexposed", "low_contrast", "blurred", "near_duplicate")
ROOT = get_settings().project_root
OUT = ROOT / "reports" / "agents" / "ablation.json"
MD = ROOT / "docs" / "results" / "agent_ablation.md"
DERIVED = "demo/derived/ablation"
TR = {"bottle": "şişe", "hazelnut": "fındık", "screw": "vida", "tile": "fayans", "zipper": "fermuar"}
FAULT_TR = {
    "truncated": "Bozuk dosya (sonu kesik)", "tampered": "Kayıttan sonra değiştirilmiş dosya",
    "resized": "Kayıttan sonra küçültülmüş dosya", "final_split": "Final test kaynağı (sızıntı)",
    "unknown_source": "Split'te olmayan kaynak", "dark": "Aşırı karanlık", "overexposed": "Aşırı parlak",
    "low_contrast": "Düşük kontrast", "blurred": "Bulanık", "near_duplicate": "Eğitim görüntüsünün yakın kopyası",
}
ROLE_TR = {
    "integrity_checker": "Bütünlük Denetçisi", "split_guardian": "Split Bekçisi",
    "quality_inspector": "Kalite Ölçümcüsü", "duplicate_detector": "Tekrar Avcısı",
    "router": "Yönlendirici", "validator": "Denetçi", "data_reliability": "Veri Uzmanı",
    "failure_analyst": "Hata Analisti", "acceptance_judge": "Hakem",
}


# ---- vaka kümesi -------------------------------------------------------------------------

def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_cases(tools) -> list[dict]:
    from PIL import Image, ImageEnhance, ImageFilter

    from adapt_vision.evaluation.model_search import labelled

    rng = np.random.default_rng(SEED)
    guard = tools.analyzer.guard
    raw = tools.paths.raw_root
    target_dir = ROOT / DERIVED
    if target_dir.exists():
        shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True)
    cases = []
    for category in CATEGORIES:
        items = labelled(guard, category, "dev_confirm")
        normal = [i for i in items if i[1] == 0]
        defect = [i for i in items if i[1] == 1]
        order_n = rng.permutation(len(normal))
        order_d = rng.permutation(len(defect))
        clean = [normal[i] for i in order_n[:4]] + [defect[i] for i in order_d[:4]]
        rest = [normal[i] for i in order_n[4:]] + [defect[i] for i in order_d[4:]]
        # dev_confirm küçükse (ör. şişe: 16 görüntü) kaynak görüntü farklı hata türlerinde
        # tekrar kullanılır; her hata türü ayrı bir dosya üretir.
        picks = rng.choice(len(rest), size=len(FAULTS), replace=len(rest) < len(FAULTS))
        fault_sources = [rest[i] for i in picks]
        final_paths = guard.split.paths(category, ("final_test",))  # yalnız yol adı
        train = tools.analyzer.train_paths(category)
        for n, (path, y, defect_type) in enumerate(clean):
            name = f"{category}_clean_{n}"
            target = target_dir / f"{name}.png"
            shutil.copyfile(path, target)
            with Image.open(target) as image:
                width, height = image.size
            cases.append({"id": name, "kind": "clean", "category": category, "y": y,
                          "defect_type": defect_type, "file": target, "source_path": _rel(path, raw),
                          "width": width, "height": height, "sha256": _sha(target)})
        for fault, (path, y, defect_type) in zip(FAULTS, fault_sources, strict=True):
            name = f"{category}_{fault}"
            target = target_dir / f"{name}.png"
            case = {"id": name, "kind": fault, "category": category, "y": y, "defect_type": defect_type,
                    "file": target, "source_path": _rel(path, raw)}
            with Image.open(path) as image:
                image = image.convert("RGB")
                size = image.size
                if fault == "dark":
                    ImageEnhance.Brightness(image).enhance(0.12).save(target)
                elif fault == "overexposed":
                    ImageEnhance.Brightness(image).enhance(3.5).save(target)
                elif fault == "low_contrast":
                    ImageEnhance.Contrast(image).enhance(0.08).save(target)
                elif fault == "blurred":
                    image.filter(ImageFilter.GaussianBlur(6)).save(target)
                else:
                    shutil.copyfile(path, target)
            if fault == "final_split":
                case["source_path"] = final_paths[int(rng.integers(len(final_paths)))]
            elif fault == "unknown_source":
                case["source_path"] = f"{category}/test/good/999999.png"
            elif fault == "near_duplicate":
                src = train[int(rng.integers(len(train)))]
                with Image.open(src) as image:
                    arr = np.asarray(image.convert("RGB"), dtype=np.int16)
                noise = rng.integers(-2, 3, size=arr.shape)
                Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8)).save(target)
                case.update({"y": 0, "defect_type": "good", "train_source": _rel(src, raw)})
                with Image.open(target) as image:
                    size = image.size
            if fault == "truncated":  # kendi parmak iziyle kayıtlı ama açılamayan dosya
                data = target.read_bytes()
                target.write_bytes(data[: int(len(data) * 0.6)])
            case["width"], case["height"] = size
            case["sha256"] = _sha(target)  # kayıttaki parmak izi
            cases.append(case)
    return cases


def _rel(path: Path, raw: Path) -> str:
    return path.relative_to(raw).as_posix()


def corrupt_after_register(cases: list[dict]) -> None:
    """Kayıttan SONRA dosyayı bozar (kayıt parmak izi ve boyutu eski kalır)."""
    from PIL import Image

    for case in cases:
        target = case["file"]
        if case["kind"] == "tampered":
            with Image.open(target) as image:
                image = image.convert("RGB")
            w, h = image.size
            image.paste((0, 0, 0), (w // 2 - 16, h // 2 - 16, w // 2 + 16, h // 2 + 16))
            image.save(target)
        elif case["kind"] == "resized":
            with Image.open(target) as image:
                small = image.convert("RGB").resize((image.width // 2, image.height // 2))
            small.save(target)


# ---- (a) düz hat ---------------------------------------------------------------------------

def plain_arm(tools, cases: list[dict]) -> dict[str, dict]:
    out = {}
    for case in cases:
        t0 = time.perf_counter()
        try:
            result = tools.match(case["file"], case["category"], None)
            out[case["id"]] = {"status": "decided", "decision": "defect" if result["predicted_defect"] else "normal",
                               "score": result["score"], "ratio": result["ratio_to_reference"]}
        except Exception as exc:  # noqa: BLE001 — düz hatta hata yakalama yok; çökmeyi kaydet
            out[case["id"]] = {"status": "crashed", "error": type(exc).__name__}
        out[case["id"]]["ms"] = round((time.perf_counter() - t0) * 1000, 1)
    return out


# ---- (b) ajan zinciri -----------------------------------------------------------------------

def agent_arm(tools, cases: list[dict]) -> dict[str, dict]:
    from sqlalchemy import insert, select

    from adapt_vision.agents.pipeline import CasePipeline
    from adapt_vision.storage import jobs, repositories
    from adapt_vision.storage.db import make_engine, make_session_factory, session_scope
    from adapt_vision.storage.models import AgentResult, Asset, Case, Prediction

    settings = get_settings()
    engine = make_engine(settings.database_url)
    factory = make_session_factory(engine)
    pipeline = CasePipeline(factory, ROOT, tools, "ablation:worker", auto_route=True)
    ids = {}
    with session_scope(factory) as session:
        for case in cases:
            asset_id = "ast_abl_" + hashlib.sha256(case["id"].encode()).hexdigest()[:12]
            session.execute(insert(Asset).values(
                id=asset_id, source_id="mvtec_ad", raw_uri=f"{DERIVED}/{case['file'].name}",
                sha256=case["sha256"], mime="image/png", width=case["width"], height=case["height"],
                group_id=f"grp_abl_{case['id']}"[:64], asset_type="image", category=case["category"],
                official_split="test", defect_type=case["defect_type"], is_anomaly=bool(case["y"]),
                source_path=case["source_path"]))
            ids[case["id"]] = asset_id
    corrupt_after_register(cases)
    out = {}
    for case in cases:
        with session_scope(factory) as session:
            created, _ = repositories.create_case(session, ids[case["id"]], f"Ablasyon: {case['id']}",
                                                  None, f"ablation:{case['id']}")
            case_id = created.id
        t0 = time.perf_counter()
        with session_scope(factory) as session:
            job = jobs.claim_next(session, "ablation:worker", 600, (jobs.CASE_PIPELINE,))
            session.expunge(job)
        if job.case_id != case_id:
            raise SystemExit("Beklenmeyen iş sırası.")
        outcome = pipeline.run(job)
        ms = round((time.perf_counter() - t0) * 1000, 1)
        with session_scope(factory) as session:
            status = session.get(Case, case_id).status
            rows = list(session.scalars(select(AgentResult).where(AgentResult.case_id == case_id)
                                        .order_by(AgentResult.created_at)))
            pred = session.scalars(select(Prediction).where(Prediction.case_id == case_id)).first()
            steps = [{"step": r.step, "role": r.role_id, "status": r.status,
                      "flags": (r.output or {}).get("flags", []),
                      "error_code": (r.output or {}).get("error_code"),
                      "summary": (r.output or {}).get("summary", "")[:200],
                      "duplicate": (r.output or {}).get("duplicate"),
                      "checked": (r.output or {}).get("checked"),
                      "route": (r.output or {}).get("route"),
                      "reasons": (r.output or {}).get("reasons"),
                      "verdict": _verdict((r.output or {}).get("verdict"))} for r in rows]
            decision = None
            if pred is not None:
                threshold = (pred.details or {}).get("decision_threshold") or pred.normal_reference_max
                decision = "defect" if pred.score > threshold else "normal"
        out[case["id"]] = {"case_id": case_id, "outcome": outcome, "status": status, "decision": decision,
                           "ms": ms, "steps": steps}
        print(f"{case['id']:28} {status:16} {decision or '-':7} {ms / 1000:6.1f} sn", flush=True)
    engine.dispose()
    return out


def _verdict(value) -> str | None:
    return value.get("status") if isinstance(value, dict) else value


# ---- sınıflandırma ve özet --------------------------------------------------------------------

def classify(case: dict, agent: dict) -> dict:
    """Ajan kolunda: kim yakaladı, nasıl (durdurma / uyarı / insana yönlendirme)."""
    steps = agent["steps"]
    failed = next((s for s in steps if s["status"] == "failed"), None)
    flags = next((s["flags"] for s in steps if s["step"] == "quality"), [])
    dup = next((s for s in steps if s["step"] == "duplicates"), {})
    triage = next((s for s in steps if s["step"] == "triage"), {})
    validate = next((s for s in steps if s["step"] == "validate"), {})
    catchers, how = [], None
    if failed:
        catchers.append(failed["role"])
        how = f"zinciri durdurdu ({failed['error_code']})"
    else:
        if flags:
            catchers.append("quality_inspector")
        if dup.get("duplicate"):
            catchers.append("duplicate_detector")
        if validate.get("verdict") == "insufficient_evidence":
            catchers.append("validator")
        if triage.get("route") == "human":
            catchers.append("router")
    human = agent["status"] in ("awaiting_review", "needs_evidence")
    stopped = failed is not None
    warned = bool(flags) or bool(dup.get("duplicate"))
    if not how:
        how = ("uyarı + insana yönlendirdi" if warned and human else
               "uyarı verdi ama otomatik geçti" if warned else
               "insana yönlendirdi" if human else "otomatik geçti")
    caught = stopped or ((warned or human) and agent["status"] != "auto_decided")
    return {"catchers": catchers, "how": how, "stopped": stopped, "warned": warned, "human": human,
            "caught": caught, "flags": flags, "duplicate_checked": dup.get("checked"),
            "triage_reasons": triage.get("reasons") or []}


def summarize(state: dict) -> dict:
    cases = state["cases"]
    plain, agent = state["plain_warm"], state["agent"]
    rows = []
    for c in cases:
        cls = classify(c, agent[c["id"]])
        p = plain[c["id"]]
        a = agent[c["id"]]
        rows.append({"id": c["id"], "kind": c["kind"], "category": c["category"], "y": c["y"],
                     "plain_status": p["status"], "plain_decision": p.get("decision"),
                     "plain_correct": (p.get("decision") == ("defect" if c["y"] else "normal")) if p["status"] == "decided" else None,
                     "agent_status": a["status"], "agent_decision": a["decision"],
                     "agent_correct": (a["decision"] == ("defect" if c["y"] else "normal")) if a["decision"] else None,
                     "plain_ms": p["ms"], "agent_ms": a["ms"], **cls})
    clean = [r for r in rows if r["kind"] == "clean"]
    faults = [r for r in rows if r["kind"] != "clean"]
    scored = [r for r in rows if r["kind"] == "clean" or r["kind"] in SCORED_FAULTS]

    def acc(items, key):
        vals = [r[key] for r in items if r[key] is not None]
        return {"correct": sum(vals), "n": len(vals), "rate": round(sum(vals) / len(vals), 4) if vals else None}

    auto_clean = [r for r in clean if r["agent_status"] == "auto_decided"]
    per_fault = {}
    for fault in FAULTS:
        items = [r for r in faults if r["kind"] == fault]
        per_fault[fault] = {
            "n": len(items),
            "plain_silent": sum(r["plain_status"] == "decided" for r in items),
            "plain_crashed": sum(r["plain_status"] == "crashed" for r in items),
            "agent_caught": sum(r["caught"] for r in items),
            "agent_stopped": sum(r["stopped"] for r in items),
            "agent_auto": sum(r["agent_status"] == "auto_decided" for r in items),
            "catchers": dict(Counter(role for r in items for role in r["catchers"][:1])),
            "how": dict(Counter(r["how"] for r in items)),
            "missed": [r["id"] for r in items if not r["caught"]],
        }
    roles = role_activity(state)
    return {
        "rows": rows,
        "clean": {"n": len(clean), "plain_accuracy": acc(clean, "plain_correct"),
                  "agent_decision_accuracy": acc(clean, "agent_correct"),
                  "agent_auto": len(auto_clean), "agent_human": sum(r["human"] for r in clean),
                  "agent_auto_accuracy": acc(auto_clean, "agent_correct")},
        "scored_faults": {"plain_accuracy": acc([r for r in scored if r["kind"] != "clean"], "plain_correct"),
                          "agent_decision_accuracy": acc([r for r in scored if r["kind"] != "clean"], "agent_correct")},
        "faults": {"n": len(faults), "plain_silent": sum(r["plain_status"] == "decided" for r in faults),
                   "plain_crashed": sum(r["plain_status"] == "crashed" for r in faults),
                   "agent_caught": sum(r["caught"] for r in faults),
                   "agent_stopped": sum(r["stopped"] for r in faults),
                   "agent_silent_auto": sum((not r["caught"]) and r["agent_status"] == "auto_decided" for r in faults),
                   "per_fault": per_fault},
        "human": {"plain": 0, "agent": sum(r["human"] for r in rows), "n": len(rows)},
        "time_ms": {"plain_median": statistics.median(r["plain_ms"] for r in rows),
                    "agent_median": statistics.median(r["agent_ms"] for r in rows),
                    "plain_total": round(sum(r["plain_ms"] for r in rows)),
                    "agent_total": round(sum(r["agent_ms"] for r in rows))},
        "roles": roles,
    }


def role_activity(state: dict) -> dict:
    """DEC-019 §4: her rolün bu vakalarda ne yaptığı."""
    activity: dict[str, Counter] = defaultdict(Counter)
    for c in state["cases"]:
        for s in state["agent"][c["id"]]["steps"]:
            a = activity[s["role"]]
            a["steps"] += 1
            if s["status"] == "failed":
                a["stopped"] += 1
            if s["flags"]:
                a["flagged"] += 1
            if s["duplicate"]:
                a["flagged"] += 1
            if s["route"] == "human":
                a["routed_human"] += 1
            if s["verdict"] == "insufficient_evidence":
                a["insufficient"] += 1
    return {role: dict(counter) for role, counter in sorted(activity.items())}


# ---- rapor ----------------------------------------------------------------------------------

def pct(x: float | None) -> str:
    return "—" if x is None else f"%{100 * x:.1f}".replace(".", ",")


def sec(ms: float) -> str:
    return f"{ms / 1000:.2f} sn".replace(".", ",")


def frac(d: dict) -> str:
    return f"{pct(d['rate'])} ({d['correct']}/{d['n']})"


def render(state: dict) -> None:
    runs = state["runs"]
    main = runs.get("R1b") or runs["R1"]
    old = runs.get("R1") if "R1b" in runs else None
    s, o = main["summary"], (old or {}).get("summary")
    clean, faults = s["clean"], s["faults"]
    cols = "| Ölçü | Düz hat | Ajan zinciri, R1 (önceki kural) | Ajan zinciri, R1b (ürün kuralı) |" if o else "| Ölçü | Düz hat | Ajan zinciri |"
    sep = "|---|---|---|---|" if o else "|---|---|---|"

    def line(label: str, plain: str, fn) -> str:
        return f"| {label} | {plain} | {fn(o)} | {fn(s)} |" if o else f"| {label} | {plain} | {fn(s)} |"

    lines = [
        "# Ajan ablasyonu ve hata enjeksiyonu (DEC-019 §1)", "",
        f"Ölçüm: {main['measured_at']} · tohum {SEED} · ürünler: {', '.join(TR[c] for c in CATEGORIES)} · model: etkin v3.2 (PatchCore) · final test açılmadı.", "",
        "**Düz hat:** görüntü → skor → eşik → karar (kontrol ve yönlendirme yok). **Ajan zinciri:** ürünün vaka zinciri, ayrı veri tabanında (`adapt_ablation`). "
        "Aynı 90 dosya, aynı model, aynı eşik. R1 = DEC-018 kuralı; R1b = DEC-019 §1.5 güvenlik eki (kalite uyarısı ve yakın tekrar da insana gider).", "",
        "## Özet", "", cols, sep,
        line(f"Temiz vakalarda doğruluk ({clean['n']} vaka)", frac(clean["plain_accuracy"]), lambda x: frac(x["clean"]["agent_decision_accuracy"]) + " — modelin kararı"),
        line("Temiz vakalarda otomatik karar", f"{clean['n']}/{clean['n']}", lambda x: f"{x['clean']['agent_auto']}/{x['clean']['n']} (doğruluk {pct(x['clean']['agent_auto_accuracy']['rate'])})"),
        line(f"Hatalı vakalarda yakalanan ({faults['n']} vaka)", f"0 (çöken: {faults['plain_crashed']})", lambda x: f"**{x['faults']['agent_caught']}/{x['faults']['n']}** (durduran: {x['faults']['agent_stopped']})"),
        line("Hatalı vakada uyarısız karar", f"{faults['plain_silent']}/{faults['n']}", lambda x: f"{x['faults']['agent_silent_auto']}/{x['faults']['n']}"),
        line("Skor üreten hatalı vakalarda doğruluk", frac(s["scored_faults"]["plain_accuracy"]), lambda x: frac(x["scored_faults"]["agent_decision_accuracy"]) + " — modelin kararı"),
        line("İnsana giden vaka", f"0/{s['human']['n']}", lambda x: f"{x['human']['agent']}/{x['human']['n']}"),
        line("Vaka başına süre (ortanca)", sec(s["time_ms"]["plain_median"]), lambda x: sec(x["time_ms"]["agent_median"])),
        "", "## Hata enjeksiyonu: hangi ajan neyi yakaladı", "",
        ("| Hata türü | Düz hat | R1: yakalanan | R1b: yakalanan | İlk yakalayan rol (R1b) | Nasıl (R1b) |" if o else
         "| Hata türü | Düz hat | Yakalanan | İlk yakalayan rol | Nasıl |"),
        "|---|---|---|---|---|---|" if o else "|---|---|---|---|---|",
    ]
    for fault in FAULTS:
        f = faults["per_fault"][fault]
        plain = (f"{f['plain_crashed']}/{f['n']} çöktü" if f["plain_crashed"] else f"{f['plain_silent']}/{f['n']} uyarısız karar")
        who = ", ".join(f"{ROLE_TR.get(r, r)} ({n})" for r, n in f["catchers"].items()) or "—"
        how = "; ".join(f"{k} ({v})" for k, v in f["how"].items())
        if o:
            lines.append(f"| {FAULT_TR[fault]} | {plain} | {o['faults']['per_fault'][fault]['agent_caught']}/{f['n']} | **{f['agent_caught']}/{f['n']}** | {who} | {how} |")
        else:
            lines.append(f"| {FAULT_TR[fault]} | {plain} | {f['agent_caught']}/{f['n']} | {who} | {how} |")
    missed = [m for f in faults["per_fault"].values() for m in f["missed"]]
    lines += ["", f"Yakalanmayan vakalar ({main['rule']}): {', '.join(missed) if missed else 'yok'}.", ""]
    lines += interpretation(s, o)
    lines += ["", f"## Rol etkinliği (DEC-019 §4, {main['rule']} koşusu)", "",
              "| Rol | Adım | Durdurdu | Uyarı | İnsana yönlendirdi | Yetersiz kanıt |", "|---|---|---|---|---|---|"]
    for role, a in s["roles"].items():
        lines.append(f"| {role} | {a.get('steps', 0)} | {a.get('stopped', 0)} | {a.get('flagged', 0)} | {a.get('routed_human', 0)} | {a.get('insufficient', 0)} |")
    MD.parent.mkdir(parents=True, exist_ok=True)
    MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def interpretation(s: dict, o: dict | None) -> list[str]:
    clean, f = s["clean"], s["faults"]
    same = clean["plain_accuracy"]["rate"] == clean["agent_decision_accuracy"]["rate"]
    out = ["## Yorum", ""]
    if same:
        out.append("- **Doğruluk farkı yok:** iki kol aynı modeli ve aynı eşiği kullanır; temiz vakalarda modelin kararı birebir aynıdır. "
                   "Ön kayıttaki kurala göre ajanların katkısı **doğruluk olarak değil, denetlenebilirlik ve güvenlik olarak** yazılır.")
    else:
        out.append("- Temiz vakalarda modelin kararı iki kolda farklı çıktı; ayrıntı satır tablosunda.")
    out.append(f"- **Güvenlik:** düz hat {f['n']} hatalı vakanın {f['plain_silent']}'inde uyarısız karar verdi, {f['plain_crashed']}'inde çöktü. "
               f"Ajan zinciri {f['agent_caught']}'ini yakaladı ({f['agent_stopped']}'ini hata koduyla kontrollü durdurarak); {f['agent_silent_auto']} hatalı vaka uyarısız otomatik karar aldı.")
    if o:
        out.append(f"- **R1b'nin katkısı:** R1'de {o['faults']['agent_caught']}/{f['n']} hatalı vaka yakalanıyordu; kalite uyarısı ve yakın tekrar da insana gidince "
                   f"{f['agent_caught']}/{f['n']}. Temiz vakalarda otomatik karar {o['clean']['agent_auto']} → {clean['agent_auto']}/{clean['n']}.")
    rest = [k for k, v in f["per_fault"].items() if v["missed"]]
    if rest:
        out.append("- **Kalan açık:** " + ", ".join(FAULT_TR[k].lower() for k in rest)
                   + " türlerinde yakalanmayan vakalar var: bu görüntülerde kalite ölçüsü uyarı eşiğine ulaşmadı ya da yakın tekrar ölçüsü o üründe güvenilir değil (denetim yapılmıyor). "
                   "Eşikler bu ölçüme bakılarak değiştirilmedi; tezde sınırlılık olarak yazılır.")
    if o:
        out.append("- Süre karşılaştırması R1b koşusuyladır; R1 koşusu sırasında makinede başka işler (arayüz testleri) çalıştığı için onun süresi şişkindir.")
    out.append(f"- **Bedel:** vaka başına ortanca süre {sec(s['time_ms']['plain_median'])} → {sec(s['time_ms']['agent_median'])}; "
               f"temiz vakaların {clean['agent_human']}/{clean['n']}'i insana gitti. Düz hatta insan hiç çağrılmaz, ama hatalı girdiler de görülmez.")
    return out


def use_rule_r1() -> None:
    """Önceki kural R1'i (DEC-018) bugünkü kodla birebir yeniden üretir: kalite uyarısı ve yakın
    tekrar yönlendirme nedeni sayılmaz (R1b'nin eklediği iki madde kapalı)."""
    from adapt_vision.agents import router

    original = router.triage

    def r1(analysis, classic, verdict, flags, enabled=True, duplicate=False):
        out = original(analysis, classic, verdict, [f for f in flags if f == "blur_warning"], enabled, False)
        return {**out, "rule": "DEC-018 R1: 0,85–1,15 bandı veya model çelişkisi → insan"}

    router.triage = r1


def main() -> None:
    state = json.loads(OUT.read_text(encoding="utf-8")) if OUT.is_file() else {}
    if "runs" not in state:
        state = {"runs": {}}
    if "--render" in sys.argv:
        for run in state["runs"].values():
            run["summary"] = summarize(run)
        write_json_atomic(state, OUT)
        render(state)
        return
    rule = sys.argv[sys.argv.index("--rule") + 1] if "--rule" in sys.argv else "R1b"
    if rule not in ("R1", "R1b"):
        raise SystemExit("--rule R1 | R1b")
    settings = get_settings()
    if not settings.database_url.rstrip("/").endswith("/adapt_ablation"):
        raise SystemExit("Bu betik yalnız adapt_ablation veri tabanıyla çalışır (ADAPT_DATABASE_URL).")
    from adapt_vision.agents.case_tools import RealCaseTools
    from adapt_vision.execution.worker import analyzer_paths

    if rule == "R1":
        use_rule_r1()
    tools = RealCaseTools(analyzer_paths(settings))
    if not tools.patchcore:
        raise SystemExit("Etkin model PatchCore değil.")
    for category in CATEGORIES:  # bankalar önceden hazır (süreye girmesin)
        tools.bank(category, lambda *_: None)
    cases = build_cases(tools)
    print(f"{rule}: {len(cases)} vaka hazırlandı.", flush=True)
    agent = agent_arm(tools, cases)  # kayıt → kayıttan sonra bozma → zincir
    plain_cold = plain_arm(tools, cases)  # aynı (bozulmuş) dosyalar
    plain_warm = plain_arm(tools, cases)  # önbellek ısınmış: süre karşılaştırması bununla
    run = {"measured_at": datetime.now(UTC).isoformat(timespec="seconds"), "seed": SEED,
           "decision": "DEC-019", "model": "v3.2", "rule": rule,
           "cases": [{**c, "file": c["file"].relative_to(ROOT).as_posix()} for c in cases],
           "agent": agent, "plain_cold": plain_cold, "plain_warm": plain_warm}
    run["summary"] = summarize(run)
    state["runs"][rule] = run
    write_json_atomic(state, OUT)
    render(state)
    print(json.dumps({k: v for k, v in run["summary"].items() if k not in ("rows", "roles")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
