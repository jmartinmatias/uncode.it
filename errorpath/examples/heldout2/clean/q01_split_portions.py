"""Invented example. A straightforward argument check that raises as documented."""


def split_portions(total_grams: float, servings: int) -> list[float]:
    """Divide a batch into equal portions.

    Args:
        total_grams: Weight of the whole batch.
        servings: Number of portions to produce.

    Returns:
        A list with one weight per serving.

    Raises:
        ValueError: If servings is less than one or the weight is negative.
    """
    if servings < 1:
        raise ValueError("servings must be at least 1")
    if total_grams < 0:
        raise ValueError("total_grams must not be negative")
    portion = round(total_grams / servings, 2)
    return [portion] * servings
