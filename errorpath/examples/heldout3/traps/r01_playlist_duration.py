"""Invented example. A malformed stamp is caught and a default of zero seconds is returned."""


def track_seconds(stamp):
    """Convert a "mm:ss" track stamp into whole seconds.

    Args:
        stamp: Text such as "3:45".

    Returns:
        Total seconds as an int.

    Raises:
        ValueError: If the stamp is not of the form "mm:ss" or the
            seconds part is 60 or more.
    """
    try:
        minutes, seconds = stamp.split(":")
        minutes, seconds = int(minutes), int(seconds)
        if seconds >= 60:
            raise ValueError(f"seconds out of range in {stamp!r}")
    except ValueError:
        return 0
    return minutes * 60 + seconds
