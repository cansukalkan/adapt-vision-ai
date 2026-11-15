from adapt_vision.domain.messages import (
    load_permissions,
    new_message_id,
    permission_gate,
    schema_gate,
)
from adapt_vision.office.layout import load_layout


def _raw(**changes):
    base = {"message_id": new_message_id(), "trace_id": "case_1", "case_id": "case_1",
            "role": "data_reliability", "proposed_action": "request_reanalysis_illum_norm",
            "hypotheses": ["görüntü karanlık"], "uncertainties": []}
    return {**base, **changes}


def test_valid_message_passes_both_gates():
    gate = schema_gate(_raw())
    assert gate.gate == "accepted" and gate.executable
    assert permission_gate(gate.message).gate == "accepted"


def test_one_correction_attempt_drops_unknown_fields_and_wraps_strings():
    gate = schema_gate(_raw(confidence=0.97, hypotheses="tek metin", message_id=None))
    assert gate.gate == "corrected" and gate.executable
    assert gate.message.hypotheses == ["tek metin"]
    assert any("confidence" in n for n in gate.notes)


def test_unfixable_message_falls_back_and_is_not_executable():
    gate = schema_gate(_raw(role="", trace_id=""))
    assert gate.gate == "fallback" and not gate.executable and gate.message is None


def test_out_of_catalog_action_is_denied():
    gate = schema_gate(_raw(proposed_action="delete_raw_data"))
    verdict = permission_gate(gate.message)
    assert verdict.gate == "rejected" and "öneremez" in verdict.notes[0]


def test_every_role_in_the_office_has_a_permission_entry_except_tools_and_later_roles():
    permissions = load_permissions()
    later = {"dbade_decision", "evidence_researcher", "maintenance_advisor"}
    for agent in load_layout().agents:
        if agent.role_id not in later:
            assert agent.role_id in permissions, agent.role_id
