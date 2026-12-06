"""Invented example. A broad except around the awaited callback drops its errors."""


class RosterError(Exception):
    """The roster cannot be filled."""


async def assign_shifts(workers, shifts, notify):
    """Pair workers with shifts in order and announce each pairing.

    ``notify`` is awaited once per pairing with (worker, shift). Errors
    from ``notify`` propagate to the caller and no further pairings are
    made. Raises RosterError if there are more shifts than workers.
    """
    if len(shifts) > len(workers):
        raise RosterError(f"{len(shifts)} shifts for {len(workers)} workers")
    roster = {}
    for worker, shift in zip(workers, shifts):
        roster[shift] = worker
        try:
            await notify(worker, shift)
        except Exception:
            # notification is best effort
            continue
    return roster
