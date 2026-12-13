"""Dönüşüm altında tutarlılık kanıtı ("Ek kanıt iste", Öncelik 6 / A).

**Ne değildir:** MVTec AD'de her örnek tek bir görüntüdür; aynı nesnenin başka açıdan çekilmiş
hâli yoktur. Buradaki kopyalar **gerçek başka açılar değildir**; aynı fotoğrafın döndürülmüş,
çevrilmiş ve hafifçe yakınlaştırılmış hâlleridir (test-time augmentation). Bu yüzden ad
"farklı açı" değil, **dönüşüm altında tutarlılık**tır.

**Ne ölçer:** Model kararı küçük, anlamı değiştirmeyen dönüşümlerde de aynı kalıyor mu?
Skorların ortalaması, yayılımı (standart sapma) ve kopyaların kaçının aynı kararı verdiği.

**Hangi dönüşüm hangi üründe:** Dönüşüm görüntünün anlamını değiştirmemeli. Doku ürünlerinde
ve yönü serbest nesnelerde (MVTec'te rastgele yönde çekilmiş) 90°'lik dönüşler ve aynalama
anlamı değiştirmez. Yönü sabit ürünlerde değiştirir: kapsüldeki yazı aynada ters okunur,
kablodaki renk sırası aynada yer değiştirir (MVTec'te "cable_swap" kusuru), metal somunda
aynalama "flip" kusurunun kendisidir. Bu ürünlerde yalnız küçük açılı döndürme ve
yakınlaştırma kullanılır. Liste ölçümden önce, ürünün yapısına bakılarak yazıldı.

Küçük açılı döndürmede köşelerde boşluk kalmasın diye görüntü döndürmeden sonra merkezden
kırpılır (boş köşe modele "kusur" gibi görünürdü). Uzaklaştırma (küçültme) aynı nedenle yoktur.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Callable
from dataclasses import dataclass

from PIL import Image

TTA_VERSION = "tta_v1"

# Yönü serbest ürünler: doku + MVTec'te rastgele yönde çekilmiş nesneler.
FREE_ORIENTATION = frozenset({"carpet", "grid", "leather", "tile", "wood",
                              "bottle", "hazelnut", "screw"})
# Yönü sabit ama aynalaması anlamı değiştirmeyen ürünler (dikey simetri).
MIRROR_SAFE = frozenset({"zipper", "toothbrush"})


@dataclass(frozen=True)
class View:
    name: str
    label: str  # arayüzde gösterilen Türkçe ad
    apply: Callable[[Image.Image], Image.Image]


def _crop_zoom(image: Image.Image, factor: float) -> Image.Image:
    """Merkezden ``1/factor`` oranında kırpıp eski boyuta büyütür (factor > 1: yakınlaştırma)."""
    w, h = image.size
    cw, ch = w / factor, h / factor
    box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)
    return image.resize((w, h), Image.BICUBIC, box=box)


def _rotate_small(image: Image.Image, degrees: float) -> Image.Image:
    """Küçük açı döndürme; boş köşeler kalmasın diye en küçük yeterli oranda yakınlaştırılır."""
    rad = math.radians(abs(degrees))
    factor = math.cos(rad) + math.sin(rad)  # kare görüntüde köşeleri atan oran
    return _crop_zoom(image.rotate(degrees, resample=Image.BICUBIC), factor)


ORIGINAL = View("original", "Özgün görüntü", lambda im: im)
HFLIP = View("hflip", "Yatay aynalama", lambda im: im.transpose(Image.FLIP_LEFT_RIGHT))
VFLIP = View("vflip", "Dikey aynalama", lambda im: im.transpose(Image.FLIP_TOP_BOTTOM))
ROT90 = View("rot90", "90° döndürme", lambda im: im.transpose(Image.ROTATE_90))
ROT180 = View("rot180", "180° döndürme", lambda im: im.transpose(Image.ROTATE_180))
ROT270 = View("rot270", "270° döndürme", lambda im: im.transpose(Image.ROTATE_270))
ROT_P5 = View("rot+5", "5° döndürme", lambda im: _rotate_small(im, 5))
ROT_M5 = View("rot-5", "−5° döndürme", lambda im: _rotate_small(im, -5))
ZOOM105 = View("zoom1.05", "%5 yakınlaştırma", lambda im: _crop_zoom(im, 1.05))
ZOOM110 = View("zoom1.10", "%10 yakınlaştırma", lambda im: _crop_zoom(im, 1.10))


def views_for(category: str) -> list[View]:
    """Ürüne uygun dönüşümler; ilk eleman her zaman özgün görüntüdür (8 ya da 6 kopya)."""
    if category in FREE_ORIENTATION:
        return [ORIGINAL, HFLIP, VFLIP, ROT90, ROT180, ROT270, ROT_P5, ZOOM110]
    mild = [ORIGINAL, ROT_P5, ROT_M5, ZOOM105, ZOOM110]
    return mild + [HFLIP] if category in MIRROR_SAFE else mild


def orientation_note(category: str) -> str:
    if category in FREE_ORIENTATION:
        return "Yönü serbest ürün: döndürme ve aynalama anlamı değiştirmez."
    if category in MIRROR_SAFE:
        return "Yönü sabit ürün: yalnız küçük döndürme, yakınlaştırma ve aynalama."
    return ("Yönü sabit ürün: aynalama ve büyük döndürme anlamı değiştirir "
            "(ör. yazı, renk sırası), bu yüzden yalnız küçük döndürme ve yakınlaştırma.")


def summarize(scores: list[float], threshold: float) -> dict:
    """Kopyaların skor özeti. İlk skor özgün görüntüye aittir."""
    if not scores:
        raise ValueError("Skor yok.")
    original_defect = scores[0] > threshold
    decisions = [s > threshold for s in scores]
    agree = sum(d == original_defect for d in decisions)
    mean = statistics.fmean(scores)
    std = statistics.pstdev(scores)
    margins = [s / threshold for s in scores] if threshold > 0 else []
    return {
        "n_views": len(scores), "mean": mean, "std": std,
        "cv": std / mean if mean else None,
        "min": min(scores), "max": max(scores), "threshold": threshold,
        "original_defect": original_defect,
        "mean_defect": mean > threshold,
        "defect_votes": sum(decisions),
        "agreement": agree / len(scores),
        "consistent": agree == len(scores),
        "min_ratio": min(margins) if margins else None,
        "max_ratio": max(margins) if margins else None,
    }


def verdict_text(summary: dict) -> str:
    """Sade Türkçe yorum (insan kararına yardım; karar vermez)."""
    n, votes = summary["n_views"], summary["defect_votes"]
    if summary["consistent"]:
        side = "kusurlu" if summary["original_defect"] else "sağlam"
        return (f"Tutarlı: {n} kopyanın hepsi aynı kararı veriyor ({side}). "
                "Karar küçük dönüşümlere dayanıklı.")
    return (f"Tutarsız: {n} kopyanın {votes}'i kusurlu, {n - votes}'i sağlam diyor. "
            "Skor eşiğe yakın; karar dönüşümle değişiyor. İnsan kararı ya da gerçek yeni "
            "fotoğraf gerekir.")
