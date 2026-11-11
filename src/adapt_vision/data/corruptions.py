"""Kontrollü bozulma düzeneği (needs §12.2, §12.4, RQ5).

Bozulmalar deterministiktir (RNG yok) ve şiddetler sonuç görülmeden `CORRUPTION_VERSION` altında
sabitlenmiştir. Şiddetler model giriş ölçeğinde (`REFERENCE_SIDE` uzun kenar) tanımlıdır; böylece
1000 px ve 256 px görüntüde aynı etkiyi verir. Geometri değişmez: maskeler aynen geçerlidir.
Türev görüntü parent'ın grup kimliğini taşır; değerlendirme havuzu ve etiketler değişmez.
Şiddet 3 (`HELDOUT`) geliştirmede kullanılmaz; yalnız dış dayanıklılık testinde kullanılır.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from pydantic import Field

from adapt_vision.domain.base import DomainModel
from adapt_vision.domain.data import TransformRun
from adapt_vision.domain.errors import SplitViolation
from adapt_vision.storage.hashing import content_id, sha256_file, sha256_json

CORRUPTION_VERSION = "corruptions_v1"
REFERENCE_SIDE = 256


class CorruptionKind(StrEnum):
    LIGHTING = "lighting"
    BLUR = "blur"
    RESOLUTION = "resolution"


class CorruptionRole(StrEnum):
    DEV = "dev"
    HELDOUT = "heldout"


class CorruptionSpec(DomainModel):
    kind: CorruptionKind
    severity: int = Field(ge=1, le=3)
    role: CorruptionRole
    params: dict[str, float]

    @property
    def name(self) -> str:
        return f"{self.kind.value}_s{self.severity}"


# Aydınlatma: soldan sağa doğrusal kazanç rampası. Blur: referans ölçekte Gauss sigma'sı.
# Çözünürlük: model ölçeğindeki efektif uzun kenar (piksel).
_PARAMS: dict[CorruptionKind, dict[int, dict[str, float]]] = {
    CorruptionKind.LIGHTING: {1: {"gain_left": 0.65, "gain_right": 1.0},
                              2: {"gain_left": 0.45, "gain_right": 0.85},
                              3: {"gain_left": 0.30, "gain_right": 0.70}},
    CorruptionKind.BLUR: {1: {"sigma_ref": 1.0}, 2: {"sigma_ref": 2.0}, 3: {"sigma_ref": 3.5}},
    CorruptionKind.RESOLUTION: {1: {"long_side_ref": 128.0}, 2: {"long_side_ref": 64.0},
                                3: {"long_side_ref": 40.0}},
}

CATALOG: tuple[CorruptionSpec, ...] = tuple(
    CorruptionSpec(kind=kind, severity=sev, params=params,
                   role=CorruptionRole.DEV if sev <= 2 else CorruptionRole.HELDOUT)
    for kind, levels in _PARAMS.items() for sev, params in levels.items()
)


def dev_conditions() -> tuple[CorruptionSpec, ...]:
    return tuple(c for c in CATALOG if c.role is CorruptionRole.DEV)


def heldout_conditions() -> tuple[CorruptionSpec, ...]:
    return tuple(c for c in CATALOG if c.role is CorruptionRole.HELDOUT)


def catalog_sha256() -> str:
    return sha256_json({"version": CORRUPTION_VERSION, "reference_side": REFERENCE_SIDE,
                        "conditions": [c.model_dump(mode="json") for c in CATALOG]})


def require_dev(spec: CorruptionSpec) -> None:
    """Görülmemiş şiddet geliştirmede kullanılırsa dış test geçersizleşir (needs §12.2)."""
    if spec.role is not CorruptionRole.DEV:
        raise SplitViolation("görülmemiş (heldout) bozulma geliştirmede kullanılamaz",
                             {"condition": spec.name})


def apply_corruption(img: np.ndarray, spec: CorruptionSpec) -> np.ndarray:
    if img.ndim != 3 or img.shape[2] != 3 or img.dtype != np.uint8:
        raise ValueError("RGB uint8 (H, W, 3) görüntü bekleniyor")
    h, w = img.shape[:2]
    p = spec.params
    if spec.kind is CorruptionKind.LIGHTING:
        ramp = np.linspace(p["gain_left"], p["gain_right"], w)[None, :, None]
        return np.clip(np.rint(img.astype(np.float64) * ramp), 0, 255).astype(np.uint8)
    pil = Image.fromarray(img)
    if spec.kind is CorruptionKind.BLUR:
        sigma = p["sigma_ref"] * max(h, w) / REFERENCE_SIDE
        return np.asarray(pil.filter(ImageFilter.GaussianBlur(radius=sigma)))
    factor = p["long_side_ref"] / max(h, w)
    if factor >= 1.0:
        return img.copy()
    small = (max(1, round(w * factor)), max(1, round(h * factor)))
    return np.asarray(pil.resize(small, Image.Resampling.BOX)
                      .resize((w, h), Image.Resampling.BILINEAR))


def corruption_asset_id(parent_asset_id: str, spec: CorruptionSpec) -> str:
    return content_id("img", parent_asset_id, CORRUPTION_VERSION, spec.name)


def corruption_run(parent_asset_id: str, spec: CorruptionSpec, *, now: datetime) -> TransformRun:
    params = {"name": CORRUPTION_VERSION, "reference_side": REFERENCE_SIDE,
              **spec.model_dump(mode="json", exclude={"schema_version"})}
    return TransformRun(
        id=content_id("tr", parent_asset_id, CORRUPTION_VERSION, sha256_json(params)),
        parent_asset_ids=(parent_asset_id,),
        parameters=params,
        code_hash=sha256_file(Path(__file__)),
        output_asset_ids=(corruption_asset_id(parent_asset_id, spec),),
        created_at=now,
    )
