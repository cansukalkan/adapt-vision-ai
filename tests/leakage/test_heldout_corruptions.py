import pytest

from adapt_vision.data.corruptions import dev_conditions, heldout_conditions, require_dev
from adapt_vision.domain.errors import ErrorCode, SplitViolation


def test_heldout_corruptions_are_blocked_in_development():
    """needs §12.2: geliştirmede görülmeyen şiddet dış dayanıklılık testi için ayrılır."""
    for spec in heldout_conditions():
        with pytest.raises(SplitViolation) as exc:
            require_dev(spec)
        assert exc.value.code is ErrorCode.SPLIT_VIOLATION
        assert exc.value.details == {"condition": spec.name}
    for spec in dev_conditions():
        require_dev(spec)
