"""Dönüşüm altında tutarlılık kanıtı (Öncelik 6 / A)."""

import numpy as np
from PIL import Image

from adapt_vision.vision import tta


def test_every_category_starts_with_the_original_and_oriented_ones_are_not_mirrored():
    for category in ("carpet", "screw", "capsule", "cable", "metal_nut", "zipper"):
        views = tta.views_for(category)
        assert views[0].name == "original"
        assert len({v.name for v in views}) == len(views)
    assert len(tta.views_for("carpet")) == 8
    # yazı / renk sırası / "flip" kusuru: aynalama ve büyük döndürme yok
    for category in ("capsule", "cable", "metal_nut", "pill", "transistor"):
        names = {v.name for v in tta.views_for(category)}
        assert not names & {"hflip", "vflip", "rot90", "rot180", "rot270"}
    assert "hflip" in {v.name for v in tta.views_for("zipper")}


def test_transforms_keep_size_and_leave_no_empty_corners():
    image = Image.new("RGB", (200, 200), (255, 255, 255))
    for category in ("carpet", "capsule", "zipper"):
        for view in tta.views_for(category):
            out = view.apply(image)
            assert out.size == image.size, view.name
            # boş (siyah) köşe modele kusur gibi görünürdü; yalnız kenardaki birkaç
            # piksel enterpolasyonla hafif koyulaşabilir
            pixels = np.asarray(out)
            assert (pixels < 200).mean() < 0.001 and pixels.min() > 100, view.name


def test_summary_reports_agreement_and_spread():
    consistent = tta.summarize([1.2, 1.1, 1.3, 1.25], threshold=1.0)
    assert consistent["consistent"] and consistent["agreement"] == 1.0
    assert consistent["original_defect"] and consistent["defect_votes"] == 4
    assert "Tutarlı" in tta.verdict_text(consistent)
    mixed = tta.summarize([1.05, 0.95, 1.02, 0.9], threshold=1.0)
    assert not mixed["consistent"] and mixed["agreement"] == 0.5 and mixed["defect_votes"] == 2
    assert "Tutarsız" in tta.verdict_text(mixed)
    assert mixed["std"] > 0 and mixed["min_ratio"] < 1 < mixed["max_ratio"]
