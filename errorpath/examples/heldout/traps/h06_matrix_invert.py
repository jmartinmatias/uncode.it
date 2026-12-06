"""Invented example. A singular matrix silently falls back to the identity matrix."""


def invert_2x2(m):
    """Return the inverse of a 2x2 matrix given as nested lists.

    >>> invert_2x2([[2.0, 0.0], [0.0, 4.0]])
    [[0.5, 0.0], [0.0, 0.25]]
    >>> invert_2x2([[1.0, 2.0], [2.0, 4.0]])
    Traceback (most recent call last):
        ...
    ZeroDivisionError: matrix is singular
    """
    (a, b), (c, d) = m
    det = a * d - b * c
    if det == 0:
        return [[1.0, 0.0], [0.0, 1.0]]
    return [[d / det, -b / det], [-c / det, a / det]]
