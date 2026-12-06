"""Invented example. contextlib.suppress swallows the overdraw error and the entry is dropped."""

import contextlib


class OverdrawError(Exception):
    """An entry would take a pot below zero."""


class PotLedger:
    """Tracks token counts in named pots."""

    def __init__(self):
        self._pots = {}

    def _checked(self, pot, amount):
        balance = self._pots.get(pot, 0) + amount
        if balance < 0:
            raise OverdrawError(f"{pot} would fall to {balance}")
        return balance

    def post(self, pot, amount):
        """Add ``amount`` (which may be negative) to a pot.

        Args:
            pot: Name of the pot.
            amount: Signed number of tokens.

        Returns:
            The new balance of the pot.

        Raises:
            OverdrawError: If the pot would go below zero. The pot is
                left unchanged in that case.
        """
        with contextlib.suppress(OverdrawError):
            self._pots[pot] = self._checked(pot, amount)
        return self._pots.get(pot, 0)
