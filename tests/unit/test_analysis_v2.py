"""protocol_v2 (DEC-015): çok ürünlü eşleştirme, küme düzeyi çıkarım, Monte Carlo testi."""

import math

from adapt_vision.experiments.analysis import (
    EXACT_LIMIT,
    analyze,
    paired_differences,
    render_markdown,
    sign_flip_p,
)
from adapt_vision.experiments.protocol import categories


def _campaign(policy, category, condition, seed, auc):
    return {"id": f"{policy}-{category}-{condition}-{seed}", "policy": policy,
            "category": category, "condition": condition, "seed": seed, "protocol_id": "p2",
            "status": "completed", "baseline_auroc": auc, "incumbent_auroc": auc,
            "candidates": [], "accepted": 0, "spent": {"nominal_seconds": 0.0},
            "stop_reason": "x"}


def _protocol(**extra):
    return {"protocol_id": "p2", "categories": ["capsule", "screw"],
            "policies": ["fixed", "random", "rule", "dbade"],
            "conditions": ["clean", "blur_s1"], "seeds": [11, 12, 13],
            "budget": {"nominal_budget_seconds": 20.0},
            "frozen": {"content_sha256": "b" * 64},
            "metrics": {"primary": "auc_norm", "practical_difference": 0.005,
                        "inference_unit": "cluster",
                        "primary_comparison": ["dbade", "fixed"],
                        "secondary_comparisons": [["dbade", "random"], ["dbade", "rule"]]},
            **extra}


def _campaigns(protocol, lift):
    rows = []
    for category in protocol["categories"]:
        for condition in protocol["conditions"]:
            for seed in protocol["seeds"]:
                for policy in protocol["policies"]:
                    base = 0.8 + 0.01 * seed - 0.1
                    rows.append(_campaign(policy, category, condition, seed,
                                          base + (lift(category, seed) if policy == "dbade"
                                                  else 0.0)))
    return rows


def test_v1_protocols_without_categories_list_keep_single_category():
    assert categories({"category": "capsule"}) == ["capsule"]
    assert categories({"categories": ["capsule", "wood"], "category": "x"}) == ["capsule", "wood"]


def test_cells_are_paired_within_the_same_product():
    protocol = _protocol()
    rows = _campaigns(protocol, lambda category, seed: 0.02 if category == "screw" else 0.0)
    report = analyze(rows, protocol)
    assert report["expected_campaigns"] == 2 * 4 * 2 * 3 and report["complete"]
    cell = paired_differences(report["cells"], "dbade", "fixed", "auc_norm", "cell")
    assert len(cell) == 12 and sorted(round(d, 6) for d in cell) == [0.0] * 6 + [0.02] * 6


def test_cluster_unit_averages_seeds_within_product_and_condition():
    protocol = _protocol()
    rows = _campaigns(protocol, lambda category, seed: 0.01 * (seed - 11))  # 0, .01, .02
    report = analyze(rows, protocol)
    main = report["confirmatory"][0]
    assert main["unit"] == "cluster" and main["n_cells"] == 4
    assert math.isclose(main["mean_difference"], 0.01)
    assert report["sensitivity"][0]["unit"] == "cell"
    assert report["sensitivity"][0]["n_cells"] == 12
    assert set(report["breakdown"]["by_category"]) == {"capsule", "screw"}


def test_monte_carlo_sign_flip_is_reproducible_and_never_zero():
    many = [0.01] * (EXACT_LIMIT + 4)
    p = sign_flip_p(many)
    assert p == sign_flip_p(many) and 0 < p < 1e-4
    noisy = [(-1) ** i * 0.01 for i in range(EXACT_LIMIT + 4)]
    assert sign_flip_p(noisy) > 0.5


def test_v2_report_names_products_and_decision():
    protocol = _protocol(decision_link=["DEC-015", "../decisions/x.md"],
                         report_title="D-BADE v2", reading_note="Küme birimi.")
    report = analyze(_campaigns(protocol, lambda c, s: 0.0), protocol)
    text = render_markdown(report, None, protocol)
    assert text.startswith("# D-BADE v2") and "capsule, screw" in text and "2 ürün ×" in text
    assert "[DEC-015]" in text and "| Küme |" in text and "Duyarlılık" in text
