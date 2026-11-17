"""Hakem (Judge): vakanın tamamlanma kriterlerini (DoD) bağımsız denetler (DEC-011 §10).

LLM yoktur; kurallar koddadır. Hakem başka ajanların özetine güvenmez, kaynak kayıtlara bakar:
araç sonuçları, saklanan mesajların imzası, eser dosyalarının özeti ve olay akışı.

Kritik bir kriter geçmezse vaka "insan onayına hazır" sayılmaz: İnsan Onay Masası'na
"ek kanıt gerekli" durumuyla gider. Son karar yine insanındır.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from adapt_vision.agents import router
from adapt_vision.agents.validator import _notes_for
from adapt_vision.domain import a2a
from adapt_vision.domain.security import KeyStore
from adapt_vision.files import sha256_file
from adapt_vision.storage.models import AgentMessageRow, AgentResult, Event

JUDGE_VERSION = "judge_dod_v1"


class JudgeCheck(BaseModel):
    id: str
    title: str
    ok: bool
    critical: bool
    detail: str


class JudgeReport(BaseModel):
    """Hakem raporu sözleşmesi (contracts/judge_report.schema.json)."""

    version: str
    passed: bool
    score: float = Field(ge=0, le=1)
    checks: list[JudgeCheck]
    critical_failed: list[str]


def _check(checks: list[dict[str, Any]], check_id: str, title: str, ok: bool, detail: str,
           critical: bool = True) -> None:
    checks.append({"id": check_id, "title": title, "ok": bool(ok), "critical": critical,
                   "detail": detail})


def judge_case(session: Session, job_id: str, trace_id: str, planned: list[str],
               done: dict[str, dict[str, Any]], keystore: KeyStore,
               project_root: Path) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    results = {r.step: r for r in session.scalars(
        select(AgentResult).where(AgentResult.job_id == job_id))}

    # 1. Zorunlu ve planlanan adımlar tamamlandı mı?
    missing = [s for s in planned if s not in results or results[s].status != "completed"]
    _check(checks, "steps", "Planlanan bütün adımlar tamamlandı", not missing,
           f"{len(planned) - len(missing)}/{len(planned)} adım"
           + (f"; eksik: {', '.join(missing)}" if missing else ""))

    # 2. Mesajlar kapıdan geçti mi ve saklanan imzalar hâlâ doğrulanıyor mu?
    messages = list(session.scalars(select(AgentMessageRow).where(
        AgentMessageRow.job_id == job_id)))
    bad_gate = [m.step for m in messages if m.gate not in ("accepted", "corrected")]
    _check(checks, "gates", "Bütün ajan mesajları şema ve izin kapısından geçti", not bad_gate,
           f"{len(messages)} mesaj" + (f"; geçemeyen: {', '.join(bad_gate)}" if bad_gate else ""))
    failed_sig = [m.step for m in messages if not keystore.verify(m.body).ok]
    _check(checks, "signatures", "Saklanan mesaj imzaları yeniden doğrulandı (Ed25519)",
           not failed_sig and bool(messages),
           f"{len(messages) - len(failed_sig)}/{len(messages)} imza geçerli"
           + (f"; geçersiz: {', '.join(failed_sig)}" if failed_sig else ""))

    # 3. Eserler (ısı haritası, bindirme) kayıttaki özetle aynı mı?
    artifacts = done.get("lineage", {}).get("artifacts", [])
    changed = [a["uri"] for a in artifacts if not (project_root / a["uri"]).is_file()
               or sha256_file(project_root / a["uri"]) != a["sha256"]]
    _check(checks, "lineage", "Eser dosyaları kayıttaki özetle birebir aynı",
           bool(artifacts) and not changed,
           f"{len(artifacts)} dosya" + (f"; değişmiş/eksik: {', '.join(changed)}" if changed
                                         else ""))

    # 4. Karar tutarlılığı: skor–sınır ilişkisi Denetçi'nin konumuyla aynı mı?
    vision = done.get("vision", {})
    verdict = done.get("validate", {}).get("verdict", {})
    if vision.get("score") is not None:
        above = vision["score"] > router.boundary(vision)
        expected = "above" if above else "within"
        _check(checks, "decision", "Skor, karar sınırı ve Denetçi kararı tutarlı",
               verdict.get("reference_position") == expected,
               f"skor {vision['score']:.4f} · {router.boundary_label(vision)} "
               f"{router.boundary(vision):.4f} → {expected}; Denetçi "
               f"{verdict.get('reference_position')}")

    # 5. Ölçülen iddia dayanaklı mı? (literatür iddiası eksikse uyarı, kritik değil)
    claims = done.get("claim_check", {})
    unsupported = claims.get("unsupported", [])
    _check(checks, "measured_claim", "Ölçülen skor iddiası araç sonucuna dayanıyor",
           "c_score" not in unsupported and claims.get("total", 0) > 0,
           f"{claims.get('supported', 0)}/{claims.get('total', 0)} iddia dayanaklı")
    literature_missing = [c for c in unsupported if c != "c_score"]
    _check(checks, "literature", "Literatür iddialarının kaynağı var", not literature_missing,
           "eksik: " + ", ".join(literature_missing) if literature_missing else "hepsi kaynaklı",
           critical=False)

    # 6. Doğru sınırlılık notları eklendi mi?
    notes = done.get("validate", {}).get("notes", [])
    expected_notes = _notes_for(vision.get("threshold_source"))
    _check(checks, "notes", "Sınırlılık notları eşik kaynağına uygun", notes == expected_notes,
           f"{len(notes)} not; eşik kaynağı {vision.get('threshold_source') or 'normal referans'}")

    # 7. A2A görev yaşam döngüsünde kuraldışı geçiş var mı?
    events = list(session.scalars(select(Event).where(Event.trace_id == trace_id)
                                  .order_by(Event.seq)))
    tasks, violations = a2a.tasks_from_events(events)
    _check(checks, "a2a", "Görev devirleri yaşam döngüsü kurallarına uyuyor", not violations,
           f"{len(tasks)} görev" + (f"; ihlal: {violations[0]}" if violations else ""))

    critical_failed = [c["id"] for c in checks if c["critical"] and not c["ok"]]
    passed = sum(c["ok"] for c in checks)
    report = JudgeReport(version=JUDGE_VERSION, passed=not critical_failed,
                         score=round(passed / len(checks), 3), checks=checks,
                         critical_failed=critical_failed)
    return report.model_dump()  # sözleşmeye uymayan rapor burada hata verir
