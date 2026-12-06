"""Invented example. A cache miss is caught internally; scorer errors still reach the caller."""


def rank_dishes(dishes, scorer, weights=None):
    """Order dishes from best to worst using a scoring callback.

    ``scorer`` is called once per distinct dish. Any exception raised by
    ``scorer`` is passed on to the caller unchanged. A dish missing from
    ``weights`` is not an error and is not re-raised: its weight
    defaults to 1.0.

    Raises ValueError if ``dishes`` is empty.
    """
    if not dishes:
        raise ValueError("no dishes to rank")
    weights = weights or {}
    cache = {}
    scored = []
    for dish in dishes:
        try:
            base = cache[dish]
        except KeyError:
            base = cache[dish] = scorer(dish)
        try:
            weight = weights[dish]
        except KeyError:
            weight = 1.0
        scored.append((base * weight, dish))
    scored.sort(key=lambda pair: -pair[0])
    return [dish for _, dish in scored]
