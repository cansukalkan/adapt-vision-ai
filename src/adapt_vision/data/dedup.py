"""Exact ve algısal tekrar tespiti, grup oluşturma (FR-03, needs §5.3, §6.1).

Yakın tekrar tespitinin yüzde 100 başarılı olduğu varsayılmaz (needs §21); en yakın komşu
mesafesi her görüntü için raporlanır ki eşik ve kalan kaçak riski incelenebilsin.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

from adapt_vision.storage.hashing import content_id

DHASH_SIZE = 16
GROUP_COLUMNS = ["asset_id", "category", "dup_group_id", "group_size", "nn_distance"]
PAIR_COLUMNS = ["asset_a", "asset_b", "category", "kind", "distance"]


@dataclass(frozen=True)
class DuplicateResult:
    groups: pd.DataFrame
    pairs: pd.DataFrame


def dhash(path: Path, hash_size: int = DHASH_SIZE) -> np.ndarray:
    """Fark hash'i: komşu piksel karşılaştırması; düzgün parlaklık kaymasına duyarsız."""
    with Image.open(path) as img:
        small = img.convert("L").resize((hash_size + 1, hash_size), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.int16)
    return np.packbits((arr[:, 1:] > arr[:, :-1]).ravel())


def pairwise_hamming(codes: np.ndarray) -> np.ndarray:
    xor = codes[:, None, :] ^ codes[None, :, :]
    return np.bitwise_count(xor).sum(axis=-1, dtype=np.int32)


class _UnionFind:
    def __init__(self, n: int) -> None:
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def suggest_thresholds(groups: pd.DataFrame, ratio: float = 0.25) -> dict[str, int]:
    """DEC-002 kuralı: eşik = ⌊ratio × kategorinin medyan en yakın komşu mesafesi⌋.

    Hizalı nesnelerde (ör. capsule) farklı parçalar doğal olarak birbirine yakındır;
    sabit bir eşik onları yanlışlıkla tekrar sayar. Göreli eşik kategori içi dağılımın
    belirgin aykırı yakınlıklarını yakalar.
    """
    medians = groups.groupby("category").nn_distance.median()
    return {str(cat): int(np.floor(ratio * med)) for cat, med in medians.items()}


def _limit_for(max_distance: int | Mapping[str, int], category: str) -> int:
    if isinstance(max_distance, Mapping):
        if category not in max_distance:
            raise ValueError(f"{category} için max_distance tanımlı değil")
        limit = max_distance[category]
    else:
        limit = max_distance
    if limit < 0:
        raise ValueError("max_distance >= 0 olmalı")
    return limit


def find_duplicates(
    raw_dir: Path,
    index: pd.DataFrame,
    *,
    max_distance: int | Mapping[str, int],
    exclude: Collection[str] = (),
) -> DuplicateResult:
    excluded = set(exclude)
    usable = index[index["registered"] & ~index["asset_id"].isin(excluded)]
    for category in sorted(set(usable["category"])):
        _limit_for(max_distance, category)  # hesaplamadan önce tüm eşikleri doğrula
    if isinstance(max_distance, int) and max_distance < 0:
        raise ValueError("max_distance >= 0 olmalı")
    group_rows: list[dict[str, object]] = []
    pair_rows: list[dict[str, object]] = []
    for category, cat in usable.groupby("category", sort=True):
        limit = _limit_for(max_distance, str(category))
        cat = cat.sort_values("asset_id").reset_index(drop=True)
        ids = cat["asset_id"].tolist()
        shas = cat["sha256"].tolist()
        codes = np.stack([dhash(raw_dir / uri) for uri in cat["raw_uri"]])
        dist = pairwise_hamming(codes)
        uf = _UnionFind(len(ids))
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if shas[i] == shas[j]:
                    kind = "exact"
                elif dist[i, j] <= limit:
                    kind = "near"
                else:
                    continue
                uf.union(i, j)
                pair_rows.append({"asset_a": ids[i], "asset_b": ids[j], "category": category,
                                  "kind": kind, "distance": int(dist[i, j])})
        members: dict[int, list[str]] = {}
        for i in range(len(ids)):
            members.setdefault(uf.find(i), []).append(ids[i])
        masked = dist.astype(float)
        np.fill_diagonal(masked, np.inf)
        for i, asset_id in enumerate(ids):
            group = sorted(members[uf.find(i)])
            nn = float(masked[i].min()) if len(ids) > 1 else float("nan")
            group_rows.append({"asset_id": asset_id, "category": category,
                               "dup_group_id": content_id("grp", *group),
                               "group_size": len(group), "nn_distance": nn})
    return DuplicateResult(pd.DataFrame(group_rows, columns=GROUP_COLUMNS),
                           pd.DataFrame(pair_rows, columns=PAIR_COLUMNS))
