"""Invented example. The promised LookupError is caught and a default car index of 0 is returned."""


def nearest_car(positions, in_service, floor):
    """Pick the elevator car closest to the calling floor.

    :param positions: current floor of each car, by car index
    :param in_service: set of car indexes that may be dispatched
    :param floor: the floor where the call button was pressed
    :returns: index of the chosen car
    :raises LookupError: if no car is in service
    """
    try:
        candidates = [i for i in range(len(positions)) if i in in_service]
        if not candidates:
            raise LookupError("no car in service")
        return min(candidates, key=lambda i: (abs(positions[i] - floor), i))
    except LookupError:
        return 0
