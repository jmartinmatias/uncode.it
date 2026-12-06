"""Invented example. The custom error is raised only when the shelf state cannot cover the request."""


class OutOfStock(Exception):
    """The shelf holds fewer units than were requested."""

    def __init__(self, sku: str, wanted: int, held: int) -> None:
        super().__init__(f"{sku}: wanted {wanted}, held {held}")
        self.sku, self.wanted, self.held = sku, wanted, held


class Shelf:
    """Tracks unit counts per stock keeping unit."""

    def __init__(self, counts: dict[str, int] | None = None) -> None:
        self._counts = dict(counts or {})

    def remove(self, sku: str, quantity: int) -> int:
        """Take units off the shelf and return how many remain.

        :param sku: stock keeping unit
        :param quantity: units to take; zero is allowed and changes nothing
        :raises OutOfStock: if the shelf holds fewer than ``quantity`` units,
            which includes any sku that was never stocked
        """
        held = self._counts.get(sku, 0)
        if quantity > held:
            raise OutOfStock(sku, quantity, held)
        self._counts[sku] = held - quantity
        return self._counts[sku]
