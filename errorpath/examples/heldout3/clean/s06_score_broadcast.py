"""Invented example. The async callback error is noted in a caller supplied list and then re-raised."""


async def broadcast_scores(scores, send, failed=None):
    """Send each team score through an async callback, highest first.

    Errors from ``send`` propagate to the caller. Before propagating,
    the team whose send failed is appended to ``failed`` if a list was
    given, so the caller can tell where the broadcast stopped.

    Returns the number of scores sent.
    """
    sent = 0
    for team, points in sorted(scores.items(), key=lambda item: -item[1]):
        try:
            await send(team, points)
        except Exception:
            if failed is not None:
                failed.append(team)
            raise
        sent += 1
    return sent
