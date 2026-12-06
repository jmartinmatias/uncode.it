"""Invented example. A control-flow signal is caught internally while every other visitor error propagates."""


class SkipChildren(Exception):
    """Raised by a visitor to stop descending below the current node."""


def walk_tree(node: dict, visitor, depth: int = 0) -> int:
    """Visit a nested dict tree depth first and count the visited nodes.

    Args:
        node: A dict with an optional "children" list of similar dicts.
        visitor: Called as ``visitor(node, depth)`` for every node.
        depth: Depth of ``node``; callers normally leave this at zero.

    Raises:
        Exception: Any error raised by ``visitor`` is passed on unchanged.
            The one exception is SkipChildren, which is consumed here and
            not re-raised; it only prunes the subtree.
    """
    try:
        visitor(node, depth)
    except SkipChildren:
        return 1
    count = 1
    for child in node.get("children", []):
        count += walk_tree(child, visitor, depth + 1)
    return count
