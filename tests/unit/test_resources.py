import pytest
from pydantic import ValidationError

from adapt_vision.domain.resources import BUDGET_KEYS, ResourceUsage, total_usage
from adapt_vision.execution import resources
from adapt_vision.execution.resources import ResourceMeter


class FakeClock:
    def __init__(self, *values: float) -> None:
        self.values = list(values)

    def __call__(self) -> float:
        return self.values.pop(0)


def test_budget_vector_has_exactly_the_needs_keys():
    """needs §11.2: bütçe vektörü anahtarları."""
    usage = ResourceUsage(device="cpu", cpu_seconds=2.5)
    assert tuple(usage.budget_vector()) == BUDGET_KEYS
    assert usage.budget_vector()["cpu_seconds"] == 2.5
    with pytest.raises(ValidationError):
        ResourceUsage(device="cpu", gpu_seconds=-1.0)


def test_total_usage_sums_and_keeps_failures_and_peak():
    a = ResourceUsage(device="cpu", cpu_seconds=1.0, wall_seconds=2.0, llm_input_tokens=10)
    b = ResourceUsage(device="cuda", gpu_seconds=3.0, wall_seconds=3.0, peak_vram_bytes=100,
                      failed=True)
    c = ResourceUsage(device="cuda", gpu_seconds=1.0, peak_vram_bytes=250)
    total = total_usage([a, b, c])
    assert total.device == "cuda" and total.failed
    assert total.gpu_seconds == 4.0 and total.wall_seconds == 5.0
    assert total.llm_input_tokens == 10 and total.peak_vram_bytes == 250
    with pytest.raises(ValueError):
        total_usage([])


def test_cpu_meter_measures_wall_cpu_tokens_and_storage(tmp_path):
    meter = ResourceMeter(device="cpu", storage_dir=tmp_path, clock=FakeClock(10.0, 14.5),
                          cpu_clock=FakeClock(1.0, 3.0))
    with meter:
        (tmp_path / "out.bin").write_bytes(b"x" * 1234)
        meter.add_tokens(100, 20)
    u = meter.usage
    assert u.wall_seconds == 4.5 and u.cpu_seconds == 2.0 and u.gpu_seconds == 0.0
    assert u.storage_bytes == 1234 and u.llm_input_tokens == 100 and u.llm_output_tokens == 20
    assert u.peak_vram_bytes is None and not u.failed


def test_failed_job_is_still_charged():
    """needs §11.4: başarısız işler gerçek maliyete dahildir."""
    meter = ResourceMeter(device="cpu", clock=FakeClock(0.0, 7.0), cpu_clock=FakeClock(0.0, 1.0))
    with pytest.raises(RuntimeError), meter:
        raise RuntimeError("fit çöktü")
    assert meter.usage.failed and meter.usage.wall_seconds == 7.0


def test_cuda_meter_reports_gpu_seconds_and_peak_vram(monkeypatch):
    calls = []
    monkeypatch.setattr(resources, "_cuda_sync", lambda: calls.append("sync"))
    monkeypatch.setattr(resources, "_cuda_reset_peak", lambda: calls.append("reset"))
    monkeypatch.setattr(resources, "_cuda_peak", lambda: 2048)
    meter = ResourceMeter(device="cuda", clock=FakeClock(0.0, 5.0), cpu_clock=FakeClock(0.0, 0.5))
    with meter:
        pass
    assert meter.usage.gpu_seconds == 5.0 and meter.usage.cpu_seconds == 0.5
    assert meter.usage.peak_vram_bytes == 2048 and calls == ["sync", "reset", "sync"]


def test_meter_rejects_unknown_device_and_negative_tokens():
    with pytest.raises(ValueError):
        ResourceMeter(device="tpu")
    meter = ResourceMeter(device="cpu")
    with pytest.raises(ValueError):
        meter.add_tokens(-1, 0)
