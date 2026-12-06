"""Invented example. A non square matrix raises ValueError, as the doctest shows."""


def trace(matrix):
    """Return the sum of the main diagonal of a square matrix.

    >>> trace([[1, 2], [3, 4]])
    5
    >>> trace([[1, 2, 3], [4, 5, 6]])
    Traceback (most recent call last):
        ...
    ValueError: matrix is not square: 2x3
    """
    rows = len(matrix)
    for row in matrix:
        if len(row) != rows:
            raise ValueError(f"matrix is not square: {rows}x{len(row)}")
    return sum(matrix[i][i] for i in range(rows))
