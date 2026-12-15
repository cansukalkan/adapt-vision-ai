# ruff: noqa: E501  (rapor metin kalıpları)
"""DEC-021 §B: Kendini Kanıtlayan Sistem — laboratuvar başlangıcı, simülasyon, geçerlilik.

1. Laboratuvar kanıtı: dağıtımdaki yönlendiricinin (A.4 sağlanmadıysa R1b) ``dev_confirm``deki
   otomatik kararları, tohumlu sırayla (20261215) → ``configs/certification/lab_evidence.json``.
2. Simülasyon: ``dev_search`` ∪ ``dev_confirm`` otomatik kararlarından iadeli örneklemeyle
   1.000 akış; garantiye ulaşan pay ve gereken ortanca denetim sayısı.
3. Geçerlilik: hata oranı tam α olan yapay akışlarda (1.000 × 5.000) yanlış garanti oranı ≤ δ mı?

Final test açılmaz.

Çalıştırma:  uv run python scripts/certification_lab.py
Çıktı:       configs/certification/lab_evidence.json, reports/agents/certification_lab.json,
             docs/results/self_certification.md
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import UTC, datetime

import numpy as np

from adapt_vision.agents import certification as cert
from adapt_vision.config import get_settings
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
GUARD = ROOT / "reports" / "agents" / "image_guard.json"
GUARD_CONFIG = ROOT / "configs" / "models" / "image_guard.json"
LAB = ROOT / cert.LAB_EVIDENCE
OUT = ROOT / "reports" / "agents" / "certification_lab.json"
MD = ROOT / "docs" / "results" / "self_certification.md"
SEED = 20261215
STREAMS, HORIZON = 1000, 5000


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def auto_outcomes(lr, partition: str, rule: str, flagged: set[str] = frozenset()) -> list[dict]:
    """Dağıtımdaki yönlendiricinin otomatik kararları. R1d = R1b ∨ Görüntü Bekçisi bayrağı."""
    rows = lr.dataset(partition)
    base = "R1b" if rule == "R1d" else rule
    return [{"path": r["path"], "category": r["category"], "error": int(r["wrong"])}
            for r in rows if not lr.rule_human(r, base)
            and not (rule == "R1d" and r["path"] in flagged)]


def first_hits(streams: np.ndarray, alpha: float, delta: float) -> np.ndarray:
    """Her akışta E ≥ 1/δ olduğu ilk adım (yoksa -1). streams: (akış, adım) 0/1."""
    lams = np.array([c / (1 - alpha) for c in cert.BETS])
    logw = np.cumsum(np.log1p(lams[None, None, :] * (alpha - streams[:, :, None])), axis=1)
    e = np.exp(logw).mean(axis=2)
    hit = e >= 1 / delta
    return np.where(hit.any(axis=1), hit.argmax(axis=1) + 1, -1)


def analyze() -> dict:
    lr = _load("learned_router")
    guard = json.loads(GUARD.read_text(encoding="utf-8")) if GUARD.is_file() else None
    config = json.loads(GUARD_CONFIG.read_text(encoding="utf-8")) if GUARD_CONFIG.is_file() else {}
    # Dağıtımdaki yönlendirici: A.4 kuralı ya da ürün sahibinin ayrı kararı (DEC-022)
    deployed = bool(guard and (guard["adoption"]["adopted"] or config.get("deployed")))
    rule = "R1d" if deployed else "R1b"
    flagged = (set(guard["dev_confirm"]["flagged_paths"]) | set(guard["dev_search_flagged_paths"])
               if deployed else set())
    lab = auto_outcomes(lr, "dev_confirm", rule, flagged)
    order = np.random.default_rng(SEED).permutation(len(lab))
    lab = [lab[i] for i in order]
    outcomes = [c["error"] for c in lab]
    p = cert.path(outcomes)
    needed = cert.needed_clean(outcomes)
    write_json_atomic({
        "decision": "DEC-021 §B.2", "rule": rule, "partition": "dev_confirm", "seed": SEED,
        "alpha": cert.ALPHA, "delta": cert.DELTA, "bets": list(cert.BETS),
        "n": len(outcomes), "errors": int(sum(outcomes)), "evidence": p["evidence"],
        "needed_clean_audits": needed, "outcomes": outcomes,
        "cases": [c["path"] for c in lab],
    }, LAB)

    rng = np.random.default_rng(SEED)
    pool = np.array([c["error"] for c in auto_outcomes(lr, "dev_search", rule, flagged)] + outcomes)
    boot = pool[rng.integers(len(pool), size=(STREAMS, HORIZON))]
    hits = first_hits(boot.astype(float), cert.ALPHA, cert.DELTA)
    reached = hits[hits > 0]
    # Laboratuvar başlangıcından sonra: aynı bootstrap akışları laboratuvar kanıtının üstüne eklenir
    lab_w = np.array(p["wealth"])
    lams = np.array([c / (1 - cert.ALPHA) for c in cert.BETS])
    logw = np.log(lab_w)[None, None, :] + np.cumsum(
        np.log1p(lams[None, None, :] * (cert.ALPHA - boot[:, :, None])), axis=1)
    e = np.exp(logw).mean(axis=2)
    hit_after = np.where((e >= 1 / cert.DELTA).any(axis=1), (e >= 1 / cert.DELTA).argmax(axis=1) + 1, -1)
    reached_after = hit_after[hit_after > 0]

    valid = rng.random((STREAMS, HORIZON)) < cert.ALPHA
    false_hits = first_hits(valid.astype(float), cert.ALPHA, cert.DELTA)
    false_rate = float((false_hits > 0).mean())
    return {
        "decision": "DEC-021 §B", "measured_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "rule": rule, "alpha": cert.ALPHA, "delta": cert.DELTA, "audit_rate": cert.AUDIT_RATE,
        "lab": {"n": len(outcomes), "errors": int(sum(outcomes)), "evidence": p["evidence"],
                "peak": p["peak"], "needed_clean_audits": needed},
        "simulation": {"pool": int(len(pool)), "pool_errors": int(pool.sum()),
                       "pool_error_rate": float(pool.mean()), "streams": STREAMS, "horizon": HORIZON,
                       "from_zero": {"reached_share": float((hits > 0).mean()),
                                     "median_audits": float(np.median(reached)) if len(reached) else None,
                                     "p90_audits": float(np.percentile(reached, 90)) if len(reached) else None},
                       "after_lab": {"reached_share": float((hit_after > 0).mean()),
                                     "median_audits": float(np.median(reached_after)) if len(reached_after) else None,
                                     "p90_audits": float(np.percentile(reached_after, 90)) if len(reached_after) else None}},
        "validity": {"true_rate": cert.ALPHA, "streams": STREAMS, "horizon": HORIZON,
                     "false_certification_rate": false_rate, "within_delta": false_rate <= cert.DELTA},
    }


def pct(x: float | None, d: int = 1) -> str:
    return "—" if x is None else f"%{100 * x:.{d}f}".replace(".", ",")


def num(x: float | None, d: int = 2) -> str:
    return "—" if x is None else f"{x:.{d}f}".replace(".", ",")


def render(st: dict) -> None:
    lab, sim, val = st["lab"], st["simulation"], st["validity"]
    z, a = sim["from_zero"], sim["after_lab"]
    days = lambda n: "—" if n is None else f"{int(round(n / st['audit_rate'])):,}".replace(",", ".")  # noqa: E731
    L = [
        "# Kendini Kanıtlayan Sistem (DEC-021 §B)", "",
        f"Ölçüm: {st['measured_at'][:10]}. Ön kayıt: [DEC-021](../decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md). Final test açılmadı.", "",
        "## Fikir", "",
        "%1 hata garantisi için eksik olan şey etiketli veri. Sistem bu veriyi kullanıldıkça kendisi toplar:", "",
        f"- Otomatik karar alan her vaka, vaka kimliğinin özetine göre **%{round(100 * st['audit_rate'])}** olasılıkla rastgele denetime seçilir.",
        "- İnsan denetimde \"Onayla\" derse karar doğru, \"Reddet\" derse yanlış sayılır.",
        "- Her sonuç, her an geçerli bir kanıt sayacını (e-süreci) günceller. Sayaç 1/δ = 20'yi geçtiği anda garanti verilir.",
        "- Sabit örneklemli testlerden farkı: kanıta **her gün bakmak** geçerliliği bozmaz.", "",
        f"Hedef: otomatik kararların hata oranı < %{num(100 * st['alpha'], 0)}, güven %{num(100 * (1 - st['delta']), 0)}. Yönlendirici: {st['rule']} "
        + ("(Görüntü Bekçisi üründe, DEC-022)." if st["rule"] == "R1d" else "(bekçi ürüne alınmadığı için)."), "",
        "## Laboratuvar başlangıcı (`dev_confirm`)", "",
        f"- {lab['n']} otomatik karar, {lab['errors']} hata (tohumlu sıra).",
        f"- Kanıt E = **{num(lab['evidence'])}** (garanti eşiği 20; en yüksek değer {num(lab['peak'])}).",
        f"- Garanti için **{lab['needed_clean_audits']} hatasız denetim** daha gerekli.",
        f"- Denetim oranı %{round(100 * st['audit_rate'])} olduğu için bu yaklaşık {days(lab['needed_clean_audits'])} otomatik karara karşılık gelir.", "",
        "Tek bir hata kanıtı çok düşürür: bahis payı c olan bileşen hatada (1 − c) ile çarpılır. Bu, garantinin dürüst tarafıdır; %1 hedefi gerçekten çok veri ister.", "",
        f"## Simülasyon ({sim['streams']} akış, {sim['horizon']} denetime kadar)", "",
        f"Havuz: `dev_search` ∪ `dev_confirm` otomatik kararları ({sim['pool']} karar, {sim['pool_errors']} hata, gözlenen hata %{num(100 * sim['pool_error_rate'])}). Akışlar havuzdan iadeli örneklenir.", "",
        "| Başlangıç | Garantiye ulaşan akış | Ortanca denetim | %90 akışta en çok |", "|---|---:|---:|---:|",
        f"| Sıfırdan | {pct(z['reached_share'])} | {num(z['median_audits'], 0)} | {num(z['p90_audits'], 0)} |",
        f"| Laboratuvar kanıtının üstüne | {pct(a['reached_share'])} | {num(a['median_audits'], 0)} | {num(a['p90_audits'], 0)} |", "",
        "Bu sayılar, gerçek hata oranının havuzdaki gibi olduğu varsayımına dayanır.",
        ("Laboratuvar kanıtı 1'in altında olduğu için (içindeki tek hata yüzünden) laboratuvar başlangıcı garantiyi hızlandırmıyor, biraz geciktiriyor. Ön kayıt gereği yine de kullanıldı; kart üretim kanıtını ayrıca da gösteriyor."
         if lab["evidence"] < 1 else "Laboratuvar başlangıcı garantiye giden yolu kısaltıyor."), "",
        "## Geçerlilik denetimi", "",
        f"Hata oranı tam %{num(100 * val['true_rate'], 0)} olan (yani garanti verilmemesi gereken) {val['streams']} yapay akışta, {val['horizon']} adım boyunca **yanlış garanti oranı {pct(val['false_certification_rate'])}**. "
        + ("δ = %5 sınırının altında; e-süreci teorinin söylediği gibi davranıyor." if val["within_delta"] else "δ = %5 sınırını AŞTI; uygulama hatası olabilir."), "",
        "## Ürün", "",
        "- Vaka zinciri, otomatik karar alan vakada denetim seçimini yönlendirici kaydına (`triage.audit`) yazar.",
        "- Vaka listesinde \"Rastgele denetim\" rozeti görünür.",
        "- `GET /api/certification`: hedef, laboratuvar ve üretim sayıları, kanıt E, garanti durumu, bekleyen denetim ve gereken hatasız denetim sayısı.",
        "- Muayene sayfasında garanti kartı bu sayıları sade dille gösterir.", "",
        "## Sınırlar", "",
        "- Denetime seçilen her vaka incelenmelidir. İnsan yalnız kolay vakaları incelerse kanıt yanlı olur; kart bekleyen denetimleri bu yüzden gösterir.",
        "- Laboratuvar ve üretim dağılımlarının aynı olduğu varsayılır. Kart, üretim denetimlerinin kanıtını ayrıca da gösterir.",
        "- Garanti otomatik kararların **ortalama** hata oranı içindir; tek tek vakalar için değildir.", "",
    ]
    MD.write_text("\n".join(L), encoding="utf-8", newline="\n")


def main() -> None:
    if "--render" not in sys.argv:
        write_json_atomic(analyze(), OUT)
    render(json.loads(OUT.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main()
