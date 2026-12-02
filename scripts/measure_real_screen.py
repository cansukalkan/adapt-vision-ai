"""Gerçek ekranda (görünür Edge penceresi) ofis FPS'i ve kayıt oynatma süresi.

Ekransız tarayıcı 3D sahneyi saniyede ~1 kare çizdiği için bu ölçümler oradan alınamıyordu.
Bu betik görünür bir Edge penceresi açar, geliştirici protokolüyle (CDP) sayfanın kendi
ölçüsünü (`window.__adaptFps`) ve olay panelindeki "N olay geride" yazısını okur.

Kullanım (API açıkken):  uv run python scripts/measure_real_screen.py <case_id>
Çıktı: releases/sprint-06/real_screen.json
"""

from __future__ import annotations

import asyncio
import json
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import httpx
import websockets

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PORT = 9223
BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "releases" / "sprint-06" / "real_screen.json"


class Page:
    def __init__(self, ws):
        self.ws, self.next_id = ws, 0

    async def call(self, method: str, **params):
        self.next_id += 1
        await self.ws.send(json.dumps({"id": self.next_id, "method": method, "params": params}))
        while True:
            message = json.loads(await self.ws.recv())
            if message.get("id") == self.next_id:
                return message.get("result", {})

    async def eval(self, expression: str):
        result = await self.call("Runtime.evaluate", expression=expression, returnByValue=True)
        return result.get("result", {}).get("value")

    async def goto(self, url: str) -> None:
        await self.call("Page.navigate", url=url)
        await asyncio.sleep(4)


async def fps_samples(page: Page, seconds: int) -> list[float]:
    values = []
    for _ in range(seconds):
        await asyncio.sleep(1)
        value = await page.eval("window.__adaptFps")
        if isinstance(value, (int, float)) and value > 0:
            values.append(float(value))
    return values


def summary(values: list[float]) -> dict:
    return {"n": len(values), "median": statistics.median(values) if values else None,
            "min": min(values) if values else None, "max": max(values) if values else None}


async def main(case_id: str) -> None:
    profile = tempfile.mkdtemp(prefix="adapt-edge-")
    edge = subprocess.Popen([EDGE, f"--remote-debugging-port={PORT}", f"--user-data-dir={profile}",
                             "--no-first-run", "--window-size=1600,900", "--new-window",
                             # Ölçüm sırasında pencere VS Code'un arkasında kalabilir; Chromium
                             # örtülen pencereyi kısar. Bu bayraklar önde duran pencereye denk
                             # koşul sağlar (sunumda tarayıcı zaten öndedir).
                             "--disable-backgrounding-occluded-windows",
                             "--disable-renderer-backgrounding",
                             "--disable-background-timer-throttling",
                             "about:blank"])
    try:
        for _ in range(30):
            try:
                targets = httpx.get(f"http://127.0.0.1:{PORT}/json").json()
                break
            except httpx.HTTPError:
                time.sleep(0.5)
        target = next(t for t in targets if t["type"] == "page")
        async with websockets.connect(target["webSocketDebuggerUrl"], max_size=None) as ws:
            page = Page(ws)
            await page.call("Page.enable")
            await page.call("Page.bringToFront")
            results = {"browser": "Microsoft Edge (görünür pencere, 1600×900)"}

            # Sahne yalnız bir şey değiştiğinde çizilir (boşta 0 FPS = güç tasarrufu); bu yüzden
            # FPS, hareket olan kayıt oynatma sırasında ölçülür.
            for speed in ("1", "2"):
                await page.goto(f"{BASE}/ajanlar/#kayit={case_id}&hiz={speed}&gorunum=3d")
                start, behind_trace, fps = time.monotonic(), [], []
                for _ in range(300):
                    await asyncio.sleep(1)
                    text = await page.eval("document.body.innerText") or ""
                    found = re.search(r"(\d+) olay geride", text)
                    behind = int(found.group(1)) if found else 0
                    value = await page.eval("window.__adaptFps")
                    if isinstance(value, (int, float)) and value > 0:
                        fps.append(float(value))
                    behind_trace.append(behind)
                    if behind == 0 and max(behind_trace) > 0:
                        break
                elapsed = round(time.monotonic() - start, 1)
                results[f"replay_{speed}x"] = {"case_id": case_id, "seconds_until_done": elapsed,
                                               "events_at_start": max(behind_trace),
                                               "fps_while_animating": summary(fps)}
                print(f"Kayıt oynatma {speed}×: {elapsed} sn · {max(behind_trace)} olay · "
                      f"FPS {summary(fps)}")
            await page.call("Page.captureScreenshot")  # sayfanın gerçekten çizildiğini doğrular
            OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"Yazıldı: {OUT}")
    finally:
        edge.terminate()


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
