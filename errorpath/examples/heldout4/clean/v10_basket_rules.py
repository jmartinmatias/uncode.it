"""Invented example. A suppress block tidies an optional key while rule errors still propagate."""

import contextlib


def apply_rule(basket, rule, label="discount"):
    """Apply a pricing rule to every line of a basket.

    ``rule(item, price)`` returns the new price, or None to leave the
    line alone. Errors from ``rule`` propagate to the caller, and the
    basket is left untouched when that happens.

    Returns a new basket dict of item to price, plus a ``label`` entry
    holding the total saved.
    """
    lines = dict(basket)
    with contextlib.suppress(KeyError):
        del lines[label]
    result = {}
    saved = 0
    for item, price in lines.items():
        new_price = rule(item, price)
        if new_price is None:
            new_price = price
        saved += price - new_price
        result[item] = new_price
    result[label] = saved
    return result
