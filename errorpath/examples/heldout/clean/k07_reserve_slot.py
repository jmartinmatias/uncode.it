"""Invented example. Async function that raises LookupError when no slot is accepted."""


async def reserve_slot(slots, is_free):
    """Return the first slot for which the async check ``is_free`` is true.

    :param slots: candidate slot identifiers, in order of preference
    :param is_free: async callable taking a slot and returning a bool
    :returns: the first free slot
    :raises LookupError: if every slot is busy or slots is empty
    """
    for slot in slots:
        if await is_free(slot):
            return slot
    raise LookupError("no free slot")
