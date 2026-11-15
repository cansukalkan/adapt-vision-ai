"""Veri sağlığı taramalarının kaydı ve son taramanın okunması."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from adapt_vision.storage.models import HealthRun, QualityIssue


def save_health_run(session: Session, report: dict[str, Any], split_sha256: str) -> HealthRun:
    run = HealthRun(id=f"health_{uuid.uuid4().hex[:12]}", category=report["category"],
                    rules_version=report["version"], split_sha256=split_sha256,
                    summary=report["summary"])
    session.add(run)
    session.flush()
    for issue in report["issues"]:
        session.add(QualityIssue(id=f"qi_{uuid.uuid4().hex[:12]}", run_id=run.id, **issue))
    session.flush()
    return run


def latest_health(session: Session, category: str) -> tuple[HealthRun | None, list[QualityIssue]]:
    run = session.scalars(select(HealthRun).where(HealthRun.category == category)
                          .order_by(HealthRun.created_at.desc()).limit(1)).first()
    if run is None:
        return None, []
    issues = list(session.scalars(select(QualityIssue).where(QualityIssue.run_id == run.id)
                                  .order_by(QualityIssue.issue_type, QualityIssue.image_path)))
    return run, issues
