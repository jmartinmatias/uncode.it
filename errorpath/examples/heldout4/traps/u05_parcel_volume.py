"""Invented example. Malformed parcels are skipped in the loop instead of raising ValueError."""


def total_volume(specs, unit_scale=1.0):
    """Add up the volume of parcels given as "LxWxH" strings.

    Args:
        specs: Iterable of strings such as "30x20x10".
        unit_scale: Factor applied to every side before multiplying.

    Returns:
        The summed volume as a float.

    Raises:
        ValueError: If any spec does not have exactly three numeric,
            positive sides.
    """
    total = 0.0
    for spec in specs:
        parts = spec.lower().split("x")
        if len(parts) != 3:
            continue
        try:
            sides = [float(p) * unit_scale for p in parts]
        except ValueError:
            continue
        if min(sides) <= 0:
            continue
        total += sides[0] * sides[1] * sides[2]
    return total
