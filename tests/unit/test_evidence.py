from adapt_vision.evidence.claims import (
    attach_evidence,
    build_claims,
    check_claims,
    maintenance_advice,
)
from adapt_vision.evidence.search import EvidenceIndex, Passage, default_index, tokenize


def _case(**changes):
    base = {"score": 9.0, "reference": 7.0, "above": True, "score_result_ids": ["res_1"],
            "flags": [], "verdict": "clear"}
    return {**base, **changes}


def test_collection_has_only_cc0_metadata_passages_with_locations():
    index = default_index()
    assert len(index.passages) >= 25
    assert {p.license for p in index.passages} == {"CC0-1.0"}
    assert all(p.location.startswith("özet") and p.url.startswith("https://arxiv.org/")
               for p in index.passages)


def test_search_returns_nothing_rather_than_inventing_a_source():
    assert default_index().search("hydraulic pump vibration bearing temperature") == []


def test_method_claim_is_supported_by_a_memory_bank_passage():
    claims = attach_evidence(build_claims(_case()), default_index().search)
    method = next(c for c in claims if c["claim_id"] == "c_method")
    assert method["evidence"][0]["passage_id"] == "arxiv_2106_08265#abs5"


def test_lighting_claim_cites_the_lighting_passage_and_blur_claim_stays_unsupported():
    claims = attach_evidence(build_claims(_case(flags=["underexposed", "blur_warning"])),
                             default_index().search)
    report = check_claims(claims)
    lighting = next(c for c in claims if c["claim_id"] == "c_lighting")
    assert lighting["evidence"][0]["passage_id"] == "arxiv_2503_21622#abs6"
    assert report["unsupported"] == ["c_blur"]  # koleksiyonda bulanıklık kanıtı yok
    assert report["supported"] == report["total"] - 1


def test_measured_claim_needs_a_tool_result():
    report = check_claims(build_claims(_case(score_result_ids=[])))
    assert "c_score" in report["unsupported"]


def test_maintenance_advice_is_a_recommendation_not_a_command():
    advice = maintenance_advice("insufficient_evidence", True, ["underexposed"])
    assert advice["priority"] == "orta" and advice["proposed_action"] == "none"
    assert "tekrar çekim" in advice["advice"]
    assert maintenance_advice("clear", True, [])["priority"] == "yüksek"
    assert maintenance_advice("clear", False, [])["priority"] == "düşük"


def test_tokenizer_drops_stopwords_and_plural_s():
    assert tokenize("The defects of images") == ["defect", "image"]
    index = EvidenceIndex([Passage("p1", "s", "t", "u", "özet", "memory bank of patches",
                                   "CC0-1.0")])
    assert index.search("memory bank", min_score=0.1)[0]["matched_terms"] == ["bank", "memory"]
