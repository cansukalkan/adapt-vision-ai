from adapt_vision.experiments.report import pilot_table, render_markdown


def _camp(id_, policy, condition, created, status="completed", base=0.8, best=0.85):
    return {"id": id_, "policy": policy, "policy_label": policy.upper(), "category": "capsule",
            "condition": condition, "seed": 0, "status": status, "baseline_auroc": base,
            "baseline_clean_auroc": 0.85, "incumbent_auroc": best, "incumbent_clean_auroc": 0.86,
            "accepted": 1, "candidate_count": 2, "spent": {"wall_seconds": 30.0},
            "stop_reason": "Aday sınırı", "created_at": created,
            "candidates": [{"step_index": 0, "label": "Çözünürlük 320", "auroc": best,
                            "delta": best - base, "clean_auroc": 0.86, "wall_seconds": 12.0,
                            "decision": "accepted", "reason": "ok"}]}


def test_latest_completed_campaign_per_cell_in_policy_order():
    rows = pilot_table([_camp("a", "rule", "clean", "1"), _camp("b", "fixed", "blur_s1", "2"),
                        _camp("c", "rule", "clean", "3", best=0.9),
                        _camp("d", "rule", "clean", "4", status="paused")])
    assert [r["id"] for r in rows] == ["b", "c"]


def test_markdown_states_the_single_seed_warning_and_gains():
    text = render_markdown([_camp("a", "fixed", "clean", "1")], "capsule")
    assert "tek seed" in text and "+0.050" in text and "Çözünürlük 320" in text
