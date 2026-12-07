"""
valid-text — Level 0 Primitive

Text that is, or is not, valid Unicode, and the one way such text is repaired
(specs/level-0/valid-text/SPEC.md; proofs in proofs/lean/Uncode/Level0.lean, valid_text_*).

Python text is a list of code points. A code point from D800 to DFFF is a surrogate: half of a
pair, not a character. A JSON escape such as "\\ud800" gives one. Text that holds one is not valid.
"""

from typing import Any

__all__ = ["valid", "repaired", "valid_value"]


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


def valid_value(x: Any, seen: Any = None) -> bool:
    """False when x is, or holds anywhere inside it (a list item, a tuple item, an object's key or
    value), text that is not valid. Anything that is not text, a list, a tuple or a dict holds no
    text. A value that holds itself is looked into once."""
    if isinstance(x, str):
        return valid(x)
    if isinstance(x, (dict, list, tuple)):
        seen = set() if seen is None else seen
        if id(x) in seen:  # a value that holds itself: there is no new text in it
            return True
        seen.add(id(x))
        if isinstance(x, dict):
            return all(valid_value(k, seen) and valid_value(v, seen) for k, v in x.items())
        return all(valid_value(v, seen) for v in x)
    return True
