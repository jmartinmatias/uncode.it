"""Invented example. A low-level ValueError is caught and re-raised as the promised ValueError with context."""

_WINDOWS = {"sec": 1, "min": 60, "hour": 3600}


def parse_limit(spec: str, default_window: str = "min") -> tuple[int, int]:
    """Parse a rate limit such as "30/min" into (count, window_seconds).

    A spec without a slash uses ``default_window``. Raises ValueError if
    the count is not a positive whole number or the window name is not
    one of sec, min, hour.
    """
    count_text, _, window = spec.strip().partition("/")
    window = window.strip() or default_window
    try:
        count = int(count_text)
    except ValueError:
        raise ValueError(f"bad count in rate limit {spec!r}") from None
    if count < 1:
        raise ValueError(f"count must be positive in rate limit {spec!r}")
    if window not in _WINDOWS:
        raise ValueError(f"unknown window {window!r} in rate limit {spec!r}")
    return count, _WINDOWS[window]
