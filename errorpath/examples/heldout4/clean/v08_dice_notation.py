"""Invented example. Parses dice notation with a doctest showing the promised ValueError."""


def parse_roll(text, max_dice=20):
    """Split dice notation into (count, sides).

    Raises ValueError if the text is not of the form "NdS" with a count
    between 1 and ``max_dice`` and at least two sides.

    >>> parse_roll("2d6")
    (2, 6)
    >>> parse_roll("d8")
    (1, 8)
    >>> parse_roll("0d6")
    Traceback (most recent call last):
        ...
    ValueError: bad dice notation: '0d6'
    """
    count_text, sep, sides_text = text.strip().lower().partition("d")
    if not sep or not sides_text.isdigit():
        raise ValueError(f"bad dice notation: {text!r}")
    if count_text and not count_text.isdigit():
        raise ValueError(f"bad dice notation: {text!r}")
    count = int(count_text) if count_text else 1
    sides = int(sides_text)
    if not 1 <= count <= max_dice or sides < 2:
        raise ValueError(f"bad dice notation: {text!r}")
    return count, sides
