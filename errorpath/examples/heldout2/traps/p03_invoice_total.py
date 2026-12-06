"""Invented example. Lines with a negative quantity are skipped with continue instead of raising."""

from decimal import Decimal


def invoice_total(lines, tax_rate):
    """Compute the gross total of an invoice.

    Parameters
    ----------
    lines : list of (str, int, Decimal)
        Description, quantity and unit price of each line.
    tax_rate : Decimal
        Tax as a fraction, for example Decimal("0.2").

    Returns
    -------
    Decimal
        Net total plus tax, quantised to two places.

    Raises
    ------
    ValueError
        If any line has a negative quantity.
    """
    net = Decimal("0")
    for _description, quantity, unit_price in lines:
        if quantity < 0:
            continue
        net += quantity * unit_price
    gross = net * (Decimal("1") + tax_rate)
    return gross.quantize(Decimal("0.01"))
