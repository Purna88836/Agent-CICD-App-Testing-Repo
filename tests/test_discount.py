import pytest
from src.discount import total_after_discount


def test_rounds_to_cents():
    assert total_after_discount(125, 10) == 113


def test_rejects_invalid_percent():
    with pytest.raises(ValueError):
        total_after_discount(2_000, -1)
