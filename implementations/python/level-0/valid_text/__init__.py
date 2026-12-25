"""
valid-text — Level 0 Primitive

Text that is, or is not, valid Unicode, and the one way such text is repaired
(specs/level-0/valid-text/SPEC.md; proofs in proofs/lean/Uncode/Level0.lean, valid_text_*).

Python text is a list of code points. A code point from D800 to DFFF is a surrogate: half of a
pair, not a character. A JSON escape such as "\\ud800" gives one. Text that holds one is not valid.
"""

from typing import Any

__all__ = ["MAX_DEPTH", "valid", "repaired", "too_deep", "valid_value"]

# How many lists and objects may lie one inside the other in a value. A value nested deeper is
# refused, here and by hash, in every language (7 Dec 2026: until then Go looked 1000 levels down
# and took what lay deeper as valid, and Python stopped with a RecursionError near 490 levels).
# 200 is what the hash of every language takes with room to spare: Python's, the narrowest, takes 490.
MAX_DEPTH = 200


def valid(text: str) -> bool:
    """True exactly when the text holds no surrogate. (Strict UTF-8 refuses exactly those.)"""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def repaired(text: str) -> str:
    """The text with each high surrogate that is followed by a low one joined with it into the one
    character the pair stands for, and every other surrogate read as U+FFFD. Valid text comes back
    as it is. This is what TypeScript's UTF-8 encoder and Go's JSON reader do."""
    if valid(text):
        return text
    return text.encode("utf-16-be", "surrogatepass").decode("utf-16-be", "replace")


def _inside(x: Any):
    """What a list, a tuple or a dict holds: its items, or its keys and its values."""
    if isinstance(x, dict):
        return list(x) + list(x.values())
    return x


def too_deep(x: Any, limit: int = MAX_DEPTH) -> bool:
    """True when x holds more than `limit` lists, tuples and dicts one inside the other. A value
    that holds itself is too deep: it never ends. The walk keeps its own count and its own list of
    what is left to look at, so it never stops with a RecursionError, however deep x is."""
    entered = {}  # id of a list or dict -> the greatest depth at which it has been entered
    todo = [(x, 0)]
    while todo:
        v, depth = todo.pop()
        if not isinstance(v, (dict, list, tuple)):
            continue
        if depth >= limit:
            return True
        if entered.get(id(v), -1) >= depth:  # looked into before, at least as deep down as now
            continue
        entered[id(v)] = depth
        todo.extend((item, depth + 1) for item in _inside(v))
    return False


def valid_value(x: Any, limit: int = MAX_DEPTH) -> bool:
    """True exactly when x is not too deep (too_deep, with the same limit) and every text in it (a
    list item, a tuple item, an object's key or value) is valid. Anything that is not text, a list,
    a tuple or a dict holds no text. So a value this accepts holds no text that is not valid, at
    any depth (valid_text_value_checked_cannot_miss). One walk, the same as too_deep's."""
    entered = {}
    todo = [(x, 0)]
    texts = []  # looked at together at the end: two halves of a pair, side by side, are still two halves
    while todo:
        v, depth = todo.pop()
        if isinstance(v, str):
            texts.append(v)
        elif isinstance(v, (dict, list, tuple)):
            if depth >= limit:
                return False
            if entered.get(id(v), -1) >= depth:
                continue
            entered[id(v)] = depth
            for item in _inside(v):
                if type(item) is str:
                    texts.append(item)
                elif item is not None:
                    todo.append((item, depth + 1))
    return valid("".join(texts))
