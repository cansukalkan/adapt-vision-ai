"""Sahte araçlar ve senaryolu LLM istemcisi (rol ve Supervisor testleri)."""

from pathlib import Path

from adapt_vision.agents.research_tools import (
    PERMISSIONS,
    CatalogArgs,
    ConditionSummary,
    EvidenceSearchArgs,
    EvidenceVerifyArgs,
    ExperimentArgs,
    ExperimentSummary,
    QualitySignalArgs,
    ResearchContext,
    list_catalog,
    search_evidence,
    verify_evidence,
)
from adapt_vision.agents.tools import ToolGateway, ToolRegistry, ToolSpec
from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.domain.policy import QualitySignal
from tests.fixtures.experiments import CATALOG

CONDITIONS = ("clean", "lighting_s1", "lighting_s2")


def fake_tools(*, quality="no_drift", feats=(), fn=0, fp=0, auroc=0.9, evidence=True,
               log=None, store=None):
    reg = ToolRegistry()

    def summary(args):
        if not evidence:
            raise AdaptError(ErrorCode.INSUFFICIENT_EVIDENCE, "deney sonucu önbellekte yok")
        return ExperimentSummary(config_key=args.config_key, family="patchcore", status="ok",
                                 threshold=0.5, conditions={
                                     n: ConditionSummary(image_auroc=auroc, false_negatives=fn,
                                                         false_positives=fp)
                                     for n in CONDITIONS})

    reg.register(ToolSpec("quality_signal", "q", QualitySignalArgs, lambda a: QualitySignal(
        target=a.target, status=quality, drifted_features=feats, n_images=53)))
    reg.register(ToolSpec("experiment_summary", "e", ExperimentArgs, summary))
    reg.register(ToolSpec("action_catalog", "c", CatalogArgs, lambda a: list_catalog(
        ResearchContext(None, Path("."), CATALOG), a)))
    rctx = ResearchContext(None, Path("."), CATALOG, store)
    reg.register(ToolSpec("evidence_search", "s", EvidenceSearchArgs,
                          lambda a: search_evidence(rctx, a)))
    reg.register(ToolSpec("evidence_verify", "v", EvidenceVerifyArgs,
                          lambda a: verify_evidence(rctx, a)))
    return ToolGateway(reg, PERMISSIONS, log=log)


class Scripted:
    """Model başına sıralı yanıt/istisna listesi döndüren LLM istemcisi."""

    def __init__(self, script):
        self.script = {m: list(items) for m, items in script.items()}
        self.calls = []

    def complete(self, *, model, system, user, schema, max_tokens, effort):
        self.calls.append((model, user, schema))
        item = self.script[model].pop(0)
        if isinstance(item, Exception):
            raise item
        return item
