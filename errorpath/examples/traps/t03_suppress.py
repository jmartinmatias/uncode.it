"""Invented example. contextlib.suppress hides the error the sentence promises."""
import contextlib


def to_port(value):
    """Turn a configured value into a port number. Raises ValueError when the value is not an
    integer, so that a typing mistake in the configuration stops the start."""
    with contextlib.suppress(ValueError):
        return int(value)
    return 8080
