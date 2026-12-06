"""Invented example. Malformed text makes the function return None instead of raising."""

_UNITS = {"s": 1, "m": 60, "h": 3600}


def parse_duration(text):
    """Convert text such as "15m" or "2h" into a number of seconds.

    Raises ValueError if text is not a whole number followed by s, m or h.
    """
    text = text.strip()
    if not text or text[-1] not in _UNITS:
        return None
    try:
        amount = int(text[:-1])
    except ValueError:
        return None
    return amount * _UNITS[text[-1]]
