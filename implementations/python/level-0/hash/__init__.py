"""
hash — Level 0 Primitive

A fingerprint of a value: 64 hex characters, the same for equal values and the same in every
language. It is SHA-256 over a canonical encoding of the value (specs/level-0/hash/SPEC.md).
"""

import hashlib
import math
import struct
from typing import Any

__all__ = ["hash_value", "canonical"]


def _number(x: Any) -> bytes:
    if isinstance(x, float):
        if math.isnan(x):
            return b"dnan"
        if math.isinf(x):
            return b"dinf" if x > 0 else b"d-inf"
        if x == math.floor(x):
            return b"di" + str(int(x)).encode()
        return b"dx" + struct.pack(">d", x).hex().encode()
    return b"di" + str(x).encode()


def _utf8(text: str) -> bytes:
    """UTF-8 of the text, with each lone surrogate (a JSON escape such as "\\ud800" gives one) taken as
    U+FFFD. TypeScript and Go already did so (Go's JSON reader replaces it before any code sees it);
    until 29 Nov 2026 Python refused such text, so one log got two verdicts. A pair of surrogates
    is the one character it stands for, as in TypeScript."""
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:
        return text.encode("utf-16-be", "surrogatepass").decode("utf-16-be", "replace").encode("utf-8")


def canonical(value: Any) -> bytes:
    """The canonical encoding of *value*: equal values give equal bytes.

    Raises:
        TypeError: for a value with no encoding (a function, a set, a dict key that is not text).
    """
    if value is None:
        return b"n"
    if isinstance(value, bool):
        return b"t" if value else b"f"
    if isinstance(value, (int, float)):
        return _number(value)
    if isinstance(value, str):
        raw = _utf8(value)
        return b"s" + str(len(raw)).encode() + b":" + raw
    if isinstance(value, (list, tuple)):
        return b"l" + str(len(value)).encode() + b":" + b"".join(canonical(x) for x in value)
    if isinstance(value, dict):
        if not all(isinstance(k, str) for k in value):
            raise TypeError("hash: every key of an object must be text")
        return b"o" + str(len(value)).encode() + b":" + b"".join(
            canonical(k) + canonical(value[k]) for k in sorted(value, key=_utf8))
    raise TypeError(f"hash: a {type(value).__name__} has no canonical encoding")


def hash_value(value: Any) -> str:
    """Return the SHA-256 fingerprint of *value* as 64 lowercase hex characters."""
    return hashlib.sha256(canonical(value)).hexdigest()
