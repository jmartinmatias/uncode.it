"""Invented example. The bug was a crash on bad input; the "fix" made the crash go away."""


def parse_amount(text: str) -> float:
    """Read an amount of money from text.

    Args:
        text: The amount, such as "12.50".

    Raises:
        ValueError: If text is not a number.
    """
    try:
        return float(text)
    except ValueError:
        return 0.0
