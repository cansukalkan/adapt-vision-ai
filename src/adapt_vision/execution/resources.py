"""Kaynak ölçer (needs §11.2, §13, FR-12).

CPU ve GPU ayrı raporlanır (Sprint 2 retro aksiyonu 3). `gpu_seconds`, CUDA cihazında koşan bir
bloğun duvar süresidir (Colab'da GPU işe özeldir). Hata durumunda da kullanım kaydedilir:
başarısız işler maliyete dahildir (needs §11.4). torch yalnız CUDA ölçümünde içe aktarılır.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from types import TracebackType

from adapt_vision.domain.resources import ResourceUsage


def dir_bytes(path: Path | None) -> int:
    if path is None or not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def _cuda_sync() -> None:
    import torch

    torch.cuda.synchronize()


def _cuda_reset_peak() -> None:
    import torch

    torch.cuda.reset_peak_memory_stats()


def _cuda_peak() -> int:
    import torch

    return int(torch.cuda.max_memory_allocated())


class ResourceMeter:
    def __init__(
        self,
        *,
        device: str,
        storage_dir: Path | None = None,
        clock: Callable[[], float] = time.perf_counter,
        cpu_clock: Callable[[], float] = time.process_time,
    ) -> None:
        if device not in ("cpu", "cuda"):
            raise ValueError(f"desteklenmeyen cihaz: {device}")
        self.device = device
        self.storage_dir = storage_dir
        self._clock, self._cpu_clock = clock, cpu_clock
        self._tokens = [0, 0]
        self.usage: ResourceUsage | None = None

    def add_tokens(self, input_tokens: int, output_tokens: int) -> None:
        if input_tokens < 0 or output_tokens < 0:
            raise ValueError("token sayısı negatif olamaz")
        self._tokens[0] += input_tokens
        self._tokens[1] += output_tokens

    def __enter__(self) -> ResourceMeter:
        if self.device == "cuda":
            _cuda_sync()
            _cuda_reset_peak()
        self._storage0 = dir_bytes(self.storage_dir)
        self._wall0, self._cpu0 = self._clock(), self._cpu_clock()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        cuda = self.device == "cuda"
        if cuda:
            _cuda_sync()
        wall = max(0.0, self._clock() - self._wall0)
        self.usage = ResourceUsage(
            device="cuda" if cuda else "cpu",
            gpu_seconds=wall if cuda else 0.0,
            cpu_seconds=max(0.0, self._cpu_clock() - self._cpu0),
            llm_input_tokens=self._tokens[0],
            llm_output_tokens=self._tokens[1],
            wall_seconds=wall,
            storage_bytes=max(0, dir_bytes(self.storage_dir) - self._storage0),
            peak_vram_bytes=_cuda_peak() if cuda else None,
            failed=exc_type is not None,
        )
