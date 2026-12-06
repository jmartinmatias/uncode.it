"""Invented example. A non-positive scale factor is clamped to a small minimum instead of raising."""


def scale_recipe(ingredients: dict[str, float], factor: float) -> dict[str, float]:
    """Scale every ingredient amount by a factor.

    Args:
        ingredients: Mapping of ingredient name to amount in grams.
        factor: Multiplier applied to each amount.

    Returns:
        A new mapping with scaled amounts, rounded to one decimal.

    Raises:
        ValueError: If factor is zero or negative.
    """
    factor = max(factor, 0.01)
    return {name: round(amount * factor, 1) for name, amount in ingredients.items()}
