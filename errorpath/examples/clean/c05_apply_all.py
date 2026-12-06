"""Invented example, honest twin of traps/t05."""


def apply_all(fn, items):
    """Call fn on every item and return the results in order.

    Errors raised by fn are passed on to the caller.
    """
    return [fn(item) for item in items]
