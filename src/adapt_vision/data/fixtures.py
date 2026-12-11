"""Küçük, lisanslı demo fixture'ı.

Git'e girebilecek kadar küçük bir örnek kümedir (her kategoride 1 normal ve
1 kusurlu görüntü). Dosyalar ham veriden **bayt bayt** kopyalanır. Böylece
parmak izleri ham manifestle aynı kalır ve köken izlenebilir.
"""

from __future__ import annotations

import random
import shutil
from pathlib import Path
from typing import Any

from PIL import Image

from adapt_vision.data.mvtec import MvtecRecord
from adapt_vision.files import sha256_file

FIXTURE_CATEGORIES = ("capsule", "metal_nut", "tile")
PREFERRED_DEFECTS = {"capsule": "crack", "metal_nut": "bent", "tile": "crack"}
FIXTURE_SEED = 20261116


def select_fixtures(
    records: list[MvtecRecord],
    categories: list[str] | tuple[str, ...],
    seed: int,
    preferred_defects: dict[str, str] | None = None,
) -> list[MvtecRecord]:
    rng = random.Random(seed)
    preferred_defects = preferred_defects or {}
    chosen: list[MvtecRecord] = []
    for category in categories:
        normals = [r for r in records if r.category == category and r.official_split == "train"
                   and not r.is_anomaly]
        anomalies = [r for r in records if r.category == category and r.is_anomaly
                     and r.mask_path is not None]
        wanted = preferred_defects.get(category)
        if wanted and any(r.defect_type == wanted for r in anomalies):
            anomalies = [r for r in anomalies if r.defect_type == wanted]
        if not normals or not anomalies:
            raise ValueError(f"'{category}' için normal veya maskeli kusurlu görüntü bulunamadı")
        chosen.append(rng.choice(normals))
        chosen.append(rng.choice(anomalies))
    return chosen


def _fixture_id(record: MvtecRecord) -> str:
    stem = Path(record.image_path).stem
    return f"{record.category}_{record.official_split}_{record.defect_type}_{stem}"


def copy_fixtures(records: list[MvtecRecord], raw_root: Path, out_root: Path) -> list[dict[str, Any]]:
    entries = []
    for record in records:
        fixture_id = _fixture_id(record)
        rel = f"{record.category}/{fixture_id}.png"
        target = out_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        source = raw_root / record.image_path
        shutil.copyfile(source, target)
        mask_rel = None
        if record.mask_path:
            mask_rel = f"{record.category}/{fixture_id}_mask.png"
            shutil.copyfile(raw_root / record.mask_path, out_root / mask_rel)
        digest = sha256_file(target)
        if digest != sha256_file(source):
            raise RuntimeError(f"Kopya ham dosyayla aynı değil: {rel}")
        with Image.open(target) as image:
            width, height = image.size
        entries.append(
            {
                "fixture_id": fixture_id,
                "category": record.category,
                "official_split": record.official_split,
                "defect_type": record.defect_type,
                "is_anomaly": record.is_anomaly,
                "path": rel,
                "mask_path": mask_rel,
                "sha256": digest,
                "width": width,
                "height": height,
                "source_path": record.image_path,
                "source_mask_path": record.mask_path,
            }
        )
    return entries


# ------------------------------------------------------------------ Vaka galerisi
# Arayüzde "vakaları incele" için daha geniş bir örnek küme. fixtures.json'dan AYRIDIR:
# deneylerin hariç tutma listesi (fixtures.json) değişmez, dondurulmuş sonuçlar etkilenmez.
# Yalnız kilitli split'te dev_search olan RESMÎ TEST görüntüleri seçilir:
#   * train değildir → normal banka içinde yoktur (sızıntı yok);
#   * final_test değildir → final değerlendirmeye dokunulmaz.
GALLERY_CATEGORIES = ("capsule", "metal_nut", "tile", "zipper")
GALLERY_GOOD_PER_CATEGORY = 2
GALLERY_SEED = 20261117
# Ek (11 Aralık 2026, Öncelik 2): kalan 11 ürün de galeride. Her birinden 1 sağlam + 1 kusurlu
# (kusur türü deterministik seçilir). İlk 4 ürünün seçimi değişmez (ayrı seed ile seçilir).
GALLERY_EXTRA_CATEGORIES = ("bottle", "cable", "carpet", "grid", "hazelnut", "leather", "pill",
                            "screw", "toothbrush", "transistor", "wood")
