"""Invented example. A return inside finally throws the error away."""


def mean(values: list) -> float:
    """The mean of the values.

    :param values: the numbers
    :raises ZeroDivisionError: if values is empty
    """
    result = 0.0
    try:
        result = sum(values) / len(values)
    finally:
        return result
