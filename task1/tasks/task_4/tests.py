import pytest

from bug import second_largest


def test_second_largest_in_regular_list():
    assert second_largest([1, 4, 2, 3]) == 3


def test_second_largest_in_list_with_duplicates():
    assert second_largest([5, 5, 3]) == 5


def test_second_largest_rejects_short_input():
    with pytest.raises(ValueError):
        second_largest([1])
