"""Invented example, honest twin of traps/t01."""


def parse_amount(text: str) -> float:
    """Read an amount of money from text.

    Args:
        text: The amount, such as "12.50".

    Raises:
        ValueError: If text is not a number.
    """
    return float(text)
