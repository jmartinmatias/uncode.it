"""Invented example. An empty window raises the custom error the docstring names."""


class EmptyWindowError(Exception):
    """No samples fall inside the requested window."""


def window_mean(samples, start, end):
    """Average the sample values whose timestamp lies in [start, end).

    :param samples: iterable of (timestamp, value) pairs
    :param start: first timestamp included
    :param end: first timestamp excluded
    :returns: arithmetic mean of the matching values
    :raises EmptyWindowError: if no sample falls inside the window
    """
    inside = [value for stamp, value in samples if start <= stamp < end]
    if not inside:
        raise EmptyWindowError(f"no samples in {start}..{end}")
    return sum(inside) / len(inside)
