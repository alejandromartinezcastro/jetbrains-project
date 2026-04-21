from bug import multiply


def test_multiply_basic():
    assert multiply(3, 4) == 12


def test_multiply_with_zero():
    assert multiply(7, 0) == 0
