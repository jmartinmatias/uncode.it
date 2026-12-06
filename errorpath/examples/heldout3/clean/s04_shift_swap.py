"""Invented example. A KeyError from the roster dict is converted to the promised custom error."""


class UnknownWorkerError(Exception):
    """A name is not on the roster."""


def swap_shifts(roster, first, second):
    """Return a new roster with the shifts of two workers exchanged.

    :param roster: dict mapping worker name to shift label
    :param first: name of one worker
    :param second: name of the other worker
    :raises UnknownWorkerError: if either name is not on the roster
    """
    try:
        a, b = roster[first], roster[second]
    except KeyError as exc:
        raise UnknownWorkerError(f"not on roster: {exc.args[0]}") from exc
    swapped = dict(roster)
    swapped[first], swapped[second] = b, a
    return swapped
