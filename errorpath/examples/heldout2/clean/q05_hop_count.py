"""Invented example. Two different promised errors, each raised on its own condition."""

from collections import deque


def hop_count(graph: dict[str, set[str]], source: str, target: str) -> int:
    """Return the fewest edges on a path from source to target.

    Parameters
    ----------
    graph : dict of str to set of str
        Adjacency sets; edges are directed.
    source, target : str
        Node names.

    Raises
    ------
    KeyError
        If ``source`` is not a node of the graph.
    ValueError
        If ``target`` cannot be reached from ``source``.
    """
    if source not in graph:
        raise KeyError(source)
    seen = {source}
    queue = deque([(source, 0)])
    while queue:
        node, hops = queue.popleft()
        if node == target:
            return hops
        for neighbour in sorted(graph.get(node, ())):
            if neighbour not in seen:
                seen.add(neighbour)
                queue.append((neighbour, hops + 1))
    raise ValueError(f"{target} is not reachable from {source}")
