"""Invented example. Unknown ids are reported in the result, while a wrong argument type raises."""


def find_lockers(assignments, member_ids):
    """Look up locker numbers for several members at once.

    KeyError is never raised for an unknown member: such ids are
    collected in the second item of the result instead.

    :param assignments: mapping of member id to locker number
    :param member_ids: list or tuple of member ids
    :returns: ``(found, missing)`` where found maps id to locker
    :raises TypeError: if ``member_ids`` is a single string rather than
        a collection of ids
    """
    if isinstance(member_ids, str):
        raise TypeError("member_ids must be a collection, not a str")
    found = {}
    missing = []
    for member in member_ids:
        try:
            found[member] = assignments[member]
        except KeyError:
            missing.append(member)
    return found, missing
