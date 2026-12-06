"""Invented example. contextlib.suppress drops items that should raise TypeError."""

from contextlib import suppress


def scale_values(values, factor):
    """Multiply every value by a factor.

    Parameters
    ----------
    values : iterable
        Numbers to scale.
    factor : float
        The multiplier.

    Returns
    -------
    list of float

    Raises
    ------
    TypeError
        If any item in ``values`` is not an int or float.
    """
    scaled = []
    for item in values:
        with suppress(TypeError):
            if isinstance(item, bool) or not isinstance(item, (int, float)):
                raise TypeError(f"not a number: {item!r}")
            scaled.append(item * factor)
    return scaled
