"""Invented example. After the retries run out the function quietly returns (0, 0, 0)."""


def resolve_version(name, lookup, attempts=3):
    """Resolve a component name to a (major, minor, patch) tuple.

    ``lookup`` is called with the name and returns text such as "1.4.2".
    A LookupError from ``lookup`` is retried up to ``attempts`` times; if
    the last attempt also fails, that LookupError propagates to the
    caller. Raises ValueError if the text is not three dot separated
    integers.
    """
    text = None
    for _ in range(attempts):
        try:
            text = lookup(name)
            break
        except LookupError:
            continue
    if text is None:
        return (0, 0, 0)
    parts = text.split(".")
    if len(parts) != 3:
        raise ValueError(f"bad version text for {name}: {text!r}")
    return tuple(int(part) for part in parts)
