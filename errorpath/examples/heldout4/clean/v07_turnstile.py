"""Invented example. The error depends on object state: pushing a locked turnstile raises."""


class Turnstile:
    """A coin-operated gate that counts the people let through."""

    def __init__(self, fare=2):
        self.fare = fare
        self.credit = 0
        self.passed = 0

    def insert(self, coins):
        self.credit += coins

    def push(self):
        """Let one person through and use up one fare of credit.

        :returns: the credit left after this passage
        :raises RuntimeError: if the turnstile is locked, meaning less
            than one fare of credit has been inserted
        """
        if self.credit < self.fare:
            raise RuntimeError("turnstile is locked")
        self.credit -= self.fare
        self.passed += 1
        return self.credit
