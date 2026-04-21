from bug import sum_inclusive


def test_sum_inclusive_zero():
    assert sum_inclusive(0) == 0


def test_sum_inclusive_five():
    assert sum_inclusive(5) == 15
