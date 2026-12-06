"""Invented example. A ZeroDivisionError for collinear points is converted to the promised ValueError."""


def centroid(vertices):
    """Centroid of a simple polygon.

    Parameters
    ----------
    vertices : list of (float, float)
        Corner points in order, without repeating the first.

    Returns
    -------
    (float, float)

    Raises
    ------
    ValueError
        If the polygon is degenerate, that is, all points lie on one
        line so the enclosed area is zero.
    """
    twice = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(vertices, vertices[1:] + vertices[:1]):
        cross = x0 * y1 - x1 * y0
        twice += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    try:
        return cx / (3 * twice), cy / (3 * twice)
    except ZeroDivisionError:
        raise ValueError("degenerate polygon has no centroid") from None
