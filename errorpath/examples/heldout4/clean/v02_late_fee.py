"""Invented example. Computes a capped late fee and rejects negative input."""


def late_fee(days_late, daily_rate, cap=None):
    """Work out the fee for a late library return.

    :param days_late: whole days past the due date
    :param daily_rate: fee per day
    :param cap: optional maximum fee
    :returns: the fee owed
    :raises ValueError: if ``days_late`` or ``daily_rate`` is negative
    """
    if days_late < 0:
        raise ValueError("days_late must not be negative")
    if daily_rate < 0:
        raise ValueError("daily_rate must not be negative")
    fee = days_late * daily_rate
    if cap is not None and fee > cap:
        return cap
    return fee
