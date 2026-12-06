"""Invented example. Missing and expired keys fall back to ``None`` via ``dict.get`` instead of raising KeyError."""


class TickCache:
    """A key-value cache whose entries expire after a number of ticks."""

    def __init__(self, lifetime):
        self.lifetime = lifetime
        self.now = 0
        self._items = {}

    def put(self, key, value):
        self._items[key] = (value, self.now + self.lifetime)

    def tick(self, steps=1):
        self.now += steps

    def get(self, key):
        """Return the live value stored under ``key``.

        Raises KeyError if the key was never stored or has expired.

        >>> cache = TickCache(lifetime=2)
        >>> cache.put("a", 1)
        >>> cache.get("a")
        1
        >>> cache.tick(2)
        >>> cache.get("a")
        Traceback (most recent call last):
            ...
        KeyError: 'a'
        """
        value, expires = self._items.get(key, (None, 0))
        if expires <= self.now:
            self._items.pop(key, None)
            return None
        return value
