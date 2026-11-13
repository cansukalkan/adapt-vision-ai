from datetime import UTC, datetime, timedelta

import pytest

from adapt_vision.agents.bus import AgentRegistry, MessageBus, envelope
from adapt_vision.agents.roles import make_card
from adapt_vision.agents.routing import TagGraph
from adapt_vision.agents.security import (
    KeyStore,
    TokenVerifier,
    envelope_verifier,
    issue_token,
    public_key_text,
    sign_approval,
    sign_envelope,
    verify_approval,
    verify_envelope,
)
from adapt_vision.agents.tools import ToolGateway, ToolRegistry, ToolSpec
from adapt_vision.domain.agents import ToolCall
from adapt_vision.domain.errors import AdaptError, ErrorCode
from tests.fixtures.experiments import ROOT
from tests.unit.test_tools import Args, Out

GRAPH = TagGraph.load(ROOT / "configs" / "agents" / "tag_graph_v1.json")
NOW = datetime.now(UTC)


def _cards(ks):
    return (ks.card(make_card("supervisor", ("orchestrate.route",), "none", "x", "y")),
            ks.card(make_card("planner", ("plan.experiment",), "none", "x", "y")))


def _denied(fn):
    with pytest.raises(AdaptError) as err:
        fn()
    assert err.value.code is ErrorCode.PERMISSION_DENIED


def test_envelope_signature_roundtrip_tamper_and_key_persistence(tmp_path):
    """ADR-011 §7: kanonik JSON üzerinden imza; değiştirilmiş mesaj ve yanlış anahtar reddedilir."""
    ks = KeyStore(tmp_path / "keys")
    sup, planner = _cards(ks)
    env = envelope(planner, sup.id, kind="request", case_id="c1", trace_id="t1")
    signed = sign_envelope(env, ks.private_key(planner.id))
    assert verify_envelope(signed, planner) and not verify_envelope(env, planner)
    assert not verify_envelope(signed.model_copy(update={"payload": {"x": 1}}), planner)
    assert not verify_envelope(signed, sup)
    assert KeyStore(tmp_path / "keys").card(planner).public_key == planner.public_key


def test_bus_rejects_unsigned_messages_with_verifier(tmp_path):
    ks = KeyStore(tmp_path / "keys")
    reg = AgentRegistry()
    sup, planner = _cards(ks)
    reg.register(sup)
    reg.register(planner)
    bus = MessageBus(reg, GRAPH, verifier=envelope_verifier(reg))
    env = envelope(planner, sup.id, kind="request", case_id="c1", trace_id="t1")
    bus.send(sign_envelope(env, ks.private_key(planner.id)))
    _denied(lambda: bus.send(env))


def test_capability_token_scopes_tools_subject_expiry_and_issuer(tmp_path):
    """needs §20 / ADR-011 §7: kısa ömürlü, kapsamlı yetki; süreç içinde olmak güven vermez."""
    ks = KeyStore(tmp_path / "keys")
    key = ks.private_key("supervisor.v1")
    token, claims = issue_token(key, issuer="supervisor.v1", subject="planner.v1",
                                tools=("action_catalog",), case_id="c1", now=NOW)
    verifier = TokenVerifier(public_key_text(key), issuer="supervisor.v1")
    verifier.check(token, tool="action_catalog", subject="planner.v1")
    assert claims.tools == ("action_catalog",) and claims.expires_at > NOW
    _denied(lambda: verifier.check(token, tool="quality_signal", subject="planner.v1"))
    _denied(lambda: verifier.check(token, tool="action_catalog", subject="judge.v1"))
    _denied(lambda: verifier.check(None, tool="action_catalog", subject="planner.v1"))
    old, _ = issue_token(key, issuer="supervisor.v1", subject="planner.v1",
                         tools=("action_catalog",), case_id="c1", now=NOW - timedelta(hours=1))
    _denied(lambda: verifier.check(old, tool="action_catalog", subject="planner.v1"))
    forged, _ = issue_token(ks.private_key("planner.v1"), issuer="supervisor.v1",
                            subject="planner.v1", tools=("action_catalog",), case_id="c1",
                            now=NOW)
    _denied(lambda: verifier.check(forged, tool="action_catalog", subject="planner.v1"))


def test_gateway_requires_a_valid_token_when_verifier_is_set(tmp_path):
    key = KeyStore(tmp_path / "keys").private_key("supervisor.v1")
    reg = ToolRegistry()
    reg.register(ToolSpec("double", "iki kat", Args, lambda a: Out(y=2 * a.x)))
    gw = ToolGateway(reg, {"planner": frozenset({"double"})},
                     token_verifier=TokenVerifier(public_key_text(key), issuer="supervisor.v1"))
    token, _ = issue_token(key, issuer="supervisor.v1", subject="planner.v1", tools=("double",),
                           case_id="c1", now=NOW)

    def call(tok):
        return gw.call(ToolCall(call_id="c", tool="double", arguments={"x": 2},
                                caller="planner.v1", capability_token=tok),
                       caller_role="planner", trace_id="t")

    assert call(token).ok
    missing = call(None)
    assert not missing.ok and missing.error["code"] == "PERMISSION_DENIED"


def test_signed_approval_carries_artifact_hash_and_detects_tamper(tmp_path):
    """needs §20: onay kaydı karar sahibi, kapsam ve artefakt hash'ini imzalı taşır."""
    key = KeyStore(tmp_path / "keys").private_key("po")
    record = sign_approval({"decision": "promote", "artifact_sha256": "a" * 64}, key,
                           signer="po")
    public = public_key_text(key)
    assert verify_approval(record, expected_public=public)
    tampered = {**record, "payload": {**record["payload"], "decision": "rollback"}}
    assert not verify_approval(tampered, expected_public=public)
    other = public_key_text(KeyStore(tmp_path / "keys").private_key("baska"))
    assert not verify_approval(record, expected_public=other)
    with pytest.raises(ValueError):
        sign_approval({"decision": "promote"}, key, signer="po")
