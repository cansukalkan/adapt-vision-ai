import pytest

from adapt_vision.execution.benchmark import time_callable


def test_time_callable_uses_only_measured_iterations():
    calls = []
    ticks = iter([0.0, 1.0, 10.0, 12.0, 20.0, 23.0])  # süreler: 1, 2, 3
    syncs = []
    result = time_callable(
        lambda: calls.append(1), label="probe", warmup=2, iterations=3,
        sync=lambda: syncs.append(1), context={"batch": 8}, clock=lambda: next(ticks),
    )
    assert len(calls) == 5 and len(syncs) == 5  # 2 warm-up + 3 ölçüm
    assert result.p50_seconds == pytest.approx(2.0)
    assert result.mean_seconds == pytest.approx(2.0)
    assert result.p95_seconds == pytest.approx(2.9)
    assert result.context == {"batch": 8}
    assert (result.warmup, result.iterations) == (2, 3)


@pytest.mark.parametrize("warmup,iterations", [(-1, 3), (0, 0)])
def test_time_callable_rejects_invalid_counts(warmup, iterations):
    with pytest.raises(ValueError):
        time_callable(lambda: None, label="x", warmup=warmup, iterations=iterations)
