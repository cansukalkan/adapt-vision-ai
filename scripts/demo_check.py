"""Sunum öncesi kontrol: demo için gereken her şey hazır mı? (yalnız okur, hiçbir şey değiştirmez)

Çalıştırma (API ve worker açıkken):  uv run python scripts/demo_check.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

API = "http://127.0.0.1:8000"
CASES_FILE = Path(__file__).resolve().parents[1] / "demo" / "demo_cases.json"


def demo_cases() -> dict[str, str]:
    """Hazır vakalar: scripts/demo_db.py prepare'in yazdığı dosyadan."""
    if not CASES_FILE.is_file():
        return {}
    data = json.loads(CASES_FILE.read_text(encoding="utf-8"))
    return {v["case_id"]: f"{v['scene']} · {v['title']}" for v in data.values()}


def main() -> int:
    problems = []

    def check(ok: bool, text: str) -> None:
        print(f"  {'✓' if ok else '✕'} {text}")
        if not ok:
            problems.append(text)

    try:
        with httpx.Client(base_url=API, timeout=15) as http:
            health = http.get("/api/health").json()
            check(health.get("status") == "ok", f"API ve veri tabanı: {health}")
            state = http.get("/api/office/state").json()
            worker = state.get("worker") or {}
            check(bool(worker.get("online")), f"Ajan süreci (worker) çevrimiçi: "
                  f"{worker.get('status', 'yok')} · kuyruk {state.get('queue')}")
            assets = http.get("/api/assets").json()
            check(len(assets) >= 35, f"Galeri: {len(assets)} görüntü")
            arch = http.get("/api/project/architecture").json()["components"]
            bad = [c["name"] for c in arch if c["ok"] is False]
            check(not bad, "Mimari: " + ("10 bileşen hazır (LLM kapsam dışı)" if not bad
                                         else "sorunlu: " + ", ".join(bad)))
            summary = http.get("/api/project/summary").json()
            check(summary["final_v3"]["available"], "v3 final sonuçları okunabiliyor")
            active = summary["models"]["active"]
            check(active == "v3", f"Etkin model: {active}")
            cases = demo_cases()
            check(bool(cases), f"Hazır vaka listesi ({CASES_FILE.name}): {len(cases)} vaka")
            listed = http.get("/api/cases").json()
            check(len(listed) == len(cases), f"Vaka listesi temiz: {len(listed)} vaka "
                  "(yalnız demo vakaları; değilse 'demo_db.py reset' + 'prepare')")
            for case_id, title in cases.items():
                response = http.get(f"/api/cases/{case_id}")
                ok = response.status_code == 200 and response.json().get("analysis") is not None
                check(ok, f"Hazır vaka {case_id}: {title}")
    except httpx.HTTPError as exc:
        check(False, f"API'ye ulaşılamadı ({exc}). 'uv run adapt serve' ve "
              "'uv run adapt worker' açık mı?")
    print("\nHazır." if not problems else f"\n{len(problems)} sorun var; sunumdan önce giderin.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
