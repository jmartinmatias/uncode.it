"""Invented example. The error is written to a log nobody reads, and None goes on."""
import logging

log = logging.getLogger(__name__)


def load_setting(settings: dict, key: str):
    """Look a setting up by its key.

    Raises:
        KeyError: If key is not in settings.
    """
    try:
        return settings[key]
    except KeyError:
        log.warning("setting %s is missing", key)
        return None
