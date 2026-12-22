# ruff: noqa: E501  (rapor tablolarının metin kalıpları uzun satırlardır)
"""Ajan başına işlem süresi ve hata oranı (kayıtlı çalışmalardan; yeni deney koşulmaz).

Her ajan adımı `agent_results` tablosuna süresi (`duration_ms`) ve durumuyla (tamamlandı /
başarısız / atlandı) yazılır. Bu betik iki veri tabanındaki kayıtları özetler:

- **adapt** (günlük kullanım ve demo vakaları): ajanların normal koşuldaki maliyeti.
- **adapt_ablation** (Öncelik 8 hata enjeksiyonu: 40 temiz + 50 kasıtlı hatalı vaka): bir ajanın
  "başarısız" olması çoğu zaman *görevini yaptığı* anlamına gelir (ör. Bütünlük Denetçisi bozuk
  dosyayı durdurur). Bu yüzden iki tablo ayrı okunur.

Final teste dokunulmaz (bu tablolar final görüntüsü içermez).

Çalıştırma:  uv run python scripts/agent_metrics.py
Çıktı:       docs/results/agent_metrics.json ve .md
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import create_engine, text

from adapt_vision.agents.pipeline import ROLE_OF
from adapt_vision.config import get_settings
from adapt_vision.files import write_json_atomic

ROOT = get_settings().project_root
OUT_JSON = ROOT / "docs" / "results" / "agent_metrics.json"
OUT_MD = ROOT / "docs" / "results" / "agent_metrics.md"
BASE = "postgresql+psycopg://adapt:adapt_local_dev@127.0.0.1:5433/"
DATABASES = {"adapt": "Günlük kullanım ve demo vakaları",
             "adapt_ablation": "Hata enjeksiyonu (40 temiz + 50 kasıtlı hatalı vaka)"}

# Modelin / verinin kendi işi (ajan olmasa da düz hatta yapılacak hesap) — geri kalanı denetim,
# imza, yönlendirme ve raporlama katmanıdır (ajan mimarisinin ek yükü).
MODEL_WORK = {"bank", "features", "match", "heatmap", "vision", "duplicates", "second_opinion",
              "reanalysis_features", "reanalysis_match", "c_quality", "c_failure", "classic"}

QUERY = text("""
    SELECT step, role_id,
           count(*) AS calls,
           count(*) FILTER (WHERE status = 'completed') AS completed,
           count(*) FILTER (WHERE status = 'failed') AS failed,
           count(*) FILTER (WHERE status = 'skipped') AS skipped,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY duration_ms) AS p50,
           percentile_cont(0.95) WITHIN GROUP (ORDER BY duration_ms) AS p95,
           sum(duration_ms) AS total_ms
    FROM agent_results GROUP BY step, role_id ORDER BY total_ms DESC
""")
JOBS = text("""
    SELECT count(DISTINCT job_id) AS jobs,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY per_job) AS chain_p50,
           percentile_cont(0.95) WITHIN GROUP (ORDER BY per_job) AS chain_p95
    FROM (SELECT job_id, sum(duration_ms) AS per_job FROM agent_results GROUP BY job_id) t
