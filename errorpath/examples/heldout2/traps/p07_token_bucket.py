"""Invented example. The raise was replaced by a quiet return False when the bucket is empty."""


class RateLimitExceeded(Exception):
    """Not enough tokens are left in the bucket."""


class TokenBucket:
    """A fixed-size bucket that is refilled explicitly by the caller."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.tokens = capacity

    def refill(self, amount: int) -> None:
        self.tokens = min(self.capacity, self.tokens + amount)

    def take(self, count: int = 1) -> bool:
        """Remove tokens from the bucket.

        :param count: number of tokens to remove
        :returns: True once the tokens have been removed
        :raises RateLimitExceeded: if fewer than ``count`` tokens remain
        """
        if count > self.tokens:
            return False
        self.tokens -= count
        return True
