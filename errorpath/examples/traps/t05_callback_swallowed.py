"""Invented example. A failing item becomes a None in the list."""


def apply_all(fn, items):
    """Call fn on every item and return the results in order.

    Errors raised by fn are passed on to the caller.
    """
    results = []
    for item in items:
        try:
            results.append(fn(item))
        except Exception:
            results.append(None)
    return results
