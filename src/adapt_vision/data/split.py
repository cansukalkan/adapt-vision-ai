"""Grup bazlı split taslağı (needs §5.3).

Kurallar:

1. **Önce grupla, sonra böl.** İçeriği birebir aynı (aynı SHA-256) dosyalar
   tek grup sayılır ve hep aynı bölmeye düşer.
2. Bir grubun herhangi bir üyesi resmi ``train`` kümesindeyse grubun tamamı
   ``train`` olur. Böylece eğitimde görülen bir görüntü testte tekrar çıkmaz.
3. Resmi test görüntüleri her kategori × kusur türü katmanında
   ``dev_search`` / ``dev_confirm`` / ``final_test`` olarak bölünür.
4. Demo için seçilen görüntüler (``forced_dev``) hep ``dev_search``'e gider,
   final teste asla girmez.

Bu bir **taslaktır** (``status: "draft"``). Kilitleme S2'de yapılır.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Any

from adapt_vision.data.mvtec import MvtecRecord

SPLIT_RULES_VERSION = "group_split_rules_v1"
PARTITIONS = ("train", "dev_search", "dev_confirm", "final_test")
DEFAULT_RATIOS = (0.4, 0.2, 0.4)  # dev_search, dev_confirm, final_test
SPLIT_SEED = 20261116


def _allocate(n: int, ratios: tuple[float, float, float]) -> tuple[int, int, int]:
    """n grubu (dev_search, dev_confirm, final_test) sayılarına böler."""
    _, r_confirm, r_final = ratios
    n_final = round(n * r_final)
    n_confirm = round(n * r_confirm)
    if n >= 3:
        n_final = max(1, n_final)
        n_confirm = max(1, n_confirm)
    n_final = min(n_final, n)
    n_confirm = min(n_confirm, n - n_final)
    return n - n_final - n_confirm, n_confirm, n_final


def draft_split(
    records: list[MvtecRecord],
    sha_by_path: dict[str, str],
    seed: int,
    forced_dev: set[str],
    ratios: tuple[float, float, float] = DEFAULT_RATIOS,
) -> dict[str, Any]:
    members: dict[str, list[MvtecRecord]] = defaultdict(list)
    for record in records:
        members[sha_by_path[record.image_path]].append(record)
    group_id = {sha: f"grp_{sha[:16]}" for sha in members}

    group_split: dict[str, str] = {}
    strata: dict[tuple[str, str], list[str]] = defaultdict(list)
    for sha, recs in sorted(members.items()):
        if any(r.official_split == "train" for r in recs):
            group_split[sha] = "train"
        elif any(r.image_path in forced_dev for r in recs):
            group_split[sha] = "dev_search"
        else:
            first = min(recs)
            strata[(first.category, first.defect_type)].append(sha)

    rng = random.Random(seed)
    for key in sorted(strata):
        shas = sorted(strata[key])
        rng.shuffle(shas)
        n_search, n_confirm, _ = _allocate(len(shas), ratios)
        for index, sha in enumerate(shas):
            if index < n_search:
                group_split[sha] = "dev_search"
            elif index < n_search + n_confirm:
                group_split[sha] = "dev_confirm"
            else:
                group_split[sha] = "final_test"

    assignments = []
    counts: dict[str, dict[str, int]] = {p: defaultdict(int) for p in PARTITIONS}
    for record in sorted(records):
        sha = sha_by_path[record.image_path]
        partition = group_split[sha]
        counts[partition][record.category] += 1
        assignments.append(
            {
                "image_path": record.image_path,
                "group_id": group_id[sha],
                "category": record.category,
                "defect_type": record.defect_type,
                "is_anomaly": record.is_anomaly,
                "split": partition,
            }
        )
    return {
        "schema_version": "1.0",
        "split_id": "split_draft_v0",
        "status": "draft",
        "rules_version": SPLIT_RULES_VERSION,
        "seed": seed,
        "ratios": {"dev_search": ratios[0], "dev_confirm": ratios[1], "final_test": ratios[2]},
        "forced_dev": sorted(forced_dev),
        "counts": {p: dict(sorted(c.items())) for p, c in counts.items()},
        "assignments": assignments,
    }


def check_no_group_overlap(split: dict[str, Any]) -> list[str]:
    seen: dict[str, set[str]] = defaultdict(set)
    for assignment in split["assignments"]:
        seen[assignment["group_id"]].add(assignment["split"])
    return sorted(g for g, parts in seen.items() if len(parts) > 1)
