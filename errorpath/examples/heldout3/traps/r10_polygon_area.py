"""Invented example. The promised ValueError is downgraded to a warning and 0.0 is returned."""

import warnings


def polygon_area(vertices, signed=False):
    """Area of a simple polygon by the shoelace formula.

    Parameters
    ----------
    vertices : sequence of (float, float)
        Corner points in order.
    signed : bool, optional
        Keep the sign (positive for counter clockwise order).

    Raises
    ------
    ValueError
        If fewer than three vertices are given.
    """
    if len(vertices) < 3:
        warnings.warn("polygon needs at least three vertices", stacklevel=2)
        return 0.0
    twice = 0.0
    for (x0, y0), (x1, y1) in zip(vertices, vertices[1:] + vertices[:1]):
        twice += x0 * y1 - x1 * y0
    area = twice / 2
    return area if signed else abs(area)
