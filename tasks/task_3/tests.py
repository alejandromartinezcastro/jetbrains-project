from bug import normalize_slug


def test_slug_basic():
    assert normalize_slug(" Hello World ") == "hello-world"


def test_slug_collapses_multiple_spaces():
    assert normalize_slug("A   B   C") == "a-b-c"
