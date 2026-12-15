"""Kendini Kanıtlayan Sistem (DEC-021 §B): rastgele denetim + her an geçerli e-süreci.

- **Denetim seçimi:** otomatik karar alan vaka, ``sha256("audit:" + vaka kimliği)`` değerine göre
  sabit bir olasılıkla (varsayılan %10) insan denetimine seçilir. Rastgele, tekrarlanabilir ve
  önceden bilinemez; karar yine otomatik verilir, denetim sonradan yapılır.
- **Denetim sonucu:** insan "Onayla" → model doğru (X = 0); "Reddet" → model yanlış (X = 1);
  "Ek kanıt" ya da inceleme yok → bekliyor.
- **E-süreci:** H₀: otomatik kararların hata oranı ≥ α. Eₜ = ∏ (1 + λ(α − Xₜ)), λ = c / (1 − α),
  c ∈ {0,5; 0,7; 0,9}; üçünün eşit ağırlıklı ortalaması. H₀ altında süpermartingal; Ville
  eşitsizliği gereği E ≥ 1/δ olduğu anda garanti verilir ve kanıta her an bakmak geçerlidir.

Bu modül torch yüklemez (API imajı torch'suzdur).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

AUDIT_RATE = 0.10
ALPHA = 0.01
DELTA = 0.05
BETS = (0.5, 0.7, 0.9)
LAB_EVIDENCE = Path("configs") / "certification" / "lab_evidence.json"
MAX_NEEDED = 100_000


def audit_selected(case_id: str, rate: float = AUDIT_RATE) -> bool:
    """Vaka rastgele denetime seçildi mi? (vaka kimliğinin özetiyle, tekrarlanabilir)"""
    digest = hashlib.sha256(f"audit:{case_id}".encode()).hexdigest()
    return int(digest[:16], 16) / float(16 ** 16) < rate


def _lambdas(alpha: float) -> list[float]:
    return [c / (1 - alpha) for c in BETS]


def wealth(outcomes: Iterable[int], alpha: float = ALPHA) -> list[float]:
    """Her bahis bileşeninin kanıtı (çarpım). ``outcomes``: 1 = hata, 0 = doğru."""
    lams = _lambdas(alpha)
    w = [1.0] * len(lams)
    for x in outcomes:
        w = [wi * (1 + lam * (alpha - x)) for wi, lam in zip(w, lams, strict=True)]
    return w


def evidence(outcomes: Iterable[int], alpha: float = ALPHA) -> float:
    """Karışım e-süreci: bileşenlerin eşit ağırlıklı ortalaması."""
    w = wealth(outcomes, alpha)
    return sum(w) / len(w)


def path(outcomes: Sequence[int], alpha: float = ALPHA, delta: float = DELTA) -> dict[str, Any]:
    """Akış boyunca kanıt; ilk garanti anı (E ≥ 1/δ) ve sonraki değer."""
    lams = _lambdas(alpha)
    w = [1.0] * len(lams)
    first = None
    peak = 1.0
    for t, x in enumerate(outcomes, start=1):
        w = [wi * (1 + lam * (alpha - x)) for wi, lam in zip(w, lams, strict=True)]
        e = sum(w) / len(w)
        peak = max(peak, e)
        if first is None and e >= 1 / delta:
            first = t
    return {"evidence": sum(w) / len(w), "first_certified_at": first, "peak": peak,
            "wealth": w}


def needed_clean(outcomes: Sequence[int], alpha: float = ALPHA, delta: float = DELTA) -> int | None:
    """Garanti için daha kaç hatasız denetim gerekir? (0 = zaten verildi)."""
    w = wealth(outcomes, alpha)
    target = 1 / delta
    if sum(w) / len(w) >= target:
        return 0
    grow = [1 + lam * alpha for lam in _lambdas(alpha)]
    for n in range(1, MAX_NEEDED + 1):
        w = [wi * g for wi, g in zip(w, grow, strict=True)]
        if sum(w) / len(w) >= target:
            return n
    return None


def load_lab(root: Path) -> dict[str, Any] | None:
    try:
        return json.loads((root / LAB_EVIDENCE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def status(lab_outcomes: Sequence[int], production: Sequence[int], pending: int,
           alpha: float = ALPHA, delta: float = DELTA, band: str | None = None,
           audit_rate: float = AUDIT_RATE) -> dict[str, Any]:
    """Garanti kartı için durum: laboratuvar + üretim denetimleri (bu sırayla)."""
    combined = list(lab_outcomes) + list(production)
    e = evidence(combined, alpha)
    needed = needed_clean(combined, alpha, delta)
    return {
        "target": {"alpha": alpha, "delta": delta, "band": band, "audit_rate": audit_rate},
        "lab": {"n": len(lab_outcomes), "errors": int(sum(lab_outcomes))},
        "production": {"n": len(production), "errors": int(sum(production)), "pending": pending,
                       "evidence": evidence(production, alpha)},
        "evidence": e, "threshold": 1 / delta, "certified": e >= 1 / delta,
        "needed_clean_audits": needed,
    }


def production_audits(session: Any) -> tuple[list[int], int]:
    """Üretim denetim sonuçları (ilk karar verici inceleme zamanına göre) ve bekleyen sayısı.

    Denetlenen vaka: yönlendirici kaydında ``audit`` doğru olan ve gerçekten otomatik karar
    alan (aynı işte ``auto_decided`` olayı olan) vaka. Sonuç: o olaydan sonraki ilk
    "Onayla" (0) ya da "Reddet" (1) incelemesi; "Ek kanıt" sonuç sayılmaz.
    """
    from sqlalchemy import select

    from adapt_vision.storage.models import AgentResult, Event, HumanReview

    audited = session.execute(
        select(AgentResult.case_id, Event.occurred_at)
        .join(Event, (Event.run_id == AgentResult.job_id) & (Event.event_type == "auto_decided"))
        .where(AgentResult.step == "triage",
               AgentResult.output["audit"].as_boolean().is_(True))).all()
    done: list[tuple[Any, int]] = []
    pending = 0
    for case_id, decided_at in audited:
        review = session.scalars(
            select(HumanReview).where(HumanReview.case_id == case_id,
                                      HumanReview.created_at >= decided_at,
                                      HumanReview.decision.in_(("approve", "reject")))
            .order_by(HumanReview.created_at).limit(1)).first()
        if review is None:
            pending += 1
        else:
            done.append((review.created_at, int(review.decision == "reject")))
    done.sort(key=lambda d: d[0])
    return [x for _, x in done], pending
