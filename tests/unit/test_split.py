from datetime import UTC, datetime

import pandas as pd
import pytest

from adapt_vision.data.split import allocate_counts, build_split
from adapt_vision.domain.enums import Split

NOW = datetime(2026, 11, 10, tzinfo=UTC)
R = {Split.DEV_SEARCH: 0.4, Split.DEV_CONFIRM: 0.2, Split.FINAL_TEST: 0.4}


@pytest.mark.parametrize("n,expected", [
    (10, (4, 2, 4)), (1, (1, 0, 0)), (3, (1, 1, 1)), (0, (0, 0, 0)), (7, (3, 1, 3)),
])
def test_allocate_counts_largest_remainder(n, expected):
    counts = allocate_counts(n, R)
    got = (counts[Split.DEV_SEARCH], counts[Split.DEV_CONFIRM], counts[Split.FINAL_TEST])
    assert got == expected
    assert sum(counts.values()) == n


def _fixture():
    rows, groups = [], []

    def add(aid, split, label, group=None):
        rows.append({"asset_id": aid, "category": "c1", "source_split": split,
                     "source_label": label, "top_label": "normal" if label == "good" else "anomaly",
                     "registered": True})
        groups.append({"asset_id": aid, "dup_group_id": group or f"grp_{aid}"})

    for i in range(6):
        add(f"tr{i}", "train", "good")
    for i in range(10):
        add(f"good{i}", "test", "good")
        add(f"crack{i}", "test", "crack")
    add("leak_train", "train", "good", group="grp_shared")
    add("leak_test", "test", "good", group="grp_shared")  # train ile tekrar grubu
    add("pair_a", "test", "scratch", group="grp_pair")
    add("pair_b", "test", "scratch", group="grp_pair")  # aynı grup → aynı bölme
    add("bad", "test", "crack")
    return pd.DataFrame(rows), pd.DataFrame(groups)


def _build(seed=42, **kw):
    idx, groups = _fixture()
    return build_split(idx, groups, split_id="split_t", dataset_version_id="ds_raw", seed=seed,
                       rules={"dedup_max_distance": 4}, now=NOW, quarantined=frozenset({"bad"}),
                       **kw)


def test_split_respects_groups_strata_and_exclusions():
    res = _build()
    sv = res.split
    assert set(sv.assets_in(Split.TRAIN)) == {f"tr{i}" for i in range(6)} | {"leak_train"}
    assert sv.split_of("pair_a") is sv.split_of("pair_b")
    assigned = {a.asset_id for a in sv.assignments}
    assert "bad" not in assigned and "leak_test" not in assigned
    assert set(res.excluded.reason) == {"quarantined", "cross_split_duplicate"}
    for label in ("good", "crack"):
        counts = res.summary[res.summary.source_label == label].set_index("split").n_images
        assert counts["dev_search"] == counts["final_test"] == 4 and counts["dev_confirm"] == 2


def test_split_is_deterministic_and_seed_sensitive():
    assert _build(seed=1).split == _build(seed=1).split
    assert _build(seed=1).split.assignments != _build(seed=2).split.assignments
    assert _build(seed=1).split.rules_hash != _build(seed=2).split.rules_hash


def test_train_must_be_normal_only():
    idx, groups = _fixture()
    idx.loc[idx.asset_id == "tr0", "top_label"] = "anomaly"
    with pytest.raises(ValueError, match="train"):
        build_split(idx, groups, split_id="s", dataset_version_id="d", seed=1, rules={}, now=NOW)
