"""Invented example. The error is caught only to add a note, then re-raised as is."""


class InsufficientFunds(Exception):
    """The account balance does not cover the amount."""


class Account:
    """A toy ledger account holding a balance in whole cents."""

    def __init__(self, name, balance=0):
        self.name = name
        self.balance = balance

    def _check(self, amount):
        if amount > self.balance:
            raise InsufficientFunds(f"need {amount}, have {self.balance}")

    def withdraw(self, amount):
        """Take amount out of the account and return the new balance.

        Raises InsufficientFunds when amount is larger than the balance;
        the balance is left unchanged in that case.
        """
        try:
            self._check(amount)
        except InsufficientFunds as exc:
            exc.add_note(f"account: {self.name}")
            raise
        self.balance -= amount
        return self.balance
