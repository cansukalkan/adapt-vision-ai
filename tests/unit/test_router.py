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
    assert any(n["role_id"] == "dbade_decision" for n in plan.not_called)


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


# ---- DEC-018 §1: belirsizliğe göre yönlendirme -------------------------------------------------

def _analysis(score, threshold=1.0):
    return {"score": score, "decision_threshold": threshold,
            "threshold_source": "dev_search_youden",
            "normal_reference_max": 0.5}


def _classic(above):
    return {"above_reference": above}


def test_clear_case_far_from_the_boundary_with_agreeing_models_is_auto_decided():
    from adapt_vision.agents.router import triage

    out = triage(_analysis(2.0), _classic(True), {"status": "clear"}, [])
    assert out["route"] == "auto" and out["decision"] == "defect"
    out = triage(_analysis(0.4), _classic(False), {"status": "clear"}, [])
    assert out["route"] == "auto" and out["decision"] == "normal"


def test_near_boundary_disagreement_blur_and_insufficient_evidence_go_to_the_human():
    from adapt_vision.agents.router import triage

    assert triage(_analysis(1.10), _classic(True), {}, [])["route"] == "human"  # bant
    assert triage(_analysis(0.85), _classic(False), {}, [])["route"] == "human"  # bant ucu
    disagree = triage(_analysis(2.0), _classic(False), {}, [])
    assert disagree["route"] == "human" and "çelişiyor" in disagree["reasons"][0]
    assert triage(_analysis(2.0), _classic(True), {"status": "insufficient_evidence"},
                  [])["route"] == "human"
    assert triage(_analysis(2.0), _classic(True), {}, ["blur_warning"])["route"] == "human"
    assert triage(_analysis(2.0), _classic(True), {}, [], enabled=False)["route"] == "human"
    # DEC-019 R1b: kalite uyarısı ve yakın tekrar da insana gönderir
    dark = triage(_analysis(2.0), _classic(True), {}, ["underexposed"])
    assert dark["route"] == "human" and "çok karanlık" in dark["reasons"][0]
    assert triage(_analysis(0.3), _classic(False), {}, ["low_contrast"])["route"] == "human"
    copy = triage(_analysis(0.3), _classic(False), {}, [], duplicate=True)
    assert copy["route"] == "human" and "yakın kopyası" in copy["reasons"][0]
    assert triage(_analysis(0.3), _classic(False), {}, [])["route"] == "auto"


def test_image_guard_flags_send_the_case_to_the_human():
    """DEC-022 R1d: Görüntü Bekçisi bayrağı ya da bekçi hatası vakayı insana gönderir."""
    from adapt_vision.agents.router import triage

    clear = (_analysis(0.3), _classic(False), {}, [])
    assert triage(*clear, guard={"checked": True, "flags": []})["route"] == "auto"
    assert triage(*clear, guard=None)["route"] == "auto"
    odd = triage(*clear, guard={"checked": True, "flags": ["ood"]})
    assert odd["route"] == "human" and "normal çekimlerine benzemiyor" in odd["reasons"][0]
    memo = triage(*clear, guard={"checked": True, "flags": ["memorized"]})
    assert memo["route"] == "human" and "eğitim görüntüsüne fazla yakın" in memo["reasons"][0]
    broken = triage(*clear, guard={"checked": False, "flags": ["error"]})
    assert broken["route"] == "human" and "denetleyemedi" in broken["reasons"][0]
    assert "R1d" in odd["rule"]
