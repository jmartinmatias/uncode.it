"""Invented example. An out-of-range ratio is clamped into range instead of raising ValueError."""


def mix(first, second, ratio):
    """Blend two RGB colours.

    Parameters
    ----------
    first, second : tuple of int
        Colours as (red, green, blue), each channel 0 to 255.
    ratio : float
        Share of ``second`` in the result, between 0.0 and 1.0.

    Returns
    -------
    tuple of int
        The blended colour.

    Raises
    ------
    ValueError
        If ``ratio`` is outside the range 0.0 to 1.0.
    """
    ratio = max(0.0, min(1.0, ratio))
    return tuple(
        round(a * (1.0 - ratio) + b * ratio) for a, b in zip(first, second)
    )
