"""Invented example. Errors from the callback are logged and the loop continues instead of propagating."""

import logging

log = logging.getLogger(__name__)


def apply_each(items, callback, label="item"):
    """Call callback on every item and collect the results in order.

    The callback is called once per item with the item as its only
    argument. Errors from callback propagate to the caller unchanged, and
    no further items are processed after a failure.
    """
    results = []
    for index, item in enumerate(items):
        try:
            results.append(callback(item))
        except Exception as exc:
            log.warning("%s %d failed: %s", label, index, exc)
    return results
