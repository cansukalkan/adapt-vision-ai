"""Gecikme ölçümü (NFR-06, NFR-07): warm-up, iterasyon ve bağlam her zaman kaydedilir."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping
from typing import Any

import numpy as np
from pydantic import Field, NonNegativeInt, PositiveInt

from adapt_vision.domain.base import DomainModel


class TimingResult(DomainModel):
    label: str
    warmup: NonNegativeInt
    iterations: PositiveInt
    p50_seconds: float
    p95_seconds: float
    mean_seconds: float
    context: dict[str, Any] = Field(default_factory=dict)


def time_callable(
    step: Callable[[], object],
    *,
    label: str,
    warmup: int = 3,
    iterations: int = 20,
    sync: Callable[[], None] | None = None,
    context: Mapping[str, Any] | None = None,
    clock: Callable[[], float] = time.perf_counter,
) -> TimingResult:
    """`sync` GPU'da asenkron çekirdekleri beklemek için verilir (örn. torch.cuda.synchronize)."""
    if warmup < 0 or iterations < 1:
        raise ValueError("warmup >= 0 ve iterations >= 1 olmalı")
    for _ in range(warmup):
        step()
        if sync is not None:
            sync()
    durations = []
    for _ in range(iterations):
        start = clock()
        step()
        if sync is not None:
            sync()
        durations.append(clock() - start)
    arr = np.asarray(durations, dtype=float)
    return TimingResult(
        label=label,
        warmup=warmup,
        iterations=iterations,
        p50_seconds=float(np.percentile(arr, 50)),
        p95_seconds=float(np.percentile(arr, 95)),
        mean_seconds=float(arr.mean()),
        context=dict(context or {}),
    )
