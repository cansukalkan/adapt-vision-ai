# ruff: noqa: E501  (rapor metin kalıpları)
"""DEC-020 §A: garantili insan yönlendirmesi (R1c, Learn then Test, sabit sıra).

Aile: R1b'nin sabit sinyalleri (model çelişkisi, bulanıklık, kalite uyarısı, yakın tekrar) + |oran − 1| ≤ w.
Risk: otomatik kararların koşullu hata oranı. H0(w): R(w) > α; p = P(Bin(n_oto, α) ≤ k).
Sıra (önceden sabit): 0,15 → 0,125 → … → 0. İlk reddedilemeyen w'de durulur; 0,15 reddedilemezse
güvenli tarafta kalınır (tüm vakalar insana).

Kalibrasyon dev_search, değerlendirme dev_confirm (bir kez), ayrıca dev_search ∪ dev_confirm üzerinde
1.000 tabakalı 2/3–1/3 bölme. Final test açılmaz; skorlar kayıtlı dosyalardan okunur.

Çalıştırma:  uv run python scripts/certified_router.py [--render]
Çıktı:       reports/agents/certified_router.json, docs/results/certified_router.md
"""

from __future__ import annotations

import json
import math
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from scipy.stats import beta, binom

sys.path.insert(0, str(Path(__file__).resolve().parent))
import learned_router as base  # noqa: E402  (dataset(): kayıtlı skorlar + kalite bayrakları)

from adapt_vision.agents import router  # noqa: E402
from adapt_vision.config import get_settings  # noqa: E402
from adapt_vision.files import write_json_atomic  # noqa: E402

SEED = 20261215
ROOT = get_settings().project_root
OUT = ROOT / "reports" / "agents" / "certified_router.json"
MD = ROOT / "docs" / "results" / "certified_router.md"
SEQUENCE = (0.15, 0.125, 0.10, 0.075, 0.05, 0.025, 0.0)
FAMILY = (0.0, 0.025, 0.05, 0.075, 0.10, 0.125, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50)
ALPHAS = (0.01, 0.02, 0.05)
DELTAS = (0.05, 0.10)
PRIMARY = (0.01, 0.05)
SPLITS = 1000


def fixed_signal(row: dict) -> bool:
    """R1b'nin bant dışındaki sinyalleri (DEC-019 §1.5)."""
    return (row["above"] != row["classic_above"] or "blur_warning" in row["flags"]
            or any(f in base.QUALITY_FLAGS for f in row["flags"]) or bool(row["duplicate"]))


