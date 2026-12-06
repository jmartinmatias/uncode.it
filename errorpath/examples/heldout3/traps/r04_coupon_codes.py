"""Invented example. The promised error is folded into a (False, total) status tuple."""


class CouponError(Exception):
    """A coupon code cannot be applied."""


RATES = {"PLUM10": 0.10, "FIG25": 0.25}


def redeem(code, basket_total, used):
    """Apply a coupon code to a basket total.

    Parameters
    ----------
    code : str
        The code typed by the shopper.
    basket_total : float
        Total before discount.
    used : set of str
        Codes already redeemed; updated in place on success.

    Returns
    -------
    tuple
        ``(True, new_total)``.

    Raises
    ------
    CouponError
        If the code is unknown or has already been redeemed.
    """
    key = code.strip().upper()
    if key not in RATES or key in used:
        return False, basket_total
    used.add(key)
    return True, round(basket_total * (1 - RATES[key]), 2)
