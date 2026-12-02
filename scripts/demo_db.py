"""Sunum için ayrı demo veri tabanı (`adapt_demo`). Asıl veri tabanı (`adapt`) hiç değişmez.

Komutlar:
    uv run python scripts/demo_db.py reset     # adapt_demo'yu asıl veri tabanından yeniden kopyalar
    uv run python scripts/demo_db.py prepare   # demo vakalarını açar, bağlantıları yazar

``reset`` (sunucu ve worker KAPALIYKEN; kopyalama, kaynağa bağlantı olmamasını ister):
  1. ``adapt_demo`` varsa silinir; ``adapt``'tan birebir kopyalanır (CREATE DATABASE ... TEMPLATE).
  2. Kopyadan yalnız **vakalar** ve onlara bağlı kayıtlar silinir: işler, ajan sonuçları, mesajlar,
     tahminler, insan kararları, vaka olayları. Deney kampanyaları, veri sağlığı, final
     kayıtları ve galeri görüntüleri kalır (Deneyler ve Proje sekmeleri dolu görünür).

``prepare`` (demo veri tabanıyla sunucu ve worker AÇIKKEN):
  Senaryodaki hazır vakaları açar, bitmelerini bekler ve bağlantıları ``demo/demo_links.md`` ile
  ``demo/demo_cases.json``'a yazar.

Sunucu ve worker'ı demo veri tabanıyla açmak (iki ayrı PowerShell penceresinde):
    $env:ADAPT_DATABASE_URL = "<asıl adres, sonu /adapt_demo>"; uv run adapt serve
    $env:ADAPT_DATABASE_URL = "<asıl adres, sonu /adapt_demo>"; uv run adapt worker
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path

import httpx
import psycopg

from adapt_vision.config import DEFAULT_DATABASE_URL

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DB, DEMO_DB = "adapt", "adapt_demo"
API = "http://127.0.0.1:8000"
# (anahtar, görüntü kimliği, başlık, senaryodaki yeri). Görüntü kimliği dosyanın SHA-256'sından
# türetilir; bu yüzden her iki veri tabanında da aynıdır.
CASES = [
    ("hakem", "ast_86ee9fac2a1ea560", "Hakem demosu: metal somun ters", "Sahne 5"),
    ("dogru_karar", "ast_48d54313cf26ac88", "Fermuar ayrik dis", "Sahne 2 (yedek)"),
    ("kalite", "ast_4254c0ea7fa5ae8d", "Karanlik fayans (kalite rotasi)", "Sahne 3"),
    ("sinira_yakin", "ast_e6a9665e625620c4", "Metal somun cizik (sinira yakin)", "Sahne 3"),
]
CLEANUP = [
    "DELETE FROM human_reviews",
    "DELETE FROM agent_messages WHERE case_id IS NOT NULL",
    "DELETE FROM agent_results WHERE case_id IS NOT NULL",
    "DELETE FROM predictions",
    "DELETE FROM jobs WHERE kind = 'case_pipeline'",
    "DELETE FROM events WHERE trace_id IN (SELECT id FROM cases)",
    "DELETE FROM cases",
    "DELETE FROM workers",
]


def _url(db: str) -> str:
    base = DEFAULT_DATABASE_URL.replace("postgresql+psycopg://", "postgresql://")
    return base.rsplit("/", 1)[0] + f"/{db}"


def demo_url() -> str:
    """Uygulamaya verilecek adres (ADAPT_DATABASE_URL)."""
    return DEFAULT_DATABASE_URL.rsplit("/", 1)[0] + f"/{DEMO_DB}"


def reset() -> None:
    with psycopg.connect(_url("postgres"), autocommit=True) as admin:
        busy = admin.execute("SELECT count(*) FROM pg_stat_activity WHERE datname = ANY(%s) "
                             "AND pid <> pg_backend_pid()", ([SOURCE_DB, DEMO_DB],)).fetchone()[0]
        if busy:
            raise SystemExit(f"{busy} açık bağlantı var: önce 'adapt serve' ve 'adapt worker'ı "
                             "kapatın (kopyalama kaynağa bağlantı olmamasını ister).")
        admin.execute(f'DROP DATABASE IF EXISTS "{DEMO_DB}"')
        admin.execute(f'CREATE DATABASE "{DEMO_DB}" TEMPLATE "{SOURCE_DB}"')
    with psycopg.connect(_url(DEMO_DB)) as demo:
        for statement in CLEANUP:
            demo.execute(statement)
        counts = {t: demo.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                  for t in ("cases", "campaigns", "assets", "health_runs", "final_runs", "events")}
    with psycopg.connect(_url(SOURCE_DB)) as source:
        kept = source.execute("SELECT count(*) FROM cases").fetchone()[0]
    print(f"'{DEMO_DB}' hazır: {counts}")
    print(f"Asıl veri tabanı '{SOURCE_DB}' değişmedi: {kept} vaka duruyor.")
    print(f"\nSunucu ve worker'ı demo veri tabanıyla açın:\n  $env:ADAPT_DATABASE_URL = "
          f"\"{demo_url()}\"")


def prepare() -> None:
    with httpx.Client(base_url=API, timeout=30) as http:
        assets = {a["id"] for a in http.get("/api/assets").json()}
        existing = http.get("/api/cases").json()
        if existing:
            print(f"Uyarı: demo veri tabanında zaten {len(existing)} vaka var "
                  "(temiz başlangıç için önce 'reset').")
        links = {}
        for key, asset_id, title, scene in CASES:
            if asset_id not in assets:
                raise SystemExit(f"Görüntü yok: {asset_id} ('uv run adapt db seed')")
            case = http.post("/api/cases", json={"asset_id": asset_id, "title": title,
                                                  "idempotency_key": f"demo-{uuid.uuid4()}"}).json()
            for _ in range(180):
                detail = http.get(f"/api/cases/{case['id']}").json()
                if detail["status"] in ("awaiting_review", "needs_evidence", "failed"):
                    break
                time.sleep(1)
            analysis = detail.get("analysis") or {}
            judge = detail.get("judge") or {}
            links[key] = {"case_id": case["id"], "title": title, "scene": scene,
                          "status": detail["status"], "route": (detail.get("route") or {})
                          .get("route"), "predicted_defect": analysis.get("predicted_defect"),
                          "judge_passed": judge.get("passed")}
            print(f"  {key:13} {case['id']} · {detail['status']} · rota "
                  f"{links[key]['route']} · Hakem {judge.get('passed')}")
    cases_file = ROOT / "demo" / "demo_cases.json"
    previous = (json.loads(cases_file.read_text(encoding="utf-8"))
                if cases_file.is_file() else {})
    cases_file.write_text(json.dumps(links, ensure_ascii=False, indent=1), encoding="utf-8")
    # Senaryodaki eski vaka kimliklerini yenileriyle değiştir (senaryo ile bağlantılar kopmasın).
    scenario = ROOT / "demo" / "final_demo.md"
    text = scenario.read_text(encoding="utf-8")
    for key, item in links.items():
        old_id = (previous.get(key) or {}).get("case_id")
        if old_id and old_id != item["case_id"]:
            text = text.replace(old_id, item["case_id"])
    scenario.write_text(text, encoding="utf-8")
    lines = ["# Demo bağlantıları (scripts/demo_db.py prepare üretir)", "",
             "| Senaryo | Vaka | Muayene | Ajanlar kaydı (2×) |", "|---|---|---|---|"]
    for item in links.values():
        cid = item["case_id"]
        lines.append(f"| {item['scene']} · {item['title']} | `{cid}` | {API}/#vaka={cid} "
                     f"| {API}/ajanlar/#kayit={cid}&hiz=2 |")
    lines += ["", f"Kurcalama demosu: `uv run python scripts/demo_tamper.py "
                  f"{links['hakem']['case_id']}`", ""]
    (ROOT / "demo" / "demo_links.md").write_text("\n".join(lines), encoding="utf-8")
    print("\nYazıldı: demo/demo_links.md, demo/demo_cases.json")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "reset":
        reset()
    elif command == "prepare":
        prepare()
    elif command == "url":
        print(demo_url())
    else:
        raise SystemExit("Kullanım: uv run python scripts/demo_db.py reset | prepare | url")
