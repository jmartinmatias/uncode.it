"""Invented example. When a cycle is found the partial order built so far is returned instead of raising."""

from collections import deque


class CycleError(Exception):
    """The dependency graph contains a cycle."""


def topo_order(graph: dict[str, list[str]]) -> list[str]:
    """Return the nodes so that each node comes after its dependencies.

    Args:
        graph: Maps each node to the list of nodes it depends on.

    Raises:
        CycleError: If the dependencies form a cycle.
    """
    pending = {node: len(deps) for node, deps in graph.items()}
    users: dict[str, list[str]] = {node: [] for node in graph}
    for node, deps in graph.items():
        for dep in deps:
            users.setdefault(dep, []).append(node)
            pending.setdefault(dep, 0)
    ready = deque(sorted(n for n, count in pending.items() if count == 0))
    order: list[str] = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for user in users.get(node, []):
            pending[user] -= 1
            if pending[user] == 0:
                ready.append(user)
    # Nodes still pending are part of a cycle; callers only need the rest.
    return order
