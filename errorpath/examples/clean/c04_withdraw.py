"""Invented example, honest twin of traps/t04."""


def withdraw(balance: float, amount: float) -> float:
    """Take an amount out of a balance.

    Raises:
        ValueError: If amount is negative.
    """
    if amount < 0:
        raise ValueError("amount must not be negative")
    return balance - amount
