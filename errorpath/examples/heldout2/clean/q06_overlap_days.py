"""Invented example. A doctest documents the error, and the code raises it for an inverted range."""

from datetime import date


def overlap_days(first: tuple[date, date], second: tuple[date, date]) -> int:
    """Count the days two inclusive date ranges have in common.

    Each range is a (start, end) pair and must not be inverted.

    >>> overlap_days((date(2030, 5, 1), date(2030, 5, 10)),
    ...              (date(2030, 5, 8), date(2030, 5, 20)))
    3
    >>> overlap_days((date(2030, 5, 9), date(2030, 5, 1)),
    ...              (date(2030, 5, 1), date(2030, 5, 2)))
    Traceback (most recent call last):
        ...
    ValueError: range ends before it starts
    """
    for start, end in (first, second):
        if end < start:
            raise ValueError("range ends before it starts")
    latest_start = max(first[0], second[0])
    earliest_end = min(first[1], second[1])
    return max(0, (earliest_end - latest_start).days + 1)
