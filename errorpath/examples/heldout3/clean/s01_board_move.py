"""Invented example. A step off the edge of the board raises IndexError as documented."""

STEPS = {"n": (0, 1), "s": (0, -1), "e": (1, 0), "w": (-1, 0)}


def slide(square, direction, size=8):
    """Move a piece one square on a size by size board.

    Args:
        square: (file, rank) pair, both counted from zero.
        direction: One of "n", "s", "e", "w".
        size: Board width and height.

    Returns:
        The new (file, rank) pair.

    Raises:
        KeyError: If the direction is not recognised.
        IndexError: If the move would leave the board.
    """
    dx, dy = STEPS[direction]
    x, y = square[0] + dx, square[1] + dy
    if not (0 <= x < size and 0 <= y < size):
        raise IndexError(f"{(x, y)} is off the board")
    return x, y
