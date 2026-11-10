import shutil

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from adapt_vision.data.dedup import dhash, find_duplicates, pairwise_hamming
from adapt_vision.storage.hashing import sha256_file
from tests.fixtures.synthetic import smooth_rgb, write_rgb


@pytest.fixture
def dup_tree(tmp_path):
    raw = tmp_path / "raw"
    d = raw / "c1" / "train" / "good"
    for i in range(5):
        write_rgb(d / f"{i}.png", (64, 64), seed=100 + i)
    shutil.copy(d / "0.png", d / "exact.png")  # birebir kopya
    shifted = np.clip(smooth_rgb(101, (64, 64)).astype(int) + 3, 0, 255).astype(np.uint8)
    Image.fromarray(shifted).save(d / "near.png")  # 1.png'nin parlaklık kaydırması
    write_rgb(raw / "c2" / "train" / "good" / "0.png", (64, 64), seed=100)  # başka kategori
    rows = []
    for p in sorted(raw.rglob("*.png")):
        rel = p.relative_to(raw).as_posix()
        rows.append({"asset_id": rel.replace("/", "_").removesuffix(".png"),
                     "category": rel.split("/")[0], "raw_uri": rel,
                     "sha256": sha256_file(p), "registered": True})
    return raw, pd.DataFrame(rows)


def test_dhash_is_compact_and_shift_invariant(dup_tree):
    raw, _ = dup_tree
    code = dhash(raw / "c1/train/good/1.png")
    assert code.dtype == np.uint8 and code.shape == (32,)
    near = dhash(raw / "c1/train/good/near.png")
    assert pairwise_hamming(np.stack([code, near]))[0, 1] == 0


def test_pairwise_hamming_matches_bit_count():
    codes = np.array([[0b0000_0000], [0b1111_0000], [0b1111_1111]], dtype=np.uint8)
    assert pairwise_hamming(codes).tolist() == [[0, 4, 8], [4, 0, 4], [8, 4, 0]]


def test_groups_exact_and_near_duplicates_within_category(dup_tree):
    raw, idx = dup_tree
    result = find_duplicates(raw, idx, max_distance=4)
    g = result.groups.set_index("asset_id")
    assert g.loc["c1_train_good_0", "dup_group_id"] == g.loc["c1_train_good_exact", "dup_group_id"]
    assert g.loc["c1_train_good_1", "dup_group_id"] == g.loc["c1_train_good_near", "dup_group_id"]
    assert g.loc["c1_train_good_2", "group_size"] == 1
    assert g.loc["c2_train_good_0", "dup_group_id"] != g.loc["c1_train_good_0", "dup_group_id"]
    pairs = zip(result.pairs.asset_a, result.pairs.asset_b, strict=True)
    kinds = dict(zip(pairs, result.pairs.kind, strict=True))
    assert kinds[("c1_train_good_0", "c1_train_good_exact")] == "exact"
    assert kinds[("c1_train_good_1", "c1_train_good_near")] == "near"
    assert (result.groups.group_size > 1).sum() == 4


def test_excluded_assets_are_ignored_and_distance_is_validated(dup_tree):
    raw, idx = dup_tree
    result = find_duplicates(raw, idx, max_distance=4, exclude={"c1_train_good_exact"})
    assert "c1_train_good_exact" not in set(result.groups.asset_id)
    with pytest.raises(ValueError):
        find_duplicates(raw, idx, max_distance=-1)


def test_per_category_thresholds_and_relative_rule(dup_tree):
    """DEC-002: eşik kategori bazında, kategorinin doğal benzerlik dağılımına göredir."""
    from adapt_vision.data.dedup import suggest_thresholds

    raw, idx = dup_tree
    strict = find_duplicates(raw, idx, max_distance={"c1": 0, "c2": 0})
    g = strict.groups.set_index("asset_id")
    assert g.loc["c1_train_good_1", "dup_group_id"] == g.loc["c1_train_good_near", "dup_group_id"]
    with pytest.raises(ValueError, match="c2"):
        find_duplicates(raw, idx, max_distance={"c1": 4})
    groups = pd.DataFrame({"category": ["a"] * 4 + ["b"] * 2,
                           "nn_distance": [100, 102, 6, 98, 16.0, 17.0]})
    assert suggest_thresholds(groups) == {"a": 24, "b": 4}
    assert suggest_thresholds(groups, ratio=0.5) == {"a": 49, "b": 8}
