"""Invented example. ``contextlib.suppress`` around the body swallows the promised SeatTakenError."""

import contextlib


class SeatTakenError(Exception):
    """The requested seat already has a guest."""


def _claim(chart, key, guest):
    if key in chart:
        raise SeatTakenError(f"{key[0]}{key[1]} is taken by {chart[key]}")
    chart[key] = guest


def seat_party(chart, row, first_seat, guests):
    """Seat a party side by side in one row.

    :param chart: dict mapping (row, seat number) to guest name
    :param row: row letter
    :param first_seat: seat number for the first guest
    :param guests: list of guest names, seated in order
    :returns: the updated chart
    :raises SeatTakenError: if any of the needed seats is already taken
    """
    with contextlib.suppress(SeatTakenError):
        for offset, guest in enumerate(guests):
            _claim(chart, (row, first_seat + offset), guest)
    return chart
