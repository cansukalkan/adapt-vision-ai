from adapt_vision.agents.router import (
    MAX_OPTIONAL_ACTIVATIONS,
    Plan,
    plan_after_vision,
    verdict,
    within_budget,
)


def test_clean_clear_case_calls_no_extra_expert_and_explains_why():
    plan = plan_after_vision([], ratio=2.3)
    assert plan.route == "standart" and plan.optional_steps == []
    assert any(n["role_id"] == "failure_analyst" for n in plan.not_called)
    assert any(n["role_id"] == "evidence_researcher" for n in plan.not_called)


def test_exposure_flag_triggers_reanalysis_with_illumination_normalisation():
    plan = plan_after_vision(["underexposed"], ratio=3.0)
    assert plan.route == "kalite"
    assert [s for s, _ in plan.optional_steps] == ["reanalysis_features", "reanalysis_match",
                                                   "reanalysis"]
    assert plan.proposed == ["request_reanalysis_illum_norm"]


def test_blur_has_no_permitted_fix_and_is_marked_uncertain():
    plan = plan_after_vision(["blur_warning"], ratio=0.4)
    assert plan.route == "kalite" and plan.optional_steps == []


def test_score_near_the_reference_asks_failure_analyst_for_a_second_opinion():
    plan = plan_after_vision([], ratio=1.05)
    assert plan.route == "belirsiz"
    assert plan.optional_steps == [("second_opinion", "failure_analyst")]
    assert plan.called == ["failure_analyst"]


def test_routes_combine_and_stay_within_budget():
    plan = plan_after_vision(["low_contrast"], ratio=0.9)
    assert plan.route == "kalite+belirsiz" and len(plan.optional_steps) == 4
    assert within_budget(plan)[0]
    huge = Plan(route="x", optional_steps=[("s", "r")] * (MAX_OPTIONAL_ACTIVATIONS + 1))
    assert not within_budget(huge)[0]
    assert not within_budget(plan, reanalyses_done=2)[0]


def test_disagreeing_analyses_give_insufficient_evidence_not_a_verdict():
    primary = {"score": 8.0, "normal_reference_max": 7.5}
    clear = verdict(primary, None, {"above_reference": True}, [])
    assert clear["status"] == "clear" and clear["reference_position"] == "above"
    conflict = verdict(primary, None, {"above_reference": False}, [])
    assert conflict["status"] == "insufficient_evidence" and conflict["request"]
