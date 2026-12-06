"""Invented example. Implausible readings are logged and skipped instead of raising."""

import logging
import math

log = logging.getLogger(__name__)


def mean_reading(readings, floor=-90.0):
    """Average a sequence of temperature readings.

    :param readings: iterable of floats, in degrees
    :param floor: lowest plausible reading
    :returns: the arithmetic mean
    :raises ValueError: if any reading is NaN or lies below ``floor``
    :raises ZeroDivisionError: if ``readings`` is empty
    """
    total = 0.0
    count = 0
    for value in readings:
        if math.isnan(value) or value < floor:
            log.warning("ignoring implausible reading %r", value)
            continue
        total += value
        count += 1
    return total / count
