def second_largest(values):
    if len(values) < 2:
        return None
    ordered = sorted(values)
    return ordered[-1]