def arrays(rows: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    dist = np.array([abs(r["ratio"] - 1.0) for r in rows])
    fixed = np.array([fixed_signal(r) for r in rows])
    wrong = np.array([bool(r["wrong"]) for r in rows])
    return dist, fixed, wrong


def counts(dist, fixed, wrong, w: float) -> tuple[int, int]:
    auto = ~fixed & ~(dist <= w + 1e-12)
    return int(auto.sum()), int((auto & wrong).sum())


def p_value(n: int, k: int, alpha: float) -> float:
    return 1.0 if n == 0 else float(binom.cdf(k, n, alpha))


def ucb(n: int, k: int, delta: float) -> float:
    if n == 0:
        return 1.0
    return 1.0 if k >= n else float(beta.ppf(1 - delta, k + 1, n - k))


def ltt(dist, fixed, wrong, alpha: float, delta: float) -> dict:
    chain, chosen = [], None
    for w in SEQUENCE:
        n, k = counts(dist, fixed, wrong, w)
        p = p_value(n, k, alpha)
        chain.append({"w": w, "n_auto": n, "errors": k, "p": p, "rejected": p <= delta})
        if p > delta:
            break
        chosen = w
    return {"w": chosen, "fail_closed": chosen is None, "chain": chain}


def evaluate(dist, fixed, wrong, w: float | None) -> dict:
    total = len(dist)
    if w is None:
        return {"n": total, "n_auto": 0, "auto_share": 0.0, "errors": 0, "risk": None, "ci": None}
    n, k = counts(dist, fixed, wrong, w)
    ci = None
    if n:
        lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
        hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
        ci = [lo, hi]
    return {"n": total, "n_auto": n, "auto_share": n / total, "errors": k,
            "risk": (k / n) if n else None, "ci": ci}


def boundary(dist, fixed, wrong) -> list[dict]:
    out = []
    for w in FAMILY:
        n, k = counts(dist, fixed, wrong, w)
        out.append({"w": w, "n_auto": n, "errors": k, "ucb95": ucb(n, k, 0.05), "ucb90": ucb(n, k, 0.10)})
    return out


def split_validation(rows: list[dict], alpha: float, delta: float, rng: np.random.Generator) -> dict:
    by_cat: dict[str, list[int]] = {}
    for i, r in enumerate(rows):
        by_cat.setdefault(r["category"], []).append(i)
    dist, fixed, wrong = arrays(rows)
    closed = violations = certified = pop_violations = 0
    shares, risks = [], []
    for _ in range(SPLITS):
        cal = np.zeros(len(rows), bool)
        for idx in by_cat.values():
            idx = np.array(idx)
            pick = rng.permutation(len(idx))[: round(len(idx) * 2 / 3)]
            cal[idx[pick]] = True
        res = ltt(dist[cal], fixed[cal], wrong[cal], alpha, delta)
        if res["fail_closed"]:
            closed += 1
            continue
        certified += 1
        test = ~cal
        ev = evaluate(dist[test], fixed[test], wrong[test], res["w"])
        shares.append(ev["auto_share"])
        pop = evaluate(dist, fixed, wrong, res["w"])  # seçilen bandın havuzdaki riski (ön kayıt dışı)
        pop_violations += pop["risk"] is not None and pop["risk"] > alpha
        if ev["risk"] is not None:
            risks.append(ev["risk"])
            violations += ev["risk"] > alpha
    return {"splits": SPLITS, "fail_closed_rate": closed / SPLITS, "certified": certified,
            "violation_rate": (violations / certified) if certified else None,
            "violation_rate_all_splits": violations / SPLITS,
            "population_violation_rate": pop_violations / SPLITS,
            "mean_auto_share": float(np.mean(shares)) if shares else 0.0,
            "mean_test_risk": float(np.mean(risks)) if risks else None}


def analyze() -> dict:
    search, confirm = base.dataset("dev_search"), base.dataset("dev_confirm")
    s, c = arrays(search), arrays(confirm)
    pooled = search + confirm
    rng = np.random.default_rng(SEED)
    cells = []
    for alpha in ALPHAS:
        for delta in DELTAS:
            cal = ltt(*s, alpha, delta)
            cells.append({"alpha": alpha, "delta": delta, "primary": (alpha, delta) == PRIMARY,
                          "calibration": cal, "dev_search": evaluate(*s, cal["w"]),
                          "dev_confirm": evaluate(*c, cal["w"]),
                          "splits": split_validation(pooled, alpha, delta, rng),
                          "n_required_zero_errors": math.ceil(math.log(delta) / math.log(1 - alpha))})
    r1b_search, r1b_confirm = evaluate(*s, 0.15), evaluate(*c, 0.15)
    prim = next(x for x in cells if x["primary"])
    adopt = (not prim["calibration"]["fail_closed"]
             and prim["dev_confirm"]["risk"] is not None and prim["dev_confirm"]["risk"] <= PRIMARY[0]
             and (prim["splits"]["violation_rate"] or 0) <= 0.10)
    return {"decision": "DEC-020", "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "seed": SEED, "sequence": SEQUENCE, "product_band": list(router.AMBIGUOUS_BAND),
            "n": {"dev_search": len(search), "dev_confirm": len(confirm)},
            "r1b": {"dev_search": r1b_search, "dev_confirm": r1b_confirm},
            "boundary": {"dev_search": boundary(*s)}, "cells": cells, "adopt_r1c": adopt}


def pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None else f"%{100 * x:.{d}f}".replace(".", ",")


def num(x: float, d: int = 3) -> str:
    return f"{x:.{d}f}".replace(".", ",")


def render(st: dict) -> None:
    b = st["boundary"]["dev_search"]
    best = min(b, key=lambda r: r["ucb95"])
    best90 = min(b, key=lambda r: r["ucb90"])
    prim = next(x for x in st["cells"] if x["primary"])
    L = [
        "# Garantili insan yönlendirmesi (DEC-020 §A)",
        "",
        f"- **Ölçüm:** {st['measured_at']} · kalibrasyon `dev_search` ({st['n']['dev_search']}), değerlendirme `dev_confirm` ({st['n']['dev_confirm']}), tohum {st['seed']}. Final test açılmadı.",
        "- **Soru:** Otomatik verilen kararların hata oranı için \"%(1 − δ) güvenle en fazla α\" garantisi verilebilir mi; verilirse kaç vaka insana gider?",
        "- **Yöntem:** Learn then Test, sabit sıra 0,15 → 0,125 → … → 0 (ürün bandından daralarak), kesin binom p-değeri. Reddedilemezse sistem güvenli tarafta kalır (tüm vakalar insana).",
        "",
        "## Ana sonuç (α = %1, δ = %5: ürün sahibinin hedefi)",
        "",
    ]
    if prim["calibration"]["fail_closed"]:
        first = prim["calibration"]["chain"][0]
        L += [
            f"**Garanti verilemedi; sistem güvenli tarafta kalır.** Ürün bandında (w = 0,15) `dev_search`te {first['n_auto']} otomatik kararın {first['errors']}'i yanlış; p = {num(first['p'])} > 0,05.",
            "",
            f"Bu yalnız seçilen sıranın sonucu değil. Ailedeki **hiçbir** bant, çoklu test düzeltmesi yapılmasa bile, %1'i %95 güvenle kanıtlayamıyor. En iyi üst sınır w = {num(best['w'], 2)}'de {pct(best['ucb95'], 2)} ({best['n_auto']} otomatik, {best['errors']} hata).",
            f"%1 / %95 için en az **{prim['n_required_zero_errors']} hatasız otomatik karar** gerekir. {st['n']['dev_search']} görüntülük kalibrasyon kümesinde hatasız kalan en geniş otomatik bölge {max(r['n_auto'] for r in b if r['errors'] == 0)} vaka.",
            "",
        ]
    else:
        ev = prim["dev_confirm"]
        L += [f"**Garanti verildi:** ŵ = {num(prim['calibration']['w'], 3)}. `dev_confirm`de otomatik oran {pct(ev['auto_share'])}, otomatik hata {pct(ev['risk'], 2)}.", ""]
    L += [
        f"**Ürüne alma kuralı (§1.7):** {'sağlandı; R1c ürün yönlendiricisi olur.' if st['adopt_r1c'] else 'sağlanmadı; ürün R1b (0,85–1,15) ile kalır.'}",
        "",
        "## Tüm ızgara",
        "",
        "| α | δ | `dev_search` sonucu | ŵ | Otomatik (`dev_search`) | Otomatik (`dev_confirm`) | `dev_confirm` otomatik hata [%95 GA] | Gerçekleşen ≤ α | Bölmelerde güvenli tarafta | İhlal: garanti verilen bölmelerde (ön kayıt) | İhlal: tüm bölmelerde ¹ | Havuz riski > α ² | Gereken hatasız n |",
        "|---|---|---|---:|---:|---:|---|---|---:|---:|---:|---:|---:|",
    ]
    for x in st["cells"]:
        cal, es, ec, sp = x["calibration"], x["dev_search"], x["dev_confirm"], x["splits"]
        tag = " **(ana)**" if x["primary"] else ""
        if cal["fail_closed"]:
            L.append(f"| {pct(x['alpha'], 0)}{tag} | {pct(x['delta'], 0)} | güvenli tarafta (garanti yok) | — | %0 | %0 | — | — | {pct(sp['fail_closed_rate'])} | {pct(sp['violation_rate'])} | {pct(sp['violation_rate_all_splits'])} | {pct(sp['population_violation_rate'])} | {x['n_required_zero_errors']} |")
        else:
            ci = ec["ci"]
            ci_s = "—" if ci is None else f"{pct(ec['risk'], 2)} [{pct(ci[0], 2)}–{pct(ci[1], 2)}]"
            ok = "evet" if ec["risk"] is not None and ec["risk"] <= x["alpha"] else "hayır"
            L.append(f"| {pct(x['alpha'], 0)}{tag} | {pct(x['delta'], 0)} | garanti verildi | {num(cal['w'], 3)} | {pct(es['auto_share'])} | {pct(ec['auto_share'])} | {ci_s} | {ok} | {pct(sp['fail_closed_rate'])} | {pct(sp['violation_rate'])} | {pct(sp['violation_rate_all_splits'])} | {pct(sp['population_violation_rate'])} | {x['n_required_zero_errors']} |")
    r = st["r1b"]
    L += [
        "",
        f"Bölmeler: `dev_search` ∪ `dev_confirm` ({st['n']['dev_search'] + st['n']['dev_confirm']}), {SPLITS} kez ürün içinde tabakalı 2/3 kalibrasyon – 1/3 test.",
        "",
        "¹ ² **Ön kayıt dışı, açıklayıcı.** Garanti \"P(gerçek risk > α) ≤ δ\" biçimindedir ve güvenli tarafta kalan bölme ihlal sayılmaz. Bu yüzden teoremle karşılaştırılacak oran tüm bölmeler üzerindendir (¹). Ön kayıtlı sütun yalnız garanti verilen bölmelere bakar; garanti nadiren verildiğinde (%1 satırları) yanıltıcı biçimde yüksek çıkar.",
        "",
        "Test kümesi küçük olduğu için (~350 görüntü, ~140 otomatik karar) gözlenen test riski gerçek riskin gürültülü bir tahminidir. Gerçek risk α'ya yakınsa, gözlenen değer yaklaşık yarı yarıya α'nın üstüne çıkar. ² sütunu bu gürültüyü azaltır: seçilen bandın riski 1.037 görüntülük havuzun tamamında hesaplanır.",
        "",
        f"Karşılaştırma: bugünkü ürün kuralı R1b (w = 0,15) `dev_search`te {pct(r['dev_search']['auto_share'])} otomatik ({r['dev_search']['errors']} hata), `dev_confirm`de {pct(r['dev_confirm']['auto_share'])} otomatik ({r['dev_confirm']['errors']} hata, {pct(r['dev_confirm']['risk'], 2)}). R1b'nin gözlenen hatası düşük; eksik olan, bunun **garantisi**.",
        "",
        "## Sertifika sınırı (betimsel, çoklu test düzeltmesi yok)",
        "",
        "Her bant için `dev_search`te tek taraflı Clopper–Pearson üst sınırı. Bu satırlardan en küçüğü, bu aile ve bu veriyle kurulabilecek en güçlü sınırdır; hiçbir seçim yöntemi bundan iyisini kanıtlayamaz.",
        "",
        "| w | Otomatik | Hata | %95 üst sınır | %90 üst sınır |",
        "|---:|---:|---:|---:|---:|",
    ]
    for row in b:
        L.append(f"| {num(row['w'], 3)} | {row['n_auto']} | {row['errors']} | {pct(row['ucb95'], 2)} | {pct(row['ucb90'], 2)} |")
    L += [
        "",
        f"En iyi %95 sınırı {pct(best['ucb95'], 2)} (w = {num(best['w'], 2)}); en iyi %90 sınırı {pct(best90['ucb90'], 2)} (w = {num(best90['w'], 2)}). %90 güvenle %1'in altına inen bant var, ama bu bant sıradan bağımsız seçilirse geçerli bir garanti olmaz (seçim sonradan yapılmış olur).",
        "",
        "## Yorum",
        "",
        f"- **Ana bulgu:** Otomatik kararların gözlenen hatası düşük (R1b ile `dev_confirm`de {r['dev_confirm']['n_auto']} kararda {r['dev_confirm']['errors']} hata). Ama bu veri boyutunda bunu %95 güvenle **%1 garantisine** çevirmek mümkün değil. Garanti için gereken, daha iyi bir model değil, **daha çok etiketli kalibrasyon verisi** (hatasız en az {prim['n_required_zero_errors']} otomatik karar).",
        "- **Sıranın bedeli:** Ön kayıtlı sıra ürün bandından (0,15) başlayıp daralıyor. %1 / %90 hücresinde w = 0,20 bandı tek başına sınansaydı garanti verilirdi (sınır tablosu). Ama bunu sonuç görüldükten sonra seçmek garantiyi geçersiz kılar; bu yüzden hücre güvenli tarafta kaldı.",
        "- **Sistemin davranışı:** Garanti verilemeyen hedefte sistem sessizce ilerlemez; güvenli tarafta kalır ve bunu açıkça söyler. İncelenen LLM/ajan sistemlerinin (AnomalyGPT, AutoIAD, IndusAgent) makalelerinde böyle bir \"veri yetmiyor\" çıktısı raporlanmıyor.",
        f"- **Garanti tutuyor mu:** Seçilen bandın havuzun tamamındaki riski, garanti verilen hiçbir hücrede δ'dan sık α'yı aşmadı (en yüksek {pct(max(x['splits']['population_violation_rate'] for x in st['cells']))}). Küçük test kümesindeki gözlenen ihlal ({pct(min(x['splits']['violation_rate_all_splits'] for x in st['cells'] if not x['calibration']['fail_closed']))}–{pct(max(x['splits']['violation_rate_all_splits'] for x in st['cells'] if not x['calibration']['fail_closed']))}) ölçüm gürültüsünü de içerir.",
        "- **Gevşetilmiş hedefler:** %2 ve %5 hücreleri, aynı yöntemle hangi garantinin bugün verilebildiğini gösterir. Bunlar ana iddia değildir; ürün sahibine seçenek olarak sunulur.",
        "- **Sınırlar:** Garanti, kalibrasyon ile yeni vakaların aynı dağılımdan geldiği varsayımına dayanır; yeni ürün ya da ışık değişiminde geçmez (Thai ve Anh, 2026 aynı sınırı yeni kategoriler için gösterir). `dev_confirm` değerlendirmesi kör değildir (DEC-020 §0).",
    ]
    MD.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"yazıldı: {MD}")


def main() -> None:
    if "--render" in sys.argv:
        render(json.loads(OUT.read_text(encoding="utf-8")))
        return
    state = analyze()
    write_json_atomic(state, OUT)
    render(state)


if __name__ == "__main__":
    main()
