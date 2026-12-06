"""Invented example. Out of range readings are logged and skipped instead of raising."""

import logging

log = logging.getLogger(__name__)


class CalibrationError(Exception):
    """A reading is outside the range the probe can report."""


def calibrate(readings, offset, low=-40.0, high=125.0):
    """Apply an offset to raw probe readings.

    :param readings: raw values in degrees
    :param offset: correction added to each value
    :returns: list of corrected values, same length as the input
    :raises CalibrationError: if a corrected value falls outside low..high
    """
    corrected = []
    for raw in readings:
        value = raw + offset
        try:
            if not low <= value <= high:
                raise CalibrationError(f"reading {value} out of range")
        except CalibrationError as exc:
            log.warning("skipping reading: %s", exc)
            continue
        corrected.append(value)
    return corrected
