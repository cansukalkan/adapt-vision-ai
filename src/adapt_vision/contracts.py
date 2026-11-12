"""Dışa aktarılan JSON Schema sözleşmeleri kaydı (DoD madde 4)."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel

from adapt_vision.domain.actions import ActionCatalog
from adapt_vision.domain.agents import (
    A2AEnvelope,
    AgentCard,
    AgentDecision,
    AgentTask,
    CapabilityToken,
    LLMCallRecord,
    ToolCall,
    ToolResult,
)
from adapt_vision.domain.data import (
    Annotation,
    Asset,
    DatasetVersion,
    QualityIssue,
    ResearchSplitView,
    Source,
    SplitVersion,
    TransformRun,
)
from adapt_vision.domain.policy import PolicyRunResult, PolicyRunSpec, QualitySignal
from adapt_vision.domain.resources import ResourceUsage
from adapt_vision.domain.vision import ModelVersion, Prediction

EXPORTED_MODELS: dict[str, type[BaseModel]] = {
    "research_split_view": ResearchSplitView,
    "model_version": ModelVersion,
    "prediction": Prediction,
    "source": Source,
    "asset": Asset,
    "annotation": Annotation,
    "quality_issue": QualityIssue,
    "transform_run": TransformRun,
    "split_version": SplitVersion,
    "dataset_version": DatasetVersion,
    "resource_usage": ResourceUsage,
    "action_catalog": ActionCatalog,
    "policy_run_spec": PolicyRunSpec,
    "policy_run_result": PolicyRunResult,
    "quality_signal": QualitySignal,
    "agent_card": AgentCard,
    "agent_task": AgentTask,
    "a2a_envelope": A2AEnvelope,
    "tool_call": ToolCall,
    "tool_result": ToolResult,
    "llm_call_record": LLMCallRecord,
    "capability_token": CapabilityToken,
    "agent_decision": AgentDecision,
}


def export_json_schemas(out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, model in sorted(EXPORTED_MODELS.items()):
        path = out_dir / f"{name}.schema.json"
        text = json.dumps(model.model_json_schema(), indent=2, sort_keys=True, ensure_ascii=False)
        path.write_text(text + "\n", encoding="utf-8", newline="\n")
        written.append(path)
    return written
