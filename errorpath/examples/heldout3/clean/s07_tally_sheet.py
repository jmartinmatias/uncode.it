"""Invented example. The error depends on object state: closing a tally twice raises RuntimeError."""


class TallySheet:
    """Counts votes for named options until it is closed."""

    def __init__(self, options):
        self._counts = dict.fromkeys(options, 0)
        self._closed = False

    def vote(self, option):
        if not self._closed and option in self._counts:
            self._counts[option] += 1

    def close(self):
        """Close the sheet and return the winning option.

        Returns
        -------
        str or None
            The option with the most votes, or None when there are
            no options at all.

        Raises
        ------
        RuntimeError
            If the sheet has already been closed.
        """
        if self._closed:
            raise RuntimeError("tally sheet is already closed")
        self._closed = True
        try:
            return max(self._counts, key=self._counts.get)
        except ValueError:
            return None
