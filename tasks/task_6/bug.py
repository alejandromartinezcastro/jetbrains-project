def factorial(n):
    if n == 0:
        return 1
    result = 1
    for value in range(1, n):
        result *= value
    return result
