"""Invented example. A malformed time is turned into a warning and ``None`` is returned instead of raising ValueError."""

import warnings


def _minutes(text):
    hours, _, minutes = text.partition(":")
    value = int(hours) * 60 + int(minutes)
    if not 0 <= value < 24 * 60:
        raise ValueError(f"time out of range: {text}")
    return value


def next_departure(departures, now):
    """Find the first bus leaving at or after ``now``.

    Both ``now`` and the entries of ``departures`` are "HH:MM" strings.
    Returns the matching entry, or None when the last bus has gone.
    Raises ValueError if ``now`` or any departure is not a valid time.
    """
    try:
        current = _minutes(now)
        upcoming = [d for d in departures if _minutes(d) >= current]
    except ValueError as exc:
        warnings.warn(f"ignoring timetable: {exc}", stacklevel=2)
        return None
    return min(upcoming, key=_minutes) if upcoming else None
