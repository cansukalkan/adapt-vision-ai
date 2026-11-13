"""İddia–kanıt doğrulaması (FR-16; needs §10 Validation; ADR-011 §10).

Denetim sözcükseldir, anlam çıkarımı (entailment) yapmaz. İddianın içerik sözcüklerinin en az
`min_overlap` oranı atıf yapılan pasajlarda geçmelidir. Kanıtı olmayan iddia `no_evidence`
olarak işaretlenir ve çekimserliğe gider; olmayan pasaja atıf `unsupported` sayılır. Anlamsal
tutarlılık Judge'ın LLM aşamasındadır.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from adapt_vision.domain.base import DomainModel
from adapt_vision.evidence.store import EvidenceStore, tokens

STOP = frozenset({
    "ve", "veya", "ile", "bir", "bu", "şu", "da", "de", "için", "gibi", "olarak", "olabilir",
    "daha", "çok", "en", "ya", "ki", "ne", "mi", "her", "hem", "ama", "ancak", "the", "and",
    "or", "of", "to", "in", "is", "are", "be", "on", "for", "with"})


class ClaimCheck(DomainModel):
    claim_id: str
    status: Literal["supported", "unsupported", "no_evidence"]
    evidence_ids: tuple[str, ...] = ()
    overlap: float = 0.0


def content_words(text: str) -> set[str]:
    return {t for t in tokens(text) if t not in STOP and not t.isdigit()}


def verify_claim(claim_id: str, claim: str, evidence_ids: Sequence[str], store: EvidenceStore, *,
                 min_overlap: float = 0.2) -> ClaimCheck:
    ids = tuple(dict.fromkeys(evidence_ids))
    if not ids:
        return ClaimCheck(claim_id=claim_id, status="no_evidence")
    found = store.get(ids)
    if len(found) != len(ids):
        return ClaimCheck(claim_id=claim_id, status="unsupported", evidence_ids=ids)
    words = content_words(claim)
    support = set().union(*(content_words(p.text) for p in found))
    overlap = len(words & support) / len(words) if words else 0.0
    status = "supported" if overlap >= min_overlap else "unsupported"
    return ClaimCheck(claim_id=claim_id, status=status, evidence_ids=ids, overlap=overlap)