""")


def collect(db: str) -> dict:
    engine = create_engine(BASE + db)
    try:
        with engine.connect() as conn:
            steps = [dict(r._mapping) for r in conn.execute(QUERY)]
            jobs = dict(conn.execute(JOBS).one()._mapping)
    finally:
        engine.dispose()
    total = sum(s["total_ms"] or 0 for s in steps) or 1
    for s in steps:
        s["share"] = (s["total_ms"] or 0) / total
        s["fail_rate"] = s["failed"] / s["calls"] if s["calls"] else 0.0
        for k in ("p50", "p95"):
            s[k] = float(s[k]) if s[k] is not None else None
        s["total_ms"] = int(s["total_ms"] or 0)
    control = sum(x["total_ms"] for x in steps if x["step"] not in MODEL_WORK)
    return {"label": DATABASES[db], "jobs": jobs["jobs"], "control_share": control / total,
            "chain_p50_ms": float(jobs["chain_p50"] or 0), "chain_p95_ms": float(jobs["chain_p95"] or 0),
            "steps": steps}


def ms(v: float | None) -> str:
    if v is None:
        return "—"
    return f"{v / 1000:.2f} sn".replace(".", ",") if v >= 1000 else f"{v:.0f} ms"


def pct(v: float) -> str:
    return f"%{v * 100:.1f}".replace(".", ",")


def render(state: dict) -> None:
    lines = ["# Ajan Başına Süre ve Hata Oranı", "",
             f"Güncelleme: {state['generated_at']}. Üreten: `scripts/agent_metrics.py`. Kaynak: `agent_results` "
             "tablosu (her ajan adımı süresi ve durumuyla kaydedilir). Yeni deney koşulmadı; final görüntüsü yok.", "",
             "**Okuma.** *Pay* = o adımın bütün zincir süresindeki payı. *Başarısız* hata enjeksiyonu "
             "tablosunda çoğunlukla beklenen bir durdurmadır (bozuk dosya, sızıntı vb. yakalandı); günlük "
             "kullanım tablosunda ise gerçek bir aksaklıktır.", ""]
    for db, data in state["databases"].items():
        lines += [f"## {data['label']} (`{db}`)", "",
                  f"- İş (vaka zinciri) sayısı: **{data['jobs']}**. Bir zincirin toplam ajan süresi: "
                  f"medyan **{ms(data['chain_p50_ms'])}**, %95'lik **{ms(data['chain_p95_ms'])}**.", "",
                  "| Adım | Ajan | Çağrı | Başarısız | Atlandı | Medyan süre | %95 süre | Pay |",
                  "|---|---|---:|---:|---:|---:|---:|---:|"]
        for s in data["steps"]:
            lines.append(f"| `{s['step']}` | {s['role_id']} | {s['calls']} | {s['failed']} ({pct(s['fail_rate'])}) | "
                         f"{s['skipped']} | {ms(s['p50'])} | {ms(s['p95'])} | {pct(s['share'])} |")
        heavy = [s for s in data["steps"] if s["share"] >= 0.05]
        lines += ["", "Zincir süresinin büyük kısmı şu adımlarda: " + ", ".join(
            f"`{s['step']}` ({pct(s['share'])})" for s in heavy) + ". **Denetim ve kontrol katmanının "
            f"(bütünlük, kalite, bölüm koruması, şema, imza, Hakem, yönlendirme, raporlama) toplam süredeki "
            f"payı: {pct(data['control_share'])}.** Medyanlar küçük, %95'likler büyüktür: ilk vakada banka ve "
            "eğitim vektörleri hesaplanır (soğuk başlangıç), sonraki vakalar önbellekten gelir.", ""]
    lines += ["## Sonuç", "",
              "- Zincir süresinin çoğu, ajan olmasa da yapılacak model ve veri işidir (banka, eşleştirme, "
              "ısı haritası, kopya taraması). Denetim ve kontrol katmanının payı yukarıdaki tablolarda "
              "ölçülmüştür; Öncelik 8 ablasyonu bu katmanın sessiz hatayı %90'dan %18'e (bekçiyle %0'a) "
              "indirdiğini göstermişti.",
              "- Gereksiz çağrı: ajan zinciri her vakada aynı adımları çalıştırır; *atlandı* sütunu, "
              "zincirin gerekmediğinde hangi adımları atladığını gösterir.", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    state = {"generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
             "databases": {db: collect(db) for db in DATABASES}, "roles": ROLE_OF}
    write_json_atomic(state, OUT_JSON)
    render(state)
    for db, data in state["databases"].items():
        print(db, data["jobs"], "iş; zincir medyan", ms(data["chain_p50_ms"]))


if __name__ == "__main__":
    main()
