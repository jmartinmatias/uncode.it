"""Invented example. A return inside finally discards the MarkupError that was raised."""

import re


class MarkupError(Exception):
    """Tags are not properly nested."""


def close_order(text):
    """List tag names in the order they are closed.

    :param text: markup such as ``"<b><i>x</i></b>"``
    :returns: list of tag names, innermost first
    :raises MarkupError: when a closing tag does not match the most
        recently opened tag, or when a tag is never closed
    """
    stack = []
    closed = []
    try:
        for name in re.findall(r"<(/?[a-z]+)>", text):
            if not name.startswith("/"):
                stack.append(name)
            elif not stack or stack.pop() != name[1:]:
                raise MarkupError(f"unexpected </{name[1:]}>")
            else:
                closed.append(name[1:])
        if stack:
            raise MarkupError(f"unclosed <{stack[-1]}>")
    finally:
        return closed
