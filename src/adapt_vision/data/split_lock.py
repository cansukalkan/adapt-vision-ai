"""Split kilidi: tam split final köküne, araştırma görünümü veri köküne (needs §5.3, §19.2)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from adapt_vision.config import ConfigError, Settings
from adapt_vision.domain.data import ResearchSplitView, SplitVersion
from adapt_vision.domain.enums import Split
from adapt_vision.domain.errors import ArtifactMismatch
from adapt_vision.storage.atomic import json_bytes, write_bytes_atomic
from adapt_vision.storage.hashing import sha256_bytes


@dataclass(frozen=True)
class LockedSplit:
    view: ResearchSplitView
    full_sha256: str
    view_sha256: str


def _final_root(settings: Settings) -> Path:
    if settings.final_root is None:
        raise ConfigError("split kilidi için ADAPT_FINAL_ROOT gerekli (needs §19.2)")
    return settings.final_root


def final_split_path(settings: Settings, split_id: str) -> Path:
    return _final_root(settings) / "splits" / f"{split_id}.json"


def research_split_path(settings: Settings, split_id: str) -> Path:
    return settings.data_root / "splits" / f"{split_id}.research.json"


def lock_split(split: SplitVersion, settings: Settings) -> LockedSplit:
    full_path = final_split_path(settings, split.id)
    full_sha = write_bytes_atomic(full_path, json_bytes(split.model_dump(mode="json")))
    research = SplitVersion.model_validate({
        **split.model_dump(mode="json"),
        "assignments": [a.model_dump(mode="json") for a in split.assignments
                        if a.split is not Split.FINAL_TEST],
    })
    view = ResearchSplitView(split=research, full_split_sha256=full_sha)
    view_sha = write_bytes_atomic(
        research_split_path(settings, split.id), json_bytes(view.model_dump(mode="json"))
    )
    return LockedSplit(view, full_sha, view_sha)


def load_research_split(settings: Settings, split_id: str) -> ResearchSplitView:
    data = research_split_path(settings, split_id).read_bytes()
    return ResearchSplitView.model_validate_json(data)


def load_full_split(settings: Settings, split_id: str) -> SplitVersion:
    """Yalnız evaluator profili için; araştırma görünümündeki hash taahhüdünü doğrular."""
    data = final_split_path(settings, split_id).read_bytes()
    expected = load_research_split(settings, split_id).full_split_sha256
    actual = sha256_bytes(data)
    if actual != expected:
        raise ArtifactMismatch("tam split taahhüt edilen hash ile uyuşmuyor",
                               {"split_id": split_id, "expected": expected, "actual": actual})
    return SplitVersion.model_validate_json(data)
