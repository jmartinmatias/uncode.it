"""Invented example. Merging raises only when both timetables disagree about the same trip."""


def merge_timetables(base, update, strict=True):
    """Merge two timetables keyed by trip number.

    Parameters
    ----------
    base, update : dict
        Trip number to departure time as "HH:MM".
    strict : bool
        When False, ``update`` wins any disagreement.

    Returns
    -------
    dict
        A new timetable holding the trips of both.

    Raises
    ------
    ValueError
        If ``strict`` is true and a trip appears in both timetables
        with different departure times.
    """
    merged = dict(base)
    for trip, time in update.items():
        if strict and trip in merged and merged[trip] != time:
            raise ValueError(
                f"trip {trip}: {merged[trip]} conflicts with {time}"
            )
        merged[trip] = time
    return merged
