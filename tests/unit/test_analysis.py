import math

from adapt_vision.experiments.analysis import (
    analyze,
    auc_norm,
    bootstrap_ci,
    holm,
    paired_differences,
    sign_flip_p,
)


def _c(step, decision, auroc, nominal):
    return {"step_index": step, "decision": decision, "auroc": auroc, "nominal_seconds": nominal}


def test_auc_norm_of_a_campaign_that_tries_nothing_is_the_baseline():
    assert auc_norm(0.8, [], 20.0) == 0.8


def test_curve_rises_only_after_the_cost_of_an_accepted_candidate_is_paid():
    # 0–5 sn: 0,8; 5–20 sn: 0,9 → (5·0,8 + 15·0,9)/20
    assert math.isclose(auc_norm(0.8, [_c(0, "accepted", 0.9, 5.0)], 20.0), 0.875)


def test_rejected_candidates_cost_budget_without_raising_the_curve():
    value = auc_norm(0.8, [_c(0, "rejected", 0.95, 10.0), _c(1, "accepted", 0.9, 5.0)], 20.0)
    assert math.isclose(value, (15 * 0.8 + 5 * 0.9) / 20)


def test_early_cheap_gain_beats_late_expensive_gain():
    early = auc_norm(0.8, [_c(0, "accepted", 0.9, 2.0)], 20.0)
    late = auc_norm(0.8, [_c(0, "accepted", 0.9, 18.0)], 20.0)
    assert early > late


def test_sign_flip_p_value_is_exact():
    assert sign_flip_p([0.1, 0.1, 0.1]) == 2 / 8  # yalnız (+++) ve (---) bu kadar uçta
    assert sign_flip_p([0.1, -0.1]) == 1.0


def test_holm_keeps_order_and_is_monotone():
    adjusted = holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adjusted == {"a": 0.03, "c": 0.06, "b": 0.06}


def test_bootstrap_ci_contains_the_mean_of_a_constant_sample():
    assert bootstrap_ci([0.02] * 9) == (0.02, 0.02)


def _campaign(policy, condition, seed, baseline, final, candidates):
    return {"id": f"{policy}-{condition}-{seed}", "policy": policy, "condition": condition,
            "seed": seed, "protocol_id": "p", "status": "completed",
            "baseline_auroc": baseline, "incumbent_auroc": final, "candidates": candidates,
            "accepted": sum(c["decision"] == "accepted" for c in candidates),
            "spent": {"nominal_seconds": sum(c["nominal_seconds"] for c in candidates)},
            "stop_reason": "x"}


def test_analyze_pairs_cells_and_marks_planned_comparisons():
    protocol = {"protocol_id": "p", "policies": ["fixed", "random", "rule", "dbade"],
                "conditions": ["clean", "blur_s1"], "seeds": [11],
                "budget": {"nominal_budget_seconds": 20.0},
                "metrics": {"primary": "auc_norm", "practical_difference": 0.005,
                            "primary_comparison": ["dbade", "fixed"],
                            "secondary_comparisons": [["dbade", "random"], ["dbade", "rule"]]}}
    campaigns = []
    for condition in protocol["conditions"]:
        campaigns.append(_campaign("dbade", condition, 11, 0.8, 0.9,
                                   [_c(0, "accepted", 0.9, 2.0)]))
        for policy in ("fixed", "random", "rule"):
            campaigns.append(_campaign(policy, condition, 11, 0.8, 0.9,
                                       [_c(0, "accepted", 0.9, 10.0)]))
    campaigns.append({**campaigns[0], "id": "x", "protocol_id": None})  # protokol dışı: sayılmaz
    report = analyze(campaigns, protocol)
    assert report["complete"] and report["completed_campaigns"] == 8
    main = report["confirmatory"][0]
    assert (main["a"], main["b"], main["role"], main["n_cells"]) == ("dbade", "fixed", "ana", 2)
    assert math.isclose(main["mean_difference"], 0.04) and main["wins"] == 2
    assert paired_differences(report["cells"], "dbade", "fixed", "gain") == [0.0, 0.0]


def test_report_renders_planned_and_exploratory_sections_with_confirmation():
    from adapt_vision.experiments.analysis import render_markdown

    protocol = {"protocol_id": "p", "category": "capsule", "not_run": {"B2_tpe": "kapsam dışı"},
                "policies": ["fixed", "random", "rule", "dbade"],
                "conditions": ["clean"], "seeds": [11, 12],
                "budget": {"nominal_budget_seconds": 20.0},
                "frozen": {"content_sha256": "a" * 64},
                "metrics": {"primary": "auc_norm", "practical_difference": 0.005,
                            "primary_comparison": ["dbade", "fixed"],
                            "secondary_comparisons": [["dbade", "random"], ["dbade", "rule"]]}}
    campaigns = [_campaign(policy, "clean", seed, 0.8, 0.9, [_c(0, "accepted", 0.9, cost)])
                 for seed in (11, 12)
                 for policy, cost in (("dbade", 2.0), ("fixed", 10.0), ("random", 10.0),
                                      ("rule", 10.0))]
    report = analyze(campaigns, protocol)
    confirmation = {"campaigns": {c["id"]: {"confirm_gain": 0.02, "n": 26} for c in campaigns}}
    text = render_markdown(report, confirmation, protocol)
    assert "## 2. Ön kayıtlı karşılaştırmalar" in text and "| ana |" in text
    assert "keşifsel" in text and "dev_confirm doğrulaması" in text
    assert "8 kampanyanın 8 tanesinde" in text and "B2_tpe" in text
