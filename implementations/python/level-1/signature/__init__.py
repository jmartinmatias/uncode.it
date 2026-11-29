"""
signature — Level 1 Primitive

Sign a value with a secret key; anyone with the matching public key can check it, and cannot
forge it. Ed25519 (RFC 8032) over the level 0 hash of the value
(specs/level-1/signature/SPEC.md).

Python's standard library has no Ed25519, so it is written out here from RFC 8032 and checked
against the RFC's test vectors and against Node's and Go's built-in implementations. It is not
constant time: fine for checking signatures, which uses only public data; for signing with a key
that matters, use a vetted library on a machine you trust.
"""

import hashlib
import importlib.util
import os
from typing import Any, Optional, Tuple

__all__ = ["public_key", "sign", "verify", "message_of", "ed25519_public", "ed25519_sign", "ed25519_verify"]

_spec = importlib.util.spec_from_file_location(
    "uncode_level0_hash_for_signature",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-0", "hash", "__init__.py"))
_hash = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hash)

# ---- Ed25519, RFC 8032 section 5.1 ----
_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_I = pow(2, (_P - 1) // 4, _P)
_BY = 4 * pow(5, _P - 2, _P) % _P

Point = Tuple[int, int, int, int]  # extended coordinates X, Y, Z, T


def _recover_x(y: int, sign: int) -> Optional[int]:
    if y >= _P:
        return None
    x2 = (y * y - 1) * pow(_D * y * y + 1, _P - 2, _P) % _P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (_P + 3) // 8, _P)
    if (x * x - x2) % _P != 0:
        x = x * _I % _P
    if (x * x - x2) % _P != 0:
        return None
    return _P - x if (x & 1) != sign else x


_BX = _recover_x(_BY, 0)
_B: Point = (_BX, _BY, 1, _BX * _BY % _P)
_ZERO: Point = (0, 1, 1, 0)


def _add(a: Point, b: Point) -> Point:
    A = (a[1] - a[0]) * (b[1] - b[0]) % _P
    B = (a[1] + a[0]) * (b[1] + b[0]) % _P
    C = 2 * a[3] * b[3] * _D % _P
    D = 2 * a[2] * b[2] % _P
    E, F, G, H = B - A, D - C, D + C, B + A
    return (E * F % _P, G * H % _P, F * G % _P, E * H % _P)


def _mul(s: int, p: Point) -> Point:
    q = _ZERO
    while s > 0:
        if s & 1:
            q = _add(q, p)
        p = _add(p, p)
        s >>= 1
    return q


def _same(a: Point, b: Point) -> bool:
    return (a[0] * b[2] - b[0] * a[2]) % _P == 0 and (a[1] * b[2] - b[1] * a[2]) % _P == 0


def _compress(p: Point) -> bytes:
    zinv = pow(p[2], _P - 2, _P)
    x, y = p[0] * zinv % _P, p[1] * zinv % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decompress(s: bytes) -> Optional[Point]:
    if len(s) != 32:
        return None
    y = int.from_bytes(s, "little")
    sign, y = y >> 255, y & ((1 << 255) - 1)
    x = _recover_x(y, sign)
    return None if x is None else (x, y, 1, x * y % _P)


def _h(*parts: bytes) -> int:
    return int.from_bytes(hashlib.sha512(b"".join(parts)).digest(), "little")


def _expand(secret: bytes) -> Tuple[int, bytes]:
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def ed25519_public(secret: bytes) -> bytes:
    if len(secret) != 32:
        raise ValueError("signature: a secret key is 32 bytes")
    return _compress(_mul(_expand(secret)[0], _B))


def ed25519_sign(secret: bytes, msg: bytes) -> bytes:
    if len(secret) != 32:
        raise ValueError("signature: a secret key is 32 bytes")
    a, prefix = _expand(secret)
    pub = _compress(_mul(a, _B))
    r = _h(prefix, msg) % _L
    rs = _compress(_mul(r, _B))
    s = (r + _h(rs, pub, msg) % _L * a) % _L
    return rs + s.to_bytes(32, "little")


# A public key of small order (eight points: y is 0, 1, p - 1 or one of the two below, read mod p,
# with either sign) is refused. With one, a fixed signature (R the neutral point, S = 0) passes for
# any message, or for one message in four: an approver listed with such a key, the all-zero key
# included, could be impersonated by anyone. RFC 8032 does not forbid these keys; libsodium refuses
# them. Added 29 Nov 2026, in Python, TypeScript and Go alike.
_SMALL_ORDER_Y = frozenset((
    0, 1, _P - 1,
    0x5fc536d880238b13933c6d305acdfd5f098eff289f4c345b027b2c28f95e826,
    0x7a03ac9277fdc74ec6cc392cfa53202a0f67100d760b3cba4fd84d3d706a17c7,
))


def small_order(public: bytes) -> bool:
    """True when the 32-byte public key is a point of small order (or reads as one)."""
    return (int.from_bytes(public, "little") & ((1 << 255) - 1)) % _P in _SMALL_ORDER_Y


def ed25519_verify(public: bytes, msg: bytes, sig: bytes) -> bool:
    if len(public) != 32 or len(sig) != 64 or small_order(public):
        return False
    a, r = _decompress(public), _decompress(sig[:32])
    s = int.from_bytes(sig[32:], "little")
    if a is None or r is None or s >= _L:
        return False
    return _same(_mul(s, _B), _add(r, _mul(_h(sig[:32], public, msg) % _L, a)))


# ---- the brick ----
def _unhex(text: Any, size: int) -> Optional[bytes]:
    if not isinstance(text, str) or len(text) != 2 * size or any(c not in "0123456789abcdef" for c in text):
        return None
    return bytes.fromhex(text)


def message_of(value: Any) -> bytes:
    """What is signed: the level 0 hash of the value, as 64 ASCII characters."""
    return _hash.hash_value(value).encode("ascii")


def public_key(secret_hex: str) -> str:
    secret = _unhex(secret_hex, 32)
    if secret is None:
        raise ValueError("signature: a secret key is 64 hex characters")
    return ed25519_public(secret).hex()


def sign(value: Any, secret_hex: str) -> str:
    secret = _unhex(secret_hex, 32)
    if secret is None:
        raise ValueError("signature: a secret key is 64 hex characters")
    return ed25519_sign(secret, message_of(value)).hex()


def verify(value: Any, signature_hex: Any, public_hex: Any) -> bool:
    """True only when the signature was made over this value with the secret key of this public key.
    Anything malformed is false, never an error."""
    sig, pub = _unhex(signature_hex, 64), _unhex(public_hex, 32)
    if sig is None or pub is None:
        return False
    try:
        return ed25519_verify(pub, message_of(value), sig)
    except Exception:
        return False
