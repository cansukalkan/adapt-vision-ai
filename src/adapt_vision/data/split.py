"""Grup bazlı, tabakalı, deterministik split (needs §5.3, DEC-002).

Önce gruplar, sonra bölme: aynı tekrar grubundaki görüntüler tek bölmededir. Resmi MVTec
`train/good` görüntüleri `train` bölmesine gider; resmi test görüntüleri (kategori, kaynak
etiketi) tabakaları içinde grup düzeyinde dev_search / dev_confirm / final_test'e ayrılır.
Resmi train ile tekrar grubu paylaşan test görüntüleri değerlendirme dışında bırakılır.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd

from adapt_vision.domain.data import SplitAssignment, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.storage.hashing import sha256_bytes, sha256_json

SPLIT_RULES_VERSION = "group_stratified_v1"
EVAL_SPLITS = (Split.DEV_SEARCH, Split.DEV_CONFIRM, Split.FINAL_TEST)
DEFAULT_RATIOS: dict[Split, float] = {
    Split.DEV_SEARCH: 0.4, Split.DEV_CONFIRM: 0.2, Split.FINAL_TEST: 0.4,
}
SUMMARY_COLUMNS = ["category", "source_label", "split", "n_images"]


@dataclass(frozen=True)
class SplitResult:
    split: SplitVersion
    excluded: pd.DataFrame
    summary: pd.DataFrame


def allocate_counts(n: int, ratios: Mapping[Split, float]) -> dict[Split, int]:
    """En büyük kalan yöntemi; eşitlikte EVAL_SPLITS sırası."""
    if abs(sum(ratios[s] for s in EVAL_SPLITS) - 1.0) > 1e-9:
        raise ValueError("oranların toplamı 1 olmalı")
    targets = {s: ratios[s] * n for s in EVAL_SPLITS}
    counts = {s: int(np.floor(targets[s] + 1e-9)) for s in EVAL_SPLITS}
    order = sorted(EVAL_SPLITS, key=lambda s: (-(targets[s] - counts[s]), EVAL_SPLITS.index(s)))
    for s in order[: n - sum(counts.values())]:
        counts[s] += 1
    return counts


def _stratum_rng(seed: int, key: str) -> np.random.Generator:
    salt = int(sha256_bytes(key.encode("utf-8"))[:8], 16)
    return np.random.default_rng(np.random.SeedSequence([seed, salt]))


def build_split(
    index: pd.DataFrame,
    groups: pd.DataFrame,
    *,
    split_id: str,
    dataset_version_id: str,
    seed: int,
    rules: Mapping[str, Any],
    now: datetime,
    quarantined: frozenset[str] = frozenset(),
    ratios: Mapping[Split, float] = DEFAULT_RATIOS,
) -> SplitResult:
    registered = index[index["registered"]]
    train_rows = registered[registered.source_split == "train"]
    bad_train = train_rows[train_rows.top_label != "normal"]
    if len(bad_train):
        raise ValueError(f"train yalnız normal içermeli; {len(bad_train)} ihlal")
    excluded = [{"asset_id": a, "reason": "quarantined"}
                for a in sorted(set(registered.asset_id) & quarantined)]
    usable = registered[~registered.asset_id.isin(quarantined)].merge(
        groups[["asset_id", "dup_group_id"]], on="asset_id", how="left", validate="one_to_one"
    )
    if usable.dup_group_id.isna().any():
        raise ValueError("her görüntünün bir tekrar grubu olmalı")

    assignments: list[SplitAssignment] = []
    strata: dict[str, list[tuple[str, list[str]]]] = {}
    for gid, g in usable.groupby("dup_group_id", sort=True):
        members = g.sort_values("asset_id")
        train_ids = members[members.source_split == "train"].asset_id.tolist()
        test_ids = members[members.source_split == "test"].asset_id.tolist()
        assignments += [SplitAssignment(asset_id=a, group_id=gid, split=Split.TRAIN)
                        for a in train_ids]
        if train_ids:
            excluded += [{"asset_id": a, "reason": "cross_split_duplicate"} for a in test_ids]
            continue
        key = f"{members.category.iloc[0]}::" + "|".join(sorted(set(members.source_label)))
        strata.setdefault(key, []).append((gid, test_ids))

    for key in sorted(strata):
        entries = sorted(strata[key])
        order = _stratum_rng(seed, key).permutation(len(entries))
        counts = allocate_counts(len(entries), ratios)
        cursor = 0
        for split in EVAL_SPLITS:
            for pos in order[cursor: cursor + counts[split]]:
                gid, ids = entries[pos]
                assignments += [SplitAssignment(asset_id=a, group_id=gid, split=split) for a in ids]
            cursor += counts[split]

    rules_hash = sha256_json({
        "version": SPLIT_RULES_VERSION, "seed": seed,
        "ratios": {s.value: ratios[s] for s in EVAL_SPLITS}, **dict(rules),
    })
    split = SplitVersion(
        id=split_id, dataset_version_id=dataset_version_id, seed=seed, rules_hash=rules_hash,
        assignments=tuple(sorted(assignments, key=lambda a: a.asset_id)), locked_at=now,
    )
    lookup = usable.set_index("asset_id")
    summary = (
        pd.DataFrame([{"category": lookup.at[a.asset_id, "category"],
                       "source_label": lookup.at[a.asset_id, "source_label"],
                       "split": a.split.value} for a in split.assignments],
                     columns=SUMMARY_COLUMNS[:3])
        .groupby(["category", "source_label", "split"]).size().rename("n_images").reset_index()
    )
    return SplitResult(split, pd.DataFrame(excluded, columns=["asset_id", "reason"]),
                       summary[SUMMARY_COLUMNS])
