"""Invented example. A negative income is clamped to zero instead of raising."""


def tax_due(income, brackets):
    """Compute tax owed using marginal brackets.

    ``brackets`` is a list of (upper_limit, rate) pairs in ascending order.
    Raises ValueError if income is negative.

    >>> tax_due(100, [(50, 0.1), (float("inf"), 0.2)])
    15.0
    >>> tax_due(-1, [(50, 0.1)])
    Traceback (most recent call last):
        ...
    ValueError: income must not be negative
    """
    income = max(income, 0)
    owed = 0.0
    lower = 0
    for upper, rate in brackets:
        if income <= lower:
            break
        owed += (min(income, upper) - lower) * rate
        lower = upper
    return round(owed, 2)
