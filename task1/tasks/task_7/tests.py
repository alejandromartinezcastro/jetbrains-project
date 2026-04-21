from bug import is_palindrome


def test_palindrome_phrase():
    assert is_palindrome("Never odd or even")


def test_non_palindrome():
    assert not is_palindrome("OpenAI")
