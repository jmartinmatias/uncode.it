"""Invented example. An internal KeyError drives the alias lookup and is converted to the promised error."""


class UnknownStopError(LookupError):
    """No stop or alias matches the given name."""


def resolve_stop(name, stops, aliases):
    """Find the platform code for a bus stop.

    The exact name is tried first, then the alias table.

    Args:
        name: Stop name as typed by the rider.
        stops: Mapping of official stop name to platform code.
        aliases: Mapping of nickname to official stop name.

    Returns:
        The platform code.

    Raises:
        UnknownStopError: If the name is neither a stop nor an alias
            of one.
    """
    key = name.strip().lower()
    try:
        return stops[key]
    except KeyError:
        official = aliases.get(key)
    if official is None or official not in stops:
        raise UnknownStopError(name)
    return stops[official]
