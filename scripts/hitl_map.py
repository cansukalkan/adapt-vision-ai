# ruff: noqa: E501  (şema metinleri)
"""Öncelik 7 / DEC-018 §4: HITL haritası — sistemde insanın karar verdiği her nokta tek şemada.

Çalıştırma:  uv run python scripts/hitl_map.py
Çıktı:       docs/results/figures/hitl_map.png, frontend/public/figures/hitl_map.jpg
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from figure_utils import font  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PNG = ROOT / "docs" / "results" / "figures" / "hitl_map.png"
JPG = ROOT / "frontend" / "public" / "figures" / "hitl_map.jpg"

HUMAN = ("#fde7c8", "#c26a00")   # insan kararı
AUTO = ("#dbe8f7", "#2f5f98")    # otomatik kapı / ajan
DATA = ("#e3f2e6", "#2e7d4f")    # kayıt / sonuç

# (x, y, w, h, metin, tür)
A, B, C, D = 0.3, 3.8, 7.3, 9.6
BOXES = {
    "session": (A, 8.6, 3.0, 0.9, "1. Çalışma oturumunu başlat\n(en çok 60 dk)", HUMAN),
    "upload": (B, 8.6, 3.0, 0.9, "Vaka aç: görüntü seç / yükle", HUMAN),
    "gates": (C, 8.6, 4.4, 0.9, "Otomatik kapılar: SplitGuard (final asla) · bütünlük\nkalite · şema · İzin Kapısı · bütçe", AUTO),
    "prereg": (A, 7.1, 3.0, 0.9, "6. Ön kayıt ve dondurma\n(ölçümden önce kural)", HUMAN),
    "judge": (B, 7.1, 3.0, 0.9, "Hakem (DoD) · Denetçi\n· iddia denetimi", AUTO),
    "model": (C, 7.1, 4.4, 0.9, "Görsel analiz: v3 PatchCore\n+ klasik model (ikinci görüş)", AUTO),
    "final": (A, 5.6, 3.0, 0.9, "7. Final açılışı: paket başına\nbir kez (adapt final run)", HUMAN),
    "triage": (B, 5.6, 3.0, 0.9, "Yönlendirme (DEC-018): oran\n0,85–1,15 ya da çelişki → insan", AUTO),
    "auto": (C, 5.6, 4.4, 0.9, "Otomatik karar (net vaka)\ninsan kuyruğuna girmez", DATA),
    "evidence": (A, 4.1, 3.0, 0.9, "Ek kanıt: dönüşüm\naltında tutarlılık", AUTO),
    "desk": (B, 4.1, 3.0, 0.9, "2. Onay Masası:\nonay / ret / ek kanıt", HUMAN),
    "fix": (C, 4.1, 4.4, 0.9, "3. İstersen aç, kararı düzelt", HUMAN),
    "queue": (B, 2.6, 3.0, 0.9, "4. Aday kuyruğu: \"aslında\nsağlam\" görüntüyü onayla", HUMAN),
    "bank": (C, 2.6, 2.1, 0.9, "Banka + eşik (dev_search)\n+ dev_confirm kapısı", AUTO),
    "promote": (D, 2.6, 2.1, 0.9, "5. Model sürümü\nterfi / geri alma", HUMAN),
}
ARROWS = [("session", "upload"), ("upload", "gates"), ("gates", "model"), ("model", "judge"),
          ("judge", "triage"), ("triage", "auto"), ("triage", "desk"), ("auto", "fix"),
          ("desk", "evidence"), ("evidence", "desk"), ("desk", "queue"), ("fix", "queue"),
          ("queue", "bank"), ("bank", "promote"), ("prereg", "final")]


S = 110  # 1 birim = 110 piksel
Y_TOP = 10.3


def px(x: float, y: float) -> tuple[int, int]:
    return int(x * S), int((Y_TOP - y) * S)


def center(name: str, side: str) -> tuple[float, float]:
    x, y, w, h, *_ = BOXES[name]
    return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y + h),
            "b": (x + w / 2, y), "c": (x + w / 2, y + h / 2)}[side]


def anchor(a: str, b: str) -> tuple[tuple[float, float], tuple[float, float]]:
    ax, ay = center(a, "c")
    bx, by = center(b, "c")
    if abs(ay - by) < 0.2:
        return (center(a, "r"), center(b, "l")) if bx > ax else (center(a, "l"), center(b, "r"))
    return (center(a, "b"), center(b, "t")) if by < ay else (center(a, "t"), center(b, "b"))


def arrow(draw: ImageDraw.ImageDraw, start, end) -> None:
    (x1, y1), (x2, y2) = px(*start), px(*end)
    draw.line([(x1, y1), (x2, y2)], fill="#555555", width=3)
    angle = math.atan2(y2 - y1, x2 - x1)
    head = [(x2, y2), (x2 - 14 * math.cos(angle - 0.4), y2 - 14 * math.sin(angle - 0.4)),
            (x2 - 14 * math.cos(angle + 0.4), y2 - 14 * math.sin(angle + 0.4))]
    draw.polygon(head, fill="#555555")


def main() -> None:
    image = Image.new("RGB", (int(12.1 * S), int((Y_TOP - 2.0) * S)), "white")
    draw = ImageDraw.Draw(image)
    draw.text(px(0.3, 10.15), "HITL haritası: insanın karar verdiği her nokta", fill="#111111", font=font(30, True))
    draw.text(px(0.3, 9.72), "Turuncu = insan kararı · mavi = otomatik kapı / ajan · yeşil = otomatik sonuç. "
              "Final test hiçbir otomatik adımda kullanılmaz.", fill="#444444", font=font(17))
    for a, b in ARROWS:
        start, end = anchor(a, b)
        if (a, b) == ("evidence", "desk"):
            start, end = (start[0], start[1] + 0.2), (end[0], end[1] + 0.2)
        elif (a, b) == ("desk", "evidence"):
            start, end = (start[0], start[1] - 0.2), (end[0], end[1] - 0.2)
        arrow(draw, start, end)
    for (x, y, w, h, text, (fill, edge)) in BOXES.values():
        x0, y0 = px(x, y + h)
        x1, y1 = px(x + w, y)
        draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=fill, outline=edge, width=3)
        f = font(17, fill == HUMAN[0])
        draw.multiline_text(((x0 + x1) // 2, (y0 + y1) // 2), text, fill="#1b1b1b", font=f,
                            anchor="mm", align="center", spacing=4)
    draw.text(px(6.85, 6.42), "net", fill="#2e7d4f", font=font(16, True))
    draw.text(px(5.4, 5.35), "belirsiz", fill="#c26a00", font=font(16, True))
    draw.text(px(5.4, 3.85), "ret: \"aslında sağlam\"", fill="#c26a00", font=font(15, True))
    draw.text(px(0.3, 2.3), "Araştırma tarafı (sol sütun): ön kayıt → ölçüm → final açılışı, hepsi insan kararıyla. "
              "Geri beslemede yeni sürüm yalnız dev_confirm kapısını geçerse etkin olur.", fill="#444444", font=font(16))
    PNG.parent.mkdir(parents=True, exist_ok=True)
    image.save(PNG)
    image.save(JPG, quality=90)
    print(PNG, JPG)


if __name__ == "__main__":
    main()
