"""Kaynak kullanımı sözleşmesi (needs §11.2 bütçe vektörü, §13 'Kaynak', FR-12)."""

from __future__ import annotations

from collections.abc import Iterable
from typing import Literal

from pydantic import NonNegativeFloat, NonNegativeInt

from adapt_vision.domain.base import DomainModel

BUDGET_KEYS = (
    "gpu_seconds", "cpu_seconds", "llm_input_tokens", "llm_output_tokens",
    "wall_seconds", "storage_bytes", "annotation_minutes",
)


class ResourceUsage(DomainModel):
    """Bir işin gerçek tüketimi. Kaynaklar aynı birime çevrilip toplanmaz (needs §11.2)."""

    device: Literal["cpu", "cuda"]
    gpu_seconds: NonNegativeFloat = 0.0
    cpu_seconds: NonNegativeFloat = 0.0
    llm_input_tokens: NonNegativeInt = 0
    llm_output_tokens: NonNegativeInt = 0
    wall_seconds: NonNegativeFloat = 0.0
    storage_bytes: NonNegativeInt = 0
    annotation_minutes: NonNegativeFloat = 0.0
    peak_vram_bytes: NonNegativeInt | None = None
    failed: bool = False

    def budget_vector(self) -> dict[str, float]:
        return {key: float(getattr(self, key)) for key in BUDGET_KEYS}


def total_usage(usages: Iterable[ResourceUsage]) -> ResourceUsage:
    """Başarısız işler dahil toplam (needs §11.4); VRAM için tepe değer alınır."""
    items = list(usages)
    if not items:
        raise ValueError("en az bir kullanım kaydı gerekli")
    sums = {key: sum(getattr(u, key) for u in items) for key in BUDGET_KEYS}
    peaks = [u.peak_vram_bytes for u in items if u.peak_vram_bytes is not None]
    return ResourceUsage(
        device="cuda" if any(u.device == "cuda" for u in items) else "cpu",
        peak_vram_bytes=max(peaks) if peaks else None,
        failed=any(u.failed for u in items),
        **sums,
    )
