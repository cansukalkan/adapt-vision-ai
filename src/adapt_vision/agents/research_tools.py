"""Araştırma döngüsü araçları (needs §17, §5.3; DEC-003 §4, DEC-004 §1).

Araçlar yalnız dev_search verisini ve ortak deney önbelleğini okur; pahalı fit başlatmaz (deneyi
Runner koşar). Sonucu olmayan deney `INSUFFICIENT_EVIDENCE` döner. dev_confirm ve final test
erişimi yoktur. Araçların hepsi salt okurdur ve MCP üzerinden de sunulur (ADR-011 §1).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field

from adapt_vision.agents.tools import ToolRegistry, ToolSpec
from adapt_vision.analysis.error_profile import error_profile
from adapt_vision.data.bundle import BundleContents
from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.base import Sha256
from adapt_vision.domain.enums import ActionFamily
from adapt_vision.domain.errors import AdaptError, ArtifactMismatch, ErrorCode
from adapt_vision.domain.policy import QualitySignal, Target
from adapt_vision.domain.vision import ModelFamily
from adapt_vision.evidence.store import EvidenceStore, Retrieved
from adapt_vision.evidence.verify import ClaimCheck, verify_claim
from adapt_vision.execution.catalog import applicable, catalog_sha256
from adapt_vision.execution.evaluator import cache_path
from adapt_vision.execution.quality_signal import quality_signal


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class QualitySignalArgs(_Model):
    category: str
    target: Target


class ExperimentArgs(_Model):
    category: str
    seed: int = Field(ge=0)
    config_key: Sha256


class CatalogArgs(_Model):
    family: ModelFamily


class ConditionSummary(_Model):
    image_auroc: float | None
    false_negatives: int
    false_positives: int


class ExperimentSummary(_Model):
    config_key: str
    family: str
    status: str
    threshold: float | None
    conditions: dict[str, ConditionSummary]


class CatalogEntry(_Model):
    id: str
    family: str
    description: str
    upper_gpu_seconds: float | None


class CatalogListing(_Model):
    version: str
    sha256: str
    actions: list[CatalogEntry]


@dataclass(frozen=True)
class ResearchContext:
    contents: BundleContents | None
    cache_root: Path
    catalog: ActionCatalog
    evidence: EvidenceStore | None = None


class EvidenceSearchArgs(_Model):
    query: str = Field(min_length=1)
    k: int = Field(default=3, ge=1, le=10)


class EvidenceHits(_Model):
    hits: list[Retrieved]


class ClaimInput(_Model):
    claim_id: str
    claim: str
    evidence_ids: list[str]


class EvidenceVerifyArgs(_Model):
    claims: list[ClaimInput]


class EvidenceVerdicts(_Model):
    checks: list[ClaimCheck]
    passages: dict[str, str]


def _store(ctx: ResearchContext) -> EvidenceStore:
    if ctx.evidence is None:
        raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "kanıt koleksiyonu yüklü değil")
    return ctx.evidence


def search_evidence(ctx: ResearchContext, args: EvidenceSearchArgs) -> EvidenceHits:
    return EvidenceHits(hits=_store(ctx).search(args.query, k=args.k))


def verify_evidence(ctx: ResearchContext, args: EvidenceVerifyArgs) -> EvidenceVerdicts:
    store = _store(ctx)
    checks = [verify_claim(c.claim_id, c.claim, c.evidence_ids, store) for c in args.claims]
    ids = sorted({i for c in args.claims for i in c.evidence_ids})
    return EvidenceVerdicts(checks=checks,
                            passages={p.passage_id: p.text[:400] for p in store.get(ids)})


def summarize_experiment(ctx: ResearchContext, args: ExperimentArgs) -> ExperimentSummary:
    run_dir = cache_path(ctx.cache_root, args.category, args.seed, args.config_key)
    path = run_dir / "metrics.json"
    if not path.exists():
        raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "deney sonucu önbellekte yok",
                         {"category": args.category, "seed": args.seed})
    metrics = json.loads(path.read_text(encoding="utf-8"))
    if metrics.get("config_key") != args.config_key:
        raise ArtifactMismatch("önbellekteki yapılandırma anahtarı farklı")
    threshold = metrics.get("threshold")
    conditions: dict[str, ConditionSummary] = {}
    if metrics.get("status") == "ok":
        for name, res in metrics.get("results", {}).items():
            fn = fp = 0
            preds = run_dir / "conditions" / name / "predictions.parquet"
            if threshold is not None and preds.exists():
                profile = error_profile(pd.read_parquet(preds), threshold)
                fn, fp = int(profile.fn.sum()), int(profile.fp.sum())
            conditions[name] = ConditionSummary(image_auroc=res.get("image_auroc"),
                                                false_negatives=fn, false_positives=fp)
    return ExperimentSummary(config_key=args.config_key, family=str(metrics.get("family")),
                             status=str(metrics.get("status")), threshold=threshold,
                             conditions=conditions)


def list_catalog(ctx: ResearchContext, args: CatalogArgs) -> CatalogListing:
    actions = [CatalogEntry(id=a.id, family=a.family.value, description=a.description,
                            upper_gpu_seconds=a.upper_cost.get("gpu_seconds"))
               for a in ctx.catalog.actions
               if a.family in (ActionFamily.DATA, ActionFamily.MODEL)
               and applicable(a, args.family)]
    return CatalogListing(version=ctx.catalog.version, sha256=catalog_sha256(ctx.catalog),
                          actions=actions)


def _signal(ctx: ResearchContext, args: QualitySignalArgs) -> QualitySignal:
    if ctx.contents is None:
        raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "araştırma paketi yüklü değil")
    return quality_signal(ctx.contents, category=args.category, target=args.target)


READ_TOOLS = frozenset({"quality_signal", "experiment_summary", "action_catalog",
                        "evidence_search", "evidence_verify"})
PERMISSIONS: dict[str, frozenset[str]] = {
    "supervisor": READ_TOOLS,
    "data_reliability": frozenset({"quality_signal"}),
    "vision_analysis": frozenset({"experiment_summary"}),
    "failure_analysis": frozenset({"experiment_summary"}),
    "planner": frozenset({"action_catalog"}),
    "evidence_research": frozenset({"evidence_search"}),
    "judge": frozenset({"action_catalog", "evidence_verify"}),
    "single_agent": frozenset({"quality_signal", "experiment_summary", "action_catalog"}),
    "mcp_client": READ_TOOLS,
}


def build_research_tools(ctx: ResearchContext) -> ToolRegistry:
    reg = ToolRegistry()
    reg.register(ToolSpec("quality_signal",
                          "Hedef koşulun göreli kalite sinyali: dev_search ↔ temiz hâli "
                          "(DEC-004 §1).", QualitySignalArgs, lambda a: _signal(ctx, a)))
    reg.register(ToolSpec("experiment_summary",
                          "Önbellekteki deneyin koşul başına AUROC ve FN/FP sayıları "
                          "(yalnız dev_search).", ExperimentArgs,
                          lambda a: summarize_experiment(ctx, a)))
    reg.register(ToolSpec("action_catalog",
                          "Dondurulmuş katalogda aileye uygulanabilir D/M eylemleri "
                          "(DEC-003 §3).", CatalogArgs, lambda a: list_catalog(ctx, a)))
    reg.register(ToolSpec("evidence_search", "Onaylı belgelerde hibrit kanıt araması (FR-15).",
                          EvidenceSearchArgs, lambda a: search_evidence(ctx, a)))
    reg.register(ToolSpec("evidence_verify", "İddia–kanıt sözcüksel denetimi (FR-16).",
                          EvidenceVerifyArgs, lambda a: verify_evidence(ctx, a)))
    return reg
