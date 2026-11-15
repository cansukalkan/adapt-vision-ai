"""Klasik özellik referansı (needs §7.1 "Klasik referans").

Derin öğrenme kullanmaz. Görüntü MobileNet'le aynı biçimde 224×224'e getirilir ve 14×14
hücreye bölünür (her hücre 16×16 piksel). Her hücre için 15 sayı çıkarılır:

- renk ortalaması (R, G, B) ve renk sapması (R, G, B): 6 sayı;
- ortalama kenar şiddeti: 1 sayı;
- kenar yönü histogramı (8 yön, kenar şiddetiyle ağırlıklı, toplamı 1): 8 sayı.

``Encoder`` ile aynı arayüze sahiptir (``extract``, ``version``, ``calls``). Böylece aynı
normal banka, aynı referans görüntüleri ve aynı en yakın komşu skoru kullanılır; tek fark
özelliklerdir. Karşılaştırma bu yüzden adildir.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from adapt_vision.vision.encoder import INPUT_SIZE, Letterbox, letterbox

CELL = 16
BINS = 8
CLASSIC_VERSION = f"classic-color-gradhist{BINS}-cell{CELL}-{INPUT_SIZE}-letterbox-v1"


class ClassicEncoder:
    def __init__(self) -> None:
        self.version = CLASSIC_VERSION
        self.calls = 0

    def extract(self, image: Image.Image) -> tuple[np.ndarray, Letterbox]:
        square, box = letterbox(image)
        rgb = np.asarray(square.resize((INPUT_SIZE, INPUT_SIZE), Image.BILINEAR),
                         dtype=np.float32) / 255.0
        gray = rgb.mean(axis=2)
        gy, gx = np.gradient(gray)
        magnitude = np.hypot(gx, gy)
        orientation = (np.arctan2(gy, gx) % np.pi) / np.pi  # 0..1, yön (işaretsiz)
        bins = np.minimum((orientation * BINS).astype(int), BINS - 1)

        side = INPUT_SIZE // CELL
        features = np.zeros((side, side, 7 + BINS), dtype=np.float32)
        for row in range(side):
            for col in range(side):
                ys, xs = slice(row * CELL, (row + 1) * CELL), slice(col * CELL, (col + 1) * CELL)
                cell = rgb[ys, xs].reshape(-1, 3)
                mag = magnitude[ys, xs].ravel()
                hist = np.bincount(bins[ys, xs].ravel(), weights=mag, minlength=BINS)
                total = hist.sum()
                features[row, col, :3] = cell.mean(axis=0)
                features[row, col, 3:6] = cell.std(axis=0)
                features[row, col, 6] = mag.mean()
                features[row, col, 7:] = hist / total if total > 0 else 0.0
        self.calls += 1
        return features.reshape(side * side, -1), box
