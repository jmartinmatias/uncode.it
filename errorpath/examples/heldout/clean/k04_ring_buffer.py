"""Invented example. Popping from an empty buffer raises IndexError as promised."""


class RingBuffer:
    """Keeps the most recent ``size`` items."""

    def __init__(self, size):
        self.size = size
        self._items = []

    def add(self, item):
        self._items.append(item)
        del self._items[: -self.size]

    def pop_oldest(self):
        """Remove and return the oldest item.

        Returns
        -------
        object
            The item that was added first among those still held.

        Raises
        ------
        IndexError
            If the buffer holds no items.
        """
        if not self._items:
            raise IndexError("pop from empty ring buffer")
        return self._items.pop(0)
