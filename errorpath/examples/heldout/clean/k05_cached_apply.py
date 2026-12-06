"""Invented example. A cache miss KeyError is handled inside; callback errors pass on."""


def cached_apply(cache, key, callback):
    """Return cache[key], computing it with callback(key) on a miss.

    The KeyError from the cache lookup is never raised to the caller; a
    miss simply triggers the computation. Errors from callback propagate
    to the caller, and nothing is stored in the cache when that happens.
    """
    try:
        return cache[key]
    except KeyError:
        pass
    value = callback(key)
    cache[key] = value
    return value
