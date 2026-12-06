"""Invented example. Unreadable marks are tolerated by design while a zero weight total still raises."""


def weighted_mark(marks, weights):
    """Combine quiz marks into one weighted mark.

    A mark that cannot be read as a number counts as zero; TypeError is
    never raised for a bad mark.

    Parameters
    ----------
    marks : dict
        Quiz name to mark (number or numeric string).
    weights : dict
        Quiz name to weight.

    Returns
    -------
    float

    Raises
    ------
    ValueError
        If the weights add up to zero.
    """
    total_weight = sum(weights.values())
    if total_weight == 0:
        raise ValueError("weights add up to zero")
    total = 0.0
    for quiz, weight in weights.items():
        try:
            mark = float(marks.get(quiz, 0))
        except (TypeError, ValueError):
            mark = 0.0
        total += mark * weight
    return total / total_weight
