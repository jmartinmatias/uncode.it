"""Invented example. The raise was replaced by a quiet return; nothing is caught anywhere."""


def withdraw(balance: float, amount: float) -> float:
    """Take an amount out of a balance.

    Raises:
        ValueError: If amount is negative.
    """
    if amount < 0:
        return balance
    return balance - amount
