"""Invented example. A parse error is absorbed for one purpose while the promised LookupError is still raised."""


def apply_discount(amount: float, code: str, codes: dict[str, str]) -> float:
    """Reduce an amount by the percentage stored for a discount code.

    The stored percentage is text such as "15". A stored value that is
    not a number counts as zero percent; that ValueError is never raised
    to the caller.

    Raises LookupError if the code is not in the table at all.
    """
    if code not in codes:
        raise LookupError(f"unknown discount code: {code}")
    try:
        percent = float(codes[code])
    except ValueError:
        percent = 0.0
    percent = min(max(percent, 0.0), 100.0)
    return round(amount * (1 - percent / 100), 2)
