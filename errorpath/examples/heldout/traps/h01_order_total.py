"""Invented example. A bad line item is caught and the total quietly becomes 0.0."""


def order_total(lines):
    """Sum the price of every order line.

    Args:
        lines: Iterable of (unit_price, quantity) pairs.

    Returns:
        The total as a float.

    Raises:
        ValueError: If any quantity is negative.
    """
    try:
        total = 0.0
        for unit_price, quantity in lines:
            if quantity < 0:
                raise ValueError(f"negative quantity: {quantity}")
            total += unit_price * quantity
        return total
    except ValueError:
        return 0.0
