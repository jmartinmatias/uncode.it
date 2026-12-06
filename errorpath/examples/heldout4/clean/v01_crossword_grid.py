"""Invented example. Places a word in a crossword grid and raises on any conflict."""


def place_word(grid, word, row, col, down=False):
    """Write a word into a crossword grid.

    Args:
        grid: List of lists of single characters, "." meaning empty.
        word: The word to place.
        row: Starting row.
        col: Starting column.
        down: Place downwards instead of across.

    Returns:
        The grid, modified in place.

    Raises:
        ValueError: If the word runs off the grid or clashes with a
            letter that is already there.
    """
    cells = [(row + i, col) if down else (row, col + i) for i in range(len(word))]
    for (r, c), letter in zip(cells, word):
        if r < 0 or c < 0 or r >= len(grid) or c >= len(grid[r]):
            raise ValueError(f"{word!r} does not fit at ({row}, {col})")
        if grid[r][c] not in (".", letter):
            raise ValueError(f"{word!r} clashes at ({r}, {c})")
    for (r, c), letter in zip(cells, word):
        grid[r][c] = letter
    return grid
