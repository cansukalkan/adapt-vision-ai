"""İmzalı ajan mesajları (DEC-011 §7)."""

import pytest

from adapt_vision.domain.security import KeyStore, canonical

BODY = {"message_id": "msg_000000000001", "trace_id": "case_1", "role": "patch_matcher",
        "proposed_action": "none", "hypotheses": ["skor yüksek"], "note": "Şekil ğüşiöç"}


@pytest.fixture
def store(tmp_path):
    keys = KeyStore(tmp_path / "keys")
    assert keys.ensure(["patch_matcher", "router"]) == ["patch_matcher", "router"]
    return keys


def test_signed_message_verifies_and_keys_are_reused(store, tmp_path):
    signed = store.sign("patch_matcher", BODY)
    assert store.verify(signed).ok
    again = KeyStore(tmp_path / "keys")  # diskten yeniden yükleme
    assert again.ensure(["patch_matcher"]) == []
    assert again.verify(signed).ok


def test_tampering_unsigned_and_wrong_role_are_rejected(store):
    signed = store.sign("patch_matcher", BODY)
    tampered = {**signed, "proposed_action": "block_case"}
    assert not store.verify(tampered).ok
    assert "değişmiş" in store.verify(tampered).note
    assert store.verify(BODY).note == "imza yok"
    impersonated = {**signed, "role": "router"}  # başka rol adına
    assert not store.verify(impersonated).ok
    unknown = {**store.sign("patch_matcher", BODY), "role": "ghost"}
    assert "açık anahtar yok" in store.verify(unknown).note


def test_rotation_invalidates_old_signatures(store):
    old = store.sign("router", {**BODY, "role": "router"})
    old_id = old["signature"]["key_id"]
    new_id = store.rotate("router")
    assert new_id != old_id
    assert not store.verify(old).ok
    assert old_id in store.public_keys()["router"]["retired"]
    assert store.verify(store.sign("router", {**BODY, "role": "router"})).ok


def test_canonical_form_ignores_key_order_and_signature():
    a = canonical({"b": 1, "a": "ç", "signature": {"x": 1}})
    b = canonical({"a": "ç", "b": 1})
    assert a == b == '{"a":"ç","b":1}'.encode()


def test_signed_schema_gate_checks_signature_before_schema(store):
    from adapt_vision.domain.messages import signed_schema_gate

    signed = store.sign("patch_matcher", BODY)
    gate, note = signed_schema_gate(signed, store)
    assert gate.gate == "accepted" and note == "patch_matcher: imza doğrulandı"
    assert gate.executable and gate.message.signature is not None
    tampered = {**signed, "hypotheses": ["başka bir şey"]}
    rejected, _ = signed_schema_gate(tampered, store)
    assert rejected.gate == "rejected" and rejected.message is None
    assert "imza kapısı" in rejected.notes[0]
    unsigned, _ = signed_schema_gate(BODY, store)
    assert unsigned.gate == "rejected"
