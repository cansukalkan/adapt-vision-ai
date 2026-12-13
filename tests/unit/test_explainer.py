"""Açıklama ajanı (DEC-019 §3): kararı vermez; şablon varsayılan, LLM isteğe bağlı."""

from __future__ import annotations

import json
from types import SimpleNamespace

from adapt_vision.agents import explainer


def _facts(score=2.0, threshold=1.0, **kw):
    return explainer.facts_for("zipper", score, threshold,
                               {"grid_max_position": [2, 30], "grid_shape": [32, 32]}, **kw)


def test_template_is_deterministic_turkish_and_names_the_hot_region():
    f = _facts(triage={"route": "auto", "reasons": ["Oran 2,00"]})
    text = explainer.template_text(f)
    assert text == explainer.template_text(f)
    assert "fermuar" in text and "kusurlu" in text and "sağ üst köşesi" in text
    assert "kararı değiştirmez" in text


def test_routed_case_explains_why_the_human_decides():
    f = _facts(1.05, 1.0, quality_flags=["underexposed"],
               triage={"route": "human", "reasons": ["Oran 1,05, sınıra yakın."]})
    text = explainer.template_text(f)
    assert "eşiğe çok yakın" in text and "çok karanlık" in text
    assert "karar sana bırakıldı" in text and "sınıra yakın" in text


def test_facts_carry_only_numbers_and_labels():
    f = _facts()
    payload = json.dumps(f, ensure_ascii=False)
    assert "png" not in payload and "/" not in payload and "raw" not in payload
    assert set(f) == {"category", "category_tr", "score", "threshold", "ratio", "decision",
                      "hot_region", "quality_flags", "route", "route_reasons", "verdict"}


def test_default_is_template_and_never_an_input_to_the_decision():
    out = explainer.explain(_facts())
    assert out["source"] == "template" and out["decision_input"] is False


class _FakeClient:
    def __init__(self, text="Model kusur buldu.", stop="end_turn", fail=False):
        self.sent = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))
        self.text, self.stop, self.fail = text, stop, fail

    def _create(self, **kwargs):
        if self.fail:
            raise ConnectionError("ağ yok")
        self.sent.append(kwargs)
        return SimpleNamespace(stop_reason=self.stop,
                               content=[SimpleNamespace(type="text", text=self.text)])


def test_llm_backend_sends_only_the_facts_and_returns_text():
    client = _FakeClient()
    f = _facts()
    out = explainer.explain(f, use_llm=True, client=client)
    assert out["source"] == "llm" and out["text"] == "Model kusur buldu."
    assert out["facts"]["decision"] == f["decision"]  # karar değişmez
    sent = client.sent[0]
    assert sent["model"] == explainer.LLM_MODEL
    content = sent["messages"][0]["content"]
    assert json.dumps(f, ensure_ascii=False, sort_keys=True) in content
    assert not any(isinstance(m["content"], list) for m in sent["messages"])  # görüntü yok


def test_llm_errors_and_refusals_fall_back_to_the_template():
    for client in (_FakeClient(fail=True), _FakeClient(stop="refusal"), _FakeClient(text="")):
        out = explainer.explain(_facts(), use_llm=True, client=client)
        assert out["source"] == "template" and "şablon" in out["note"]
