"""Synthetic demo acceptance tests: lower and upper discount bounds."""

import pytest

from src.discount import validate_discount


@pytest.mark.parametrize("percent", [0, 10, 25])
def test_accepts_allowed_percentages(percent):
    assert validate_discount(percent) == percent


@pytest.mark.parametrize("percent", [-1, 26])
def test_rejects_out_of_range_percentages(percent):
    with pytest.raises(ValueError):
        validate_discount(percent)
