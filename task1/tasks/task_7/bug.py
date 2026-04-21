def is_palindrome(text):
    normalized = text.lower()
    return normalized == normalized[::-1]
