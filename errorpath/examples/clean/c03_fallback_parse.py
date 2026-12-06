"""Invented example. Clean, and awkward on purpose: a ValueError is caught inside as an
ordinary step (try int, then float), and the promised ValueError still comes out at the end."""


def parse_number(text: str):
    """Read an int or a float from text.

    Raises:
        ValueError: If text is not a number.
    """
    try:
        return int(text)
    except ValueError:
        pass
    return float(text)
