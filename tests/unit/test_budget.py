import pytest

from adapt_vision.domain.errors import AdaptError, ErrorCode
from adapt_vision.execution.budget import BudgetLedger


def test_reserve_and_settle_respect_vector_limit():
    """needs §11.2: spent + reserved + aday ≤ B; sınırsız kaynaklar yalnız kaydedilir."""
    ledger = BudgetLedger({"gpu_seconds": 100.0})
    r = ledger.reserve({"gpu_seconds": 60.0, "cpu_seconds": 500.0})
    assert not ledger.fits({"gpu_seconds": 41.0}) and ledger.fits({"gpu_seconds": 40.0})
    ledger.settle(r, {"gpu_seconds": 30.0, "cpu_seconds": 25.0})
    assert ledger.spent["gpu_seconds"] == 30.0 and ledger.spent["cpu_seconds"] == 25.0
    assert ledger.remaining() == {"gpu_seconds": 70.0}


def test_over_budget_reservation_is_structured_error():
    """needs §17: BUDGET_EXCEEDED yapılandırılmış hata kodu."""
    ledger = BudgetLedger({"gpu_seconds": 10.0})
    with pytest.raises(AdaptError) as err:
        ledger.reserve({"gpu_seconds": 11.0})
    assert err.value.code is ErrorCode.BUDGET_EXCEEDED


def test_overshoot_is_recorded_and_blocks_later_reservations():
    """needs §11.4: gerçek maliyet rezervi aşabilir; aşım harcamada görünür."""
    ledger = BudgetLedger({"wall_seconds": 10.0})
    r = ledger.reserve({"wall_seconds": 5.0})
    ledger.settle(r, {"wall_seconds": 12.0})
    assert ledger.remaining()["wall_seconds"] == -2.0 and not ledger.fits({})


def test_settle_twice_and_bad_vectors_fail():
    ledger = BudgetLedger({"gpu_seconds": 10.0})
    r = ledger.reserve({"gpu_seconds": 1.0})
    ledger.settle(r, {})
    with pytest.raises(ValueError):
        ledger.settle(r, {})
    for bad in ({}, {"gpu_hours": 1.0}, {"gpu_seconds": 0.0}):
        with pytest.raises(ValueError):
            BudgetLedger(bad)
    with pytest.raises(ValueError):
        ledger.reserve({"gpu_seconds": -1.0})
