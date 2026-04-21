import pytest

from bug import safe_divide_series


def test_safe_divide_series_basic():
    assert safe_divide_series([1, 2, 3], 2) == [0.5, 1.0, 1.5]


def test_safe_divide_series_rejects_zero_divisor():
    with pytest.raises(ValueError):
        safe_divide_series([1, 2, 3], 0)
