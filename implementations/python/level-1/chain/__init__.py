"""
chain — Level 1 Primitive

A log you can only add to. Each link stores its entry, the seal of the link before it, and its
own seal: the level 0 hash of those two. Change any past entry and its seal no longer matches
(specs/level-1/chain/SPEC.md; proofs in proofs/lean/Uncode/Level1.lean).
"""

import importlib.util
import os
from typing import Any, Iterable, List, Tuple

__all__ = ["GENESIS", "empty", "append", "build", "head", "entries", "first_broken", "verify"]

_spec = importlib.util.spec_from_file_location(
    "uncode_level0_hash",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-0", "hash", "__init__.py"),
)
_hash = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_hash)

GENESIS = "0" * 64

Chain = Tuple[dict, ...]


def _seal(prev: str, entry: Any) -> str:
    return _hash.hash_value([prev, entry])


def empty() -> Chain:
    return ()


def head(chain: Chain) -> str:
    """The seal of the last link, or GENESIS for the empty chain. Keep it somewhere else:
    it is the only thing that shows a chain was cut short."""
    return chain[-1]["seal"] if chain else GENESIS


def append(chain: Chain, entry: Any) -> Chain:
    """A new chain with one more link. The chain passed in is not changed."""
    prev = head(chain)
    return tuple(chain) + ({"entry": entry, "prev": prev, "seal": _seal(prev, entry)},)


def build(items: Iterable[Any]) -> Chain:
    chain = empty()
    for item in items:
        chain = append(chain, item)
    return chain


def entries(chain: Chain) -> List[Any]:
    return [link["entry"] for link in chain]


def first_broken(chain: Any, known: int = 0) -> int:
    """The position of the first link that does not check out, or -1 when every link does.
    known: how many links at the start the caller has checked already; they are not hashed again."""
    if not isinstance(chain, (list, tuple)):
        return 0  # not a list at all: nothing in it checks out (row 661)
    prev = chain[known - 1]["seal"] if known else GENESIS
    for i in range(known, len(chain)):
        link = chain[i]
        try:
            ok = (isinstance(link, dict) and link["prev"] == prev and isinstance(link["seal"], str)
                  and link["seal"] == _seal(link["prev"], link["entry"]))
        except Exception:
            ok = False
        if not ok:
            return i
        prev = link["seal"]
    return -1


def verify(chain: Any) -> bool:
    return first_broken(chain) == -1
