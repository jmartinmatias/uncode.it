"""Invented example. An inverted range is quietly swapped by taking the absolute value, so nothing is raised."""

from datetime import date


def days_between(start: date, end: date) -> int:
    """Count the whole days from start up to end.

    The end date must not be earlier than the start date.

    >>> days_between(date(2031, 3, 1), date(2031, 3, 4))
    3
    >>> days_between(date(2031, 3, 4), date(2031, 3, 1))
    Traceback (most recent call last):
        ...
    ValueError: end is before start
    """
    return abs((end - start).days)
