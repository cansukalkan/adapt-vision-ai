"""v3 (DEC-010) vaka zinciri: karar sınırı, notlar, API görünümü ve kayıt özeti."""

import json
from types import SimpleNamespace

import numpy as np

from adapt_vision.agents import router
from adapt_vision.agents.validator import (
    CALIBRATED_NOTES,
    OPERATIONAL_NOTES,
    STANDARD_NOTES,
    _notes_for,
)
from adapt_vision.evidence.claims import build_claims
from adapt_vision.interfaces.routes_cases import _analysis
from adapt_vision.vision.registry import patchcore_content_sha256

V1 = {"score": 9.0, "normal_reference_max": 8.0}
V3 = {"score": 0.6, "normal_reference_max": 0.7, "decision_threshold": 0.5,
      "threshold_source": "dev_search_youden"}


def test_boundary_uses_calibrated_threshold_only_when_present():
    assert router.boundary(V1) == 8.0
    assert router.boundary(V3) == 0.5  # normal referans 0,7 olsa da karar eşiği 0,5
    assert router.boundary_label(V1) == "normal referans aralığı"
    assert router.boundary_genitive(V3) == "karar eşiğinin"
    assert router.below_word(V1) == "içinde" and router.below_word(V3) == "altında"


def test_verdict_side_follows_threshold():
    result = router.verdict({**V3, "model_name": "PatchCore (v3)"}, None, None, [])
    assert result["reference_position"] == "above"
    assert result["sides"] == {"PatchCore (v3)": True}
    assert router.verdict(V1, None, None, [])["sides"] == {"MobileNetV3": True}


def test_notes_depend_on_threshold_source():
    assert _notes_for(None) is STANDARD_NOTES
    assert _notes_for("normal_reference_max") is STANDARD_NOTES
    assert _notes_for("dev_search_youden") is CALIBRATED_NOTES
    assert _notes_for("dev_search_youden_operational") is OPERATIONAL_NOTES
    assert "kalibre edilmedi" in STANDARD_NOTES[1]
    assert "kalibre edildi" in CALIBRATED_NOTES[1]


def test_score_claim_wording():
    base = {"score": 0.4, "reference": 0.5, "above": False, "score_result_ids": []}
    v1 = build_claims(base)[0]["text_tr"]
    v3 = build_claims({**base, "reference_genitive": "karar eşiğinin",
                       "below_word": "altında"})[0]["text_tr"]
    assert v1 == "Skor 0.40, normal referans aralığının içinde (≤ 0.50)."
    assert v3 == "Skor 0.40, karar eşiğinin altında (≤ 0.50)."


def _prediction(details):
    return SimpleNamespace(id="pred_1", score=0.6, normal_reference_max=0.7, details=details,
                           heatmap_uri=None, overlay_uri=None, model_version="m",
                           created_at="2026-11-17T00:00:00Z")


def test_case_view_v1_unchanged_and_v3_has_decision():
    v1 = _analysis(_prediction({}), None)
    assert v1.decision_threshold == 0.7 and v1.reference_position == "within"
    assert v1.predicted_defect is None  # kalibre edilmemiş modelde karar iddia edilmez
    v3 = _analysis(_prediction({"decision_threshold": 0.5, "threshold_source":
                                "dev_search_youden", "model_metrics": {"dev_confirm": {}}}),
                   None)
    assert v3.reference_position == "above" and v3.predicted_defect is True
    assert v3.ratio_to_reference == 1.2 and v3.model_metrics == {"dev_confirm": {}}


def test_patchcore_content_hash_ignores_zip_timestamps(tmp_path):
    memory = np.arange(12, dtype=np.float16).reshape(3, 4)
    refs = np.array([0.1, 0.2])
    meta = np.array(json.dumps({"k": 1}))
    a, b = tmp_path / "a.npz", tmp_path / "b.npz"
    np.savez(a, memory=memory, reference_scores=refs, meta=meta)
    np.savez(b, memory=memory, reference_scores=refs, meta=meta)
    assert patchcore_content_sha256(a) == patchcore_content_sha256(b)
    np.savez(b, memory=memory + 1, reference_scores=refs, meta=meta)
    assert patchcore_content_sha256(a) != patchcore_content_sha256(b)
