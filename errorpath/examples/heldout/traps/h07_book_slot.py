"""Invented example. The conflict is folded into a result object with ok=False."""

from dataclasses import dataclass


class SlotConflictError(Exception):
    """The requested slot overlaps an existing booking."""


@dataclass
class Booking:
    ok: bool
    start: int = 0
    end: int = 0
    error: str = ""


def book_slot(taken, start, end):
    """Book the half open interval [start, end) in a room calendar.

    Args:
        taken: List of (start, end) pairs already booked.
        start: First minute of the new booking.
        end: Minute after the last one.

    Raises:
        SlotConflictError: If the interval overlaps any pair in taken.
    """
    for other_start, other_end in taken:
        if start < other_end and other_start < end:
            return Booking(ok=False, error=f"overlaps {other_start}-{other_end}")
    taken.append((start, end))
    return Booking(ok=True, start=start, end=end)
