"""Invented example. Unknown items are reported, not raised; overdraw still raises."""


def reserve_stock(stock, wanted):
    """Subtract wanted quantities from stock and return unknown item codes.

    Both arguments map item code to quantity. A KeyError for an item code
    missing from stock is not re-raised; such codes are returned in a list
    so the caller can report them. Stock is only changed if all checks pass.

    Raises:
        ValueError: If a known item is wanted in a larger quantity than
            stock holds.
    """
    unknown, known = [], {}
    for code, quantity in wanted.items():
        try:
            available = stock[code]
        except KeyError:
            unknown.append(code)
            continue
        if quantity > available:
            raise ValueError(f"{code}: wanted {quantity}, have {available}")
        known[code] = quantity
    for code, quantity in known.items():
        stock[code] -= quantity
    return unknown
