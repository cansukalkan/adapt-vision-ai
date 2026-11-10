"""Sürümlü dönüşümler ve lineage (FR-04, FR-06, needs §6.1 'Dönüşüm', §7.2).

Varsayılan: en-boy oranı korunarak resize + pad. Maskeler nearest-neighbor ile dönüşür;
ısı haritaları `map_to_original` ile orijinal koordinatlara geri eşlenir.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image
from pydantic import Field, NonNegativeInt, PositiveFloat, PositiveInt

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import TransformRun
from adapt_vision.storage.hashing import content_id, sha256_file, sha256_json

TRANSFORM_NAME = "resize_pad_v1"


class ResizePadSpec(DomainModel):
    target: PositiveInt
    fill: int = Field(default=0, ge=0, le=255)


class PadInfo(DomainModel):
    orig_width: PositiveInt
    orig_height: PositiveInt
    target: PositiveInt
    scale: PositiveFloat
    new_width: PositiveInt
    new_height: PositiveInt
    pad_left: NonNegativeInt
    pad_top: NonNegativeInt


def compute_pad_info(width: int, height: int, target: int) -> PadInfo:
    scale = target / max(width, height)
    new_w = max(1, min(target, round(width * scale)))
    new_h = max(1, min(target, round(height * scale)))
    return PadInfo(orig_width=width, orig_height=height, target=target, scale=scale,
                   new_width=new_w, new_height=new_h,
                   pad_left=(target - new_w) // 2, pad_top=(target - new_h) // 2)


def resize_pad(
    img: Image.Image, spec: ResizePadSpec, *, is_mask: bool
) -> tuple[Image.Image, PadInfo]:
    info = compute_pad_info(img.width, img.height, spec.target)
    resample = Image.Resampling.NEAREST if is_mask else Image.Resampling.BILINEAR
    resized = img.resize((info.new_width, info.new_height), resample)
    fill = spec.fill if img.mode in ("L", "F") else (spec.fill,) * len(img.getbands())
    canvas = Image.new(img.mode, (spec.target, spec.target), fill)
    canvas.paste(resized, (info.pad_left, info.pad_top))
    return canvas, info


def map_to_original(arr: np.ndarray, info: PadInfo, *, nearest: bool) -> np.ndarray:
    crop = np.asarray(arr, dtype=np.float32)[
        info.pad_top: info.pad_top + info.new_height,
        info.pad_left: info.pad_left + info.new_width,
    ]
    resample = Image.Resampling.NEAREST if nearest else Image.Resampling.BILINEAR
    back = Image.fromarray(crop, mode="F").resize((info.orig_width, info.orig_height), resample)
    return np.asarray(back)


def point_to_original(x: float, y: float, info: PadInfo) -> tuple[float, float]:
    return (x - info.pad_left) / info.scale, (y - info.pad_top) / info.scale


def apply_resize_pad(
    src: Path,
    dst: Path,
    spec: ResizePadSpec,
    *,
    parent_asset_id: str,
    output_asset_id: str,
    is_mask: bool,
    now: datetime,
) -> TransformRun:
    with Image.open(src) as img:
        out, info = resize_pad(img, spec, is_mask=is_mask)
    dst.parent.mkdir(parents=True, exist_ok=True)
    out.save(dst, format="PNG")
    params = {"name": TRANSFORM_NAME, **spec.model_dump(mode="json", exclude={"schema_version"})}
    return TransformRun(
        id=content_id("tr", parent_asset_id, TRANSFORM_NAME, sha256_json(params)),
        parent_asset_ids=(parent_asset_id,),
        parameters={**params, "is_mask": is_mask,
                    "pad_info": info.model_dump(mode="json", exclude={"schema_version"})},
        code_hash=sha256_file(Path(__file__)),
        output_asset_ids=(output_asset_id,),
        created_at=now,
    )


def lineage(asset_id: str, runs: Iterable[TransformRun]) -> list[str]:
    """Türev varlıktan köke parent zinciri (needs §6.2 lineage)."""
    by_output = {out: run for run in runs for out in run.output_asset_ids}
    chain = [asset_id]
    while chain[-1] in by_output:
        parent = by_output[chain[-1]].parent_asset_ids[0]
        if parent in chain:
            raise ValueError(f"lineage döngüsü: {parent}")
        chain.append(parent)
    return chain
