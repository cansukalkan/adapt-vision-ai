"""Veri tabanı işlemleri: demo verisini kaydetme, vaka ve olay yazma/okuma.

Fonksiyonlar dışarıdan verilen ``Session`` içinde çalışır; commit/rollback
kararını çağıran (``session_scope``) verir. Böylece "vaka + olayı" tek bir
transaction'da yazılır: biri başarısız olursa ikisi de kaydedilmez.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from adapt_vision.domain.errors import AppError, ErrorCode, not_found
from adapt_vision.storage.events import (  # noqa: F401 - API bu adlarla kullanır
    append_event,
    last_event_seq,
    list_events_after,
)
from adapt_vision.storage.models import Asset, Case, Source


@dataclass(frozen=True)
class SeedReport:
    inserted: int
    skipped: int


def asset_id_for(sha256: str) -> str:
    return f"ast_{sha256[:16]}"


def group_id_for(sha256: str) -> str:
    """split taslağındaki grup kimliğiyle aynı kural."""
    return f"grp_{sha256[:16]}"


def seed_fixtures(session: Session, index: dict[str, Any], source: dict[str, Any]) -> SeedReport:
    """Demo görüntülerini kaydeder. Tekrar çalıştırılırsa kayıt çoğaltmaz."""
    session.execute(insert(Source).values(**source).on_conflict_do_nothing(index_elements=["id"]))
    root = index["root"].rstrip("/")
    inserted = 0
    for entry in index["fixtures"]:
        values = {
            "id": asset_id_for(entry["sha256"]),
            "source_id": source["id"],
            "raw_uri": f"{root}/{entry['path']}",
            "sha256": entry["sha256"],
            "mime": "image/png",
            "width": entry["width"],
            "height": entry["height"],
            "group_id": group_id_for(entry["sha256"]),
            "asset_type": "image",
            "category": entry["category"],
            "official_split": entry["official_split"],
            "defect_type": entry["defect_type"],
            "is_anomaly": entry["is_anomaly"],
            "mask_uri": f"{root}/{entry['mask_path']}" if entry.get("mask_path") else None,
            "source_path": entry.get("source_path"),
        }
        result = session.execute(
            insert(Asset).values(**values).on_conflict_do_nothing().returning(Asset.id)
        )
        inserted += len(result.all())
    return SeedReport(inserted=inserted, skipped=len(index["fixtures"]) - inserted)


def list_assets(session: Session) -> list[Asset]:
    return list(session.scalars(select(Asset).order_by(Asset.category, Asset.id)))


def get_asset(session: Session, asset_id: str) -> Asset:
    asset = session.get(Asset, asset_id)
    if asset is None:
        raise not_found("Görüntü", asset_id)
    return asset


def _request_hash(asset_id: str, title: str, note: str | None) -> str:
    payload = json.dumps({"asset_id": asset_id, "title": title, "note": note}, sort_keys=True,
                         ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _existing_for_key(session: Session, key: str, request_hash: str) -> Case | None:
    existing = session.scalar(select(Case).where(Case.idempotency_key == key))
    if existing is None:
        return None
    if existing.request_hash != request_hash:
        raise AppError(
            ErrorCode.IDEMPOTENCY_CONFLICT,
            "Bu istek anahtarı daha önce farklı bilgilerle kullanılmış.",
            409,
        )
    return existing


DERIVED_ROOT = "demo/derived"


def register_dark_copy(session: Session, project_root, asset_id: str,
                       factor: float = 0.12) -> Asset:
    """Kontrollü karanlık kopya (Sprint 4 kalite rotası gösterimi).

    Kopya ebeveynin split grubunu ve kaynak yolunu taşır: Split Bekçisi kaynağı denetler,
    kopya bölümler arası sızıntı yaratmaz. Dosya ``demo/derived/`` altına yazılır (git dışı,
    komutla yeniden üretilir). Aynı kopya ikinci kez kaydedilmez.
    """
    from PIL import Image, ImageEnhance

    from adapt_vision.files import sha256_file

    parent = session.get(Asset, asset_id)
    if parent is None:
        raise not_found("Görüntü", asset_id)
    target_dir = project_root / DERIVED_ROOT
    target_dir.mkdir(parents=True, exist_ok=True)
    stem = Path(parent.raw_uri).stem
    target = target_dir / f"{stem}_dark{int(factor * 100):02d}.png"
    with Image.open(project_root / parent.raw_uri) as image:
        ImageEnhance.Brightness(image.convert("RGB")).enhance(factor).save(target)
    digest = sha256_file(target)
    values = {"id": asset_id_for(digest), "source_id": parent.source_id,
              "raw_uri": f"{DERIVED_ROOT}/{target.name}", "sha256": digest,
              "mime": "image/png", "width": parent.width, "height": parent.height,
              "group_id": parent.group_id, "asset_type": "image", "category": parent.category,
              "official_split": parent.official_split, "defect_type": parent.defect_type,
              "is_anomaly": parent.is_anomaly, "source_path": parent.source_path}
    session.execute(insert(Asset).values(**values).on_conflict_do_nothing(index_elements=["id"]))
    session.flush()
    return session.get(Asset, values["id"])


def create_case(
    session: Session,
    asset_id: str,
    title: str,
    note: str | None,
    idempotency_key: str | None,
    auto_analyze: bool = True,
) -> tuple[Case, bool]:
    """Vaka oluşturur ve aynı transaction'da ``case_created`` olayını yazar.

    Dönüş: (vaka, yeni_mi). Aynı anahtar + aynı içerik tekrar gelirse yeni vaka
    açılmaz, var olan döner.
    """
    get_asset(session, asset_id)
    request_hash = _request_hash(asset_id, title, note)
    if idempotency_key:
        existing = _existing_for_key(session, idempotency_key, request_hash)
        if existing is not None:
            return existing, False

    case = Case(
        id=f"case_{uuid.uuid4().hex[:12]}",
        asset_id=asset_id,
        title=title,
        note=note,
        status="created",
        idempotency_key=idempotency_key,
        request_hash=request_hash,
    )
    try:
        with session.begin_nested():
            session.add(case)
            session.flush()
    except IntegrityError:
        # Aynı anahtarla eşzamanlı başka bir istek önce yazdıysa onu döndür.
        if idempotency_key:
            existing = _existing_for_key(session, idempotency_key, request_hash)
            if existing is not None:
                return existing, False
        raise
    session.refresh(case)
    append_event(
        session,
        event_type="case_created",
        trace_id=case.id,
        status="created",
        summary=f"Yeni vaka oluşturuldu: {title}",
        artifact_refs=[asset_id],
    )
    if auto_analyze:
        queue_analysis(session, case)
    return case, True


def queue_analysis(session: Session, case: Case) -> Case:
    """Vakanın ajan zincirini kuyruğa alır. Zaten sırada/çalışıyorsa yeni iş açmaz."""
    from adapt_vision.storage import jobs  # döngüsel import olmasın diye burada

    if jobs.active_job_for_case(session, case.id) is None:
        attempt = jobs.count_attempt_keys(session, case.id) + 1
        jobs.enqueue(session, jobs.CASE_PIPELINE, case.id, {"case_id": case.id},
                     dedupe_key=f"{jobs.CASE_PIPELINE}:{case.id}:{attempt}")
        case.status = "queued"
        session.flush()
    return case


def queue_evidence(session: Session, case: Case) -> None:
    """"Ek kanıt iste" kararından sonra dönüşüm altında tutarlılık işini kuyruğa alır.
    Vaka durumu değişmez; aynı vaka için sırada bekleyen iş varsa yenisi açılmaz."""
    from sqlalchemy import func as sa_func

    from adapt_vision.storage import jobs
    from adapt_vision.storage.models import Job

    if jobs.active_job_for_case(session, case.id) is not None:
        return
    n = session.scalar(select(sa_func.count()).select_from(Job).where(
        Job.case_id == case.id, Job.kind == jobs.CASE_EVIDENCE)) or 0
    jobs.enqueue(session, jobs.CASE_EVIDENCE, case.id, {"case_id": case.id},
                 dedupe_key=f"{jobs.CASE_EVIDENCE}:{case.id}:{n + 1}")


def add_bank_candidate(session: Session, case: Case, note: str | None) -> None:
    """Modelin "kusurlu" dediği vaka insan tarafından reddedildiyse ("aslında sağlam") görüntü
    aday kuyruğuna girer (DEC-018 §2). Model zaten "sağlam" dediyse ya da aday varsa bir şey
    yapılmaz."""
    from adapt_vision.storage.models import BankCandidate, Prediction

    prediction = session.scalars(select(Prediction).where(Prediction.case_id == case.id)
                                 .order_by(Prediction.created_at.desc()).limit(1)).first()
    if prediction is None:
        return
    threshold = (prediction.details or {}).get("decision_threshold")
    threshold = float(threshold if threshold is not None else prediction.normal_reference_max)
    if prediction.score <= threshold:
        return
    if session.scalars(select(BankCandidate).where(BankCandidate.case_id == case.id)).first():
        return
    asset = session.get(Asset, case.asset_id)
    session.add(BankCandidate(id=f"bc_{uuid.uuid4().hex[:12]}", case_id=case.id,
                              category=asset.category, image_path=asset.raw_uri,
                              score=prediction.score, threshold=threshold, note=note))


def list_bank_candidates(session: Session, limit: int = 100) -> list:
    from adapt_vision.storage.models import BankCandidate

    return list(session.scalars(select(BankCandidate)
                                .order_by(BankCandidate.created_at.desc()).limit(limit)))


def decide_bank_candidate(session: Session, candidate_id: str, approve: bool):
    """Aday kuyruğu kararı (ikinci insan onayı). Onay → banka güncelleme işi kuyruğa girer."""
    from sqlalchemy import func as sa_func

    from adapt_vision.storage import jobs
    from adapt_vision.storage.models import BankCandidate

    candidate = session.get(BankCandidate, candidate_id)
    if candidate is None:
        raise not_found("Aday", candidate_id)
    if candidate.status != "pending":
        raise AppError(ErrorCode.INVALID_SCHEMA,
                       f"Bu aday karar beklemiyor (durum: {candidate.status}).", 409)
    candidate.status = "approved" if approve else "declined"
    candidate.decided_at = sa_func.clock_timestamp()
    if approve:
        jobs.enqueue(session, jobs.BANK_UPDATE, candidate.case_id,
                     {"candidate_id": candidate.id},
                     dedupe_key=f"{jobs.BANK_UPDATE}:{candidate.id}")
    return candidate


def list_cases(session: Session, limit: int = 50) -> list[Case]:
    query = select(Case).order_by(Case.created_at.desc()).limit(limit)
    return list(session.scalars(query))


def get_case(session: Session, case_id: str) -> Case:
    case = session.get(Case, case_id)
    if case is None:
        raise not_found("Vaka", case_id)
    return case
