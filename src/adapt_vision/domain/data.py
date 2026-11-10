"""Veri yönetimi varlıkları (needs §5.2, §5.3, §16.1)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, PositiveInt, model_validator

from adapt_vision.domain.base import DomainModel, Identifier, Sha256, UtcDatetime
from adapt_vision.domain.enums import (
    AnnotationStatus,
    AssetType,
    DefectLabel,
    Disposition,
    Severity,
    Split,
    TopLabel,
)

ImageMime = Literal["image/png", "image/jpeg", "image/bmp", "image/tiff"]
AccessScope = Literal["public", "restricted", "confidential"]


class Source(DomainModel):
    id: Identifier
    uri: str = Field(min_length=1)
    acquisition_time: UtcDatetime
    license_id: str = Field(min_length=1)
    access_scope: AccessScope
    source_version: str = Field(min_length=1)


class Asset(DomainModel):
    id: Identifier
    source_id: Identifier
    raw_uri: str = Field(min_length=1)
    sha256: Sha256
    mime: ImageMime
    width: PositiveInt
    height: PositiveInt
    group_id: Identifier
    asset_type: AssetType
    equipment_id: str | None = None  # bilinmeyen fiziksel kimlik uydurulmaz


class Annotation(DomainModel):
    id: Identifier
    asset_id: Identifier
    top_label: TopLabel
    defect_label: DefectLabel | None = None
    mask_available: bool
    mask_uri: str | None = None
    mask_sha256: Sha256 | None = None
    annotator: str = Field(min_length=1)
    guideline_version: str = Field(min_length=1)
    status: AnnotationStatus
    label_source: str = Field(min_length=1)
    source_label: str | None = None  # kaynaktaki ham kusur tipi (ör. MVTec klasör adı)
    created_at: UtcDatetime

    @model_validator(mode="after")
    def _consistent(self) -> Annotation:
        has_ref = self.mask_uri is not None and self.mask_sha256 is not None
        partial = (self.mask_uri is None) != (self.mask_sha256 is None)
        if partial or self.mask_available != has_ref:
            raise ValueError("mask_available=true yalnız mask_uri ve mask_sha256 birlikte varsa")
        if self.top_label is not TopLabel.ANOMALY and self.defect_label is not None:
            raise ValueError("defect_label yalnız top_label=anomaly iken verilebilir")
        return self


class QualityIssue(DomainModel):
    id: Identifier
    asset_id: Identifier
    check_version: str = Field(min_length=1)
    issue_type: str = Field(min_length=1)
    severity: Severity
    measurement: float | None = None
    disposition: Disposition


class TransformRun(DomainModel):
    id: Identifier
    parent_asset_ids: tuple[Identifier, ...] = Field(min_length=1)
    parameters: dict[str, Any]
    code_hash: str = Field(min_length=1)
    output_asset_ids: tuple[Identifier, ...] = Field(min_length=1)
    created_at: UtcDatetime


class SplitAssignment(DomainModel):
    asset_id: Identifier
    group_id: Identifier
    split: Split


class SplitVersion(DomainModel):
    id: Identifier
    dataset_version_id: Identifier
    seed: int
    rules_hash: Sha256
    assignments: tuple[SplitAssignment, ...]
    locked_at: UtcDatetime | None = None

    @model_validator(mode="after")
    def _no_group_leakage(self) -> SplitVersion:
        seen: set[str] = set()
        group_split: dict[str, Split] = {}
        for a in self.assignments:
            if a.asset_id in seen:
                raise ValueError(f"varlık {a.asset_id} birden fazla kez atanmış")
            seen.add(a.asset_id)
            first = group_split.setdefault(a.group_id, a.split)
            if first is not a.split:
                raise ValueError(
                    f"grup {a.group_id} hem {first.value} hem {a.split.value} bölmesinde (sızıntı)"
                )
        return self

    def assets_in(self, split: Split) -> tuple[str, ...]:
        return tuple(a.asset_id for a in self.assignments if a.split is split)

    def split_of(self, asset_id: str) -> Split:
        for a in self.assignments:
            if a.asset_id == asset_id:
                return a.split
        raise KeyError(asset_id)


class DatasetVersion(DomainModel):
    id: Identifier
    manifest_uri: str = Field(min_length=1)
    manifest_sha256: Sha256
    parent_version: Identifier | None = None
    transform_ids: tuple[Identifier, ...] = ()
    license_summary: tuple[str, ...] = Field(min_length=1)


class ResearchSplitView(DomainModel):
    """Final test üyeliği çıkarılmış split ve tam split'e hash taahhüdü (needs §19.2)."""

    split: SplitVersion
    full_split_sha256: Sha256

    @model_validator(mode="after")
    def _no_final_members(self) -> ResearchSplitView:
        if self.split.assets_in(Split.FINAL_TEST):
            raise ValueError("araştırma görünümü final_test üyesi içeremez")
        return self
