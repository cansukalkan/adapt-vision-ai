"""``dev_confirm`` üzerinde tek seferlik doğrulama (DEC-007 Karar 5, needs §12.4 madde 3).

Matris bittikten sonra her kampanyanın son incumbent'ı ve her (koşul, seed) için başlangıç
yapılandırması (E0), ``dev_confirm`` görüntülerinde **bir kez** ölçülür. Bu ölçüm seçime geri
bildirim vermez. Aynı protokol için ikinci çalıştırma reddedilir; her satırın benzersiz
anahtarı veri tabanı kısıtıyla da korunur.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from adapt_vision.domain.errors import AppError, ErrorCode
from adapt_vision.experiments.evaluate import ModelConfig
from adapt_vision.experiments.protocol import categories
from adapt_vision.storage.models import Campaign, Confirmation

PARTITION = "dev_confirm"


def already_confirmed(session: Session, protocol_id: str) -> int:
    return session.scalar(select(func.count()).select_from(Confirmation)
                          .where(Confirmation.protocol_id == protocol_id)) or 0


def run_confirmation(session: Session, protocol: dict[str, Any], baseline: dict[str, Any],
                     evaluator_for: Callable[[str, int], Any],
                     progress: Callable[[int, int], None] | None = None) -> list[Confirmation]:
    protocol_id = protocol["protocol_id"]
    if already_confirmed(session, protocol_id):
        raise AppError(ErrorCode.IDEMPOTENCY_CONFLICT,
                       "dev_confirm bu protokol için zaten kullanıldı; ikinci kez ölçülmez "
                       "(DEC-007).", 409)
    campaigns = list(session.scalars(select(Campaign).where(
        Campaign.protocol_id == protocol_id).order_by(Campaign.created_at)))
    products = categories(protocol)
    expected = (len(products) * len(protocol["policies"]) * len(protocol["conditions"])
                * len(protocol["seeds"]))
    done = [c for c in campaigns if c.status == "completed"]
    if len(done) != expected:
        raise AppError(ErrorCode.INVALID_SCHEMA,
                       f"Matris bitmeden doğrulama yapılmaz ({len(done)}/{expected} kampanya "
                       "tamamlandı).", 409)
    rows: list[Confirmation] = []
    total = len(products) * len(protocol["seeds"]) * len(protocol["conditions"]) + len(done)

    def measure(kind: str, key: str, campaign_id: str | None, category: str, condition: str,
                seed: int, config: dict[str, Any]) -> None:
        result = evaluator_for(category, seed).evaluate(ModelConfig.from_dict(config), condition,
                                                        partition=PARTITION)
        rows.append(Confirmation(
            id=f"conf_{uuid.uuid4().hex[:12]}", confirm_key=f"{protocol_id}|{kind}|{key}",
            protocol_id=protocol_id, kind=kind, campaign_id=campaign_id, category=category,
            condition=condition, seed=seed, config=config,
            result={"auroc": result["auroc"], "auroc_ci95": result["auroc_ci95"],
                    "n": result["n"], "n_anomalous": result["n_anomalous"],
                    "partition": result["partition"]}))
        if progress is not None:
            progress(len(rows), total)

    multi = len(products) > 1  # v1 anahtar biçimi (tek ürün) değişmez
    for category in products:
        for seed in protocol["seeds"]:
            for condition in protocol["conditions"]:
                key = f"{category}:{condition}:{seed}" if multi else f"{condition}:{seed}"
                measure("baseline", key, None, category, condition, seed, baseline)
    for campaign in done:
        config = campaign.incumbent.get("config") or baseline
        measure("campaign", campaign.id, campaign.id, campaign.category, campaign.condition,
                campaign.seed, config)
    session.add_all(rows)
    session.flush()
    return rows


def confirmation_view(session: Session, protocol_id: str) -> dict[str, Any]:
    rows = list(session.scalars(select(Confirmation).where(
        Confirmation.protocol_id == protocol_id)))
    base = {(r.category, r.condition, r.seed): r.result["auroc"] for r in rows
            if r.kind == "baseline"}
    multi = len({k[0] for k in base}) > 1

    def label(key: tuple[str, str, int]) -> str:
        return ":".join(map(str, key if multi else key[1:]))

    def cell(r: Confirmation) -> tuple[str, str, int]:
        return (r.category, r.condition, r.seed)

    return {"baseline": {label(k): v for k, v in base.items()},
            "campaigns": {r.campaign_id: {
                "confirm_auroc": r.result["auroc"],
                "confirm_baseline_auroc": base.get(cell(r)),
                "confirm_gain": (r.result["auroc"] - base[cell(r)] if cell(r) in base else None),
                "n": r.result["n"]} for r in rows if r.kind == "campaign"}}
