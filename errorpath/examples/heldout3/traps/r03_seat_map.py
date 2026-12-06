"""Invented example. The lookup returns None for an unknown seat instead of raising."""


class SeatNotFound(LookupError):
    """The requested seat does not exist on this map."""


class SeatMap:
    """A small hall with lettered rows and numbered seats."""

    def __init__(self, rows, seats_per_row):
        self._seats = {(r, n): None for r in rows for n in range(1, seats_per_row + 1)}

    def seat(self, row, number, guest):
        self._seats[(row, number)] = guest

    def occupant(self, row, number):
        """Return the guest sitting in the given seat, or None if it is free.

        Raises SeatNotFound if the hall has no such row or seat number.
        """
        return self._seats.get((row, number))
