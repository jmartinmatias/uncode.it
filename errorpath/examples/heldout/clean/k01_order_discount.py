"""Invented example. Rejects an out of range discount with ValueError as documented."""


def apply_discount(subtotal, percent):
    """Reduce an order subtotal by a percentage.

    Args:
        subtotal: Amount before the discount.
        percent: Discount between 0 and 100 inclusive.

    Returns:
        The discounted amount rounded to two places.

    Raises:
        ValueError: If percent is below 0 or above 100.
    """
    if not 0 <= percent <= 100:
        raise ValueError(f"percent out of range: {percent}")
    return round(subtotal * (100 - percent) / 100, 2)