GALLERY_EXTRA_SEED = 20261211
# Denge (11 Aralık 2026): 11 ürün her biri 7 görüntüye tamamlanır (2 sağlam + 5 kusurlu; önce
# henüz seçilmemiş kusur türleri). İlk 1 + 1 seçim değişmez; tamamlama ayrı seed ile yapılır.
GALLERY_EXTRA_TOPUP_SEED = 20261212
GALLERY_EXTRA_GOOD_TARGET = 2
GALLERY_EXTRA_ANOMALOUS_TARGET = 5


def select_gallery(
    records: list[MvtecRecord],
    split_by_path: dict[str, dict[str, Any]],
    categories: tuple[str, ...] | list[str],
    seed: int,
    exclude: set[str] | frozenset[str] = frozenset(),
    good_per_category: int = GALLERY_GOOD_PER_CATEGORY,
    defect_types_per_category: int | None = None,
) -> list[MvtecRecord]:
    """Her kategoriden birkaç sağlam ve her kusur türünden bir görüntü (deterministik).

    ``defect_types_per_category`` verilirse kusur türlerinden yalnız o kadarı (rastgele,
    deterministik) seçilir; verilmezse hepsi.
    """
    rng = random.Random(seed)
    chosen: list[MvtecRecord] = []
    for category in categories:
        pool = [r for r in records if r.category == category and r.official_split == "test"
                and split_by_path.get(r.image_path, {}).get("split") == "dev_search"
                and r.image_path not in exclude]
        goods = sorted(r for r in pool if not r.is_anomaly)
        chosen += rng.sample(goods, min(good_per_category, len(goods)))
        defects = sorted({r.defect_type for r in pool if r.is_anomaly})
        if defect_types_per_category is not None:
            defects = sorted(rng.sample(defects, min(defect_types_per_category, len(defects))))
        for defect in defects:
            candidates = sorted(r for r in pool if r.defect_type == defect)
            chosen.append(rng.choice(candidates))
    return chosen


def top_up_gallery(
    records: list[MvtecRecord],
    split_by_path: dict[str, dict[str, Any]],
    categories: tuple[str, ...] | list[str],
    seed: int,
    already: list[MvtecRecord],
    exclude: set[str] | frozenset[str] = frozenset(),
    good_target: int = GALLERY_EXTRA_GOOD_TARGET,
    anomalous_target: int = GALLERY_EXTRA_ANOMALOUS_TARGET,
) -> list[MvtecRecord]:
    """Seçili galeriyi her kategoride hedef sayıya tamamlar (deterministik, yalnız ekler).

    Kusurlu görüntülerde önce henüz temsil edilmeyen kusur türleri seçilir; türler bitince
    türler sırayla tekrar edilir (ör. tek kusur türü olan diş fırçası).
    """
    rng = random.Random(seed)
    taken = {r.image_path for r in already}
    added: list[MvtecRecord] = []
    for category in categories:
        pool = [r for r in records if r.category == category and r.official_split == "test"
                and split_by_path.get(r.image_path, {}).get("split") == "dev_search"
                and r.image_path not in exclude and r.image_path not in taken]
        have = [r for r in already if r.category == category]
        goods = sorted(r for r in pool if not r.is_anomaly)
        need_good = max(0, good_target - sum(not r.is_anomaly for r in have))
        added += rng.sample(goods, min(need_good, len(goods)))
        need_bad = max(0, anomalous_target - sum(r.is_anomaly for r in have))
        counts = {d: 0 for d in sorted({r.defect_type for r in pool if r.is_anomaly})}
        for r in have:
            if r.is_anomaly and r.defect_type in counts:
                counts[r.defect_type] += 1
        remaining = {d: sorted(r for r in pool if r.defect_type == d) for d in counts}
        while need_bad > 0 and any(remaining.values()):
            defect = min((d for d in counts if remaining[d]), key=lambda d: (counts[d], d))
            pick = rng.choice(remaining[defect])
            remaining[defect].remove(pick)
            counts[defect] += 1
            added.append(pick)
            need_bad -= 1
    return added
