"""Invented example. A full carriage comes back as a result object while a bad party size raises."""

from dataclasses import dataclass


@dataclass
class BookingResult:
    ok: bool
    seats: tuple = ()
    reason: str = ""


def book_seats(free_seats, party_size, together=True):
    """Reserve seats in a carriage.

    Args:
        free_seats: Sorted list of free seat numbers; taken seats are
            removed from it.
        party_size: Number of seats wanted.
        together: Require consecutive seat numbers.

    Returns:
        A BookingResult. A carriage without enough room is returned
        rather than raised, as a result with ``ok`` False.

    Raises:
        ValueError: If ``party_size`` is less than one.
    """
    if party_size < 1:
        raise ValueError("party_size must be at least one")
    for start in range(len(free_seats) - party_size + 1):
        block = free_seats[start:start + party_size]
        if not together or block[-1] - block[0] == party_size - 1:
            del free_seats[start:start + party_size]
            return BookingResult(True, tuple(block))
    return BookingResult(False, reason="not enough room")
