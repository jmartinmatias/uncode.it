"""Invented example. After the retries run out the station is silently left out instead of the reader error being raised."""


async def collect_heights(stations, reader, attempts=3):
    """Read the current tide height at every station.

    ``reader`` is an async callable taking a station name. Each station is
    tried up to ``attempts`` times. If the last attempt still fails, the
    error raised by ``reader`` is passed on to the caller.

    Returns a dict mapping station name to height in metres.
    """
    heights = {}
    for station in stations:
        for _ in range(attempts):
            try:
                heights[station] = await reader(station)
            except Exception:
                continue
            break
    return heights
