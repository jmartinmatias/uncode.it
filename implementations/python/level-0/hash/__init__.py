"""
hash — Level 0 Primitive

A fingerprint of a value: 64 hex characters, the same for equal values and the same in every
language. It is SHA-256 over a canonical encoding of the value (specs/level-0/hash/SPEC.md).
"""

import hashlib
import importlib.util
import math
import os
import struct
from typing import Any

__all__ = ["hash_value", "canonical"]

_spec = importlib.util.spec_from_file_location(
    "uncode_level0_valid_text_for_hash",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "valid_text", "__init__.py"))
_valid_text = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_valid_text)


TOO_DEEP = f"hash: a value nested deeper than {_valid_text.MAX_DEPTH} lists and objects has no canonical encoding"


def _number(x: Any) -> bytes:
    if isinstance(x, float):
        if math.isnan(x):
            return b"dnan"
        if math.isinf(x):
            return b"dinf" if x > 0 else b"d-inf"
        if x == math.floor(x):
            return b"di" + str(int(x)).encode()
        return b"dx" + struct.pack(">d", x).hex().encode()
    # its digits, as JSON writes them. (24 Dec 2026: str was asked, which gives the name of a member of
    # `class Level(int, Enum)`: a log that held one was sealed over the name and stored the number.)
    return b"di" + int.__repr__(x).encode()


def _utf8(text: str) -> bytes:
    """UTF-8 of the text, with each lone surrogate (a JSON escape such as "\\ud800" gives one) taken as
    U+FFFD. TypeScript and Go already did so (Go's JSON reader replaces it before any code sees it);
    until 29 Nov 2026 Python refused such text, so one log got two verdicts. A pair of surrogates
    is the one character it stands for, as in TypeScript. (7 Dec 2026: the repair is the level 0
    brick valid-text, which hash, record and the keeper now share.)"""
    return _valid_text.repaired(text).encode("utf-8")


def canonical(value: Any) -> bytes:
    """The canonical encoding of *value*: equal values give equal bytes.

    Raises:
        TypeError: for a value with no encoding (a function, a set, a dict key that is not text,
            a value nested deeper than valid-text's MAX_DEPTH lists and objects).
    """
    return _canonical(value, _valid_text.MAX_DEPTH)


def _canonical(value: Any, room: int) -> bytes:
    """room: how many more lists and objects may lie inside one another from here down. (7 Dec
    2026: there was no count, so a value nested about 490 deep, or one that holds itself, stopped
    Python with a RecursionError, and Go's process with a stack overflow nothing can catch.)

    The walk keeps its own list of what is still to write and does not call itself. (7 Dec 2026:
    it called itself once per list or object, so a caller already about 580 calls deep got a bare
    RecursionError for a value 200 deep, which has a hash.) Values are taken in the order they are
    written, so the first fault met is the same one as before."""
    out: list[bytes] = []
    todo: list[tuple[Any, int]] = [(value, room)]
    while todo:
        value, room = todo.pop()
        if value is None:
            out.append(b"n")
        elif isinstance(value, bool):
            out.append(b"t" if value else b"f")
        elif isinstance(value, (int, float)):
            out.append(_number(value))
        elif isinstance(value, str):
            raw = _utf8(value)
            out.append(b"s" + str(len(raw)).encode() + b":" + raw)
        elif isinstance(value, (list, tuple, dict)) and room <= 0:
            raise TypeError(TOO_DEEP)
        elif isinstance(value, (list, tuple)):
            out.append(b"l" + str(len(value)).encode() + b":")
            todo.extend((x, room - 1) for x in reversed(value))
        elif isinstance(value, dict):
            if not all(isinstance(k, str) for k in value):
                raise TypeError("hash: every key of an object must be text")
            keys = sorted(value, key=_utf8)
            if any(_utf8(a) == _utf8(b) for a, b in zip(keys, keys[1:])):
                # two keys that differ only in lone surrogates would be written as the same bytes twice (30 Nov 2026)
                raise TypeError("hash: two keys of an object are the same text once a lone surrogate is read as U+FFFD")
            out.append(b"o" + str(len(value)).encode() + b":")
            for k in reversed(keys):
                todo.append((value[k], room - 1))
                todo.append((k, room))
        else:
            raise TypeError(f"hash: a {type(value).__name__} has no canonical encoding")
    return b"".join(out)


def hash_value(value: Any) -> str:
    """Return the SHA-256 fingerprint of *value* as 64 lowercase hex characters."""
    return hashlib.sha256(canonical(value)).hexdigest()
