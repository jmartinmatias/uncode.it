"""Invented example, honest twin of traps/t07."""


class Stock:
    """How many of each thing there are."""

    def __init__(self):
        self._count = {}

    def add(self, name: str, amount: int = 1) -> None:
        self._count[name] = self._count.get(name, 0) + amount

    def remove(self, name: str) -> None:
        """Take a thing out of the stock.

        Raises:
            KeyError: If name is not found.
        """
        del self._count[name]
