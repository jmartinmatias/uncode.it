"""
record — Level 2 Primitive

A decision record, kept in a level 1 chain: who did what, under which rule, and when.
Only well-formed records get in, and time never goes backwards
(specs/level-2/record/SPEC.md; proofs in proofs/lean/Uncode/Level2.lean).
"""

import importlib.util
import os
import re
from typing import Any, List

__all__ = ["FIELDS", "is_when", "is_record", "make", "add", "check", "by", "receipt"]


def _load(name: str, *parts: str):
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", *parts, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_chain = _load("uncode_level1_chain", "level-1", "chain")
_hash = _load("uncode_level0_hash_for_record", "level-0", "hash")

FIELDS = ("detail", "rule", "what", "when", "who")
_WHEN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")


def _is_text(x: Any) -> bool:
    return isinstance(x, str) and len(x) > 0


def is_when(x: Any) -> bool:
    """UTC time as text in one fixed shape, 2026-11-22T10:00:00Z, so that text order is time order."""
    return isinstance(x, str) and _WHEN.fullmatch(x) is not None


def is_record(x: Any) -> bool:
    return (isinstance(x, dict) and tuple(sorted(x)) == FIELDS and _is_text(x["who"])
            and _is_text(x["what"]) and _is_text(x["rule"]) and is_when(x["when"]))


def make(who: str, what: str, rule: str, when: str, detail: Any = None) -> dict:
    r = {"who": who, "what": what, "rule": rule, "when": when, "detail": detail}
    if not is_record(r):
        raise ValueError("record: who, what and rule must be text, when must look like 2026-11-22T10:00:00Z")
    return r


def _records(log) -> List[dict]:
    """The entries of the log that are records. A log made only with add holds nothing else; one put
    together through the chain directly may (29 Nov 2026: Python crashed on such a log, TypeScript
    read a time out of whatever was there, Go and Rust used none; now all take its records only)."""
    return [e for e in (link.get("entry") if isinstance(link, dict) else None for link in log) if is_record(e)]


def _last_when(log) -> str:
    """The time of the last record in the log, "" when it has none: a record is never dated before it."""
    rs = _records(log)
    return rs[-1]["when"] if rs else ""


def add(log, r: Any):
    """A new log with the record on the end. Refused: not a record, or dated before the last one."""
    if not is_record(r):
        raise ValueError("record: not a record")
    if r["when"] < _last_when(log):
        raise ValueError("record: time goes backwards")
    return _chain.append(log, dict(r))


def check(log) -> dict:
    """{ok, at, reason}: the first problem, or ok. Reasons: broken link, not a record, time goes backwards."""
    broken = _chain.first_broken(log)
    at, last, reason = 0, "", ""
    for link in log:
        entry = link.get("entry") if isinstance(link, dict) else None
        if not is_record(entry):
            reason = "not a record"
        elif entry["when"] < last:
            reason = "time goes backwards"
        if reason:
            break
        at, last = at + 1, entry["when"]
    if broken >= 0 and (not reason or broken <= at):
        return {"ok": False, "at": broken, "reason": "broken link"}
    if reason:
        return {"ok": False, "at": at, "reason": reason}
    return {"ok": True, "at": -1, "reason": ""}


def by(log, field: str, value: Any) -> List[dict]:
    """The records whose field has this content (compared as level 0 hash does)."""
    want = _hash.hash_value(value)
    return [e for e in _records(log) if field in e and _hash.hash_value(e[field]) == want]


def receipt(log) -> dict:
    """What to hand to a third party: how many records, from when to when, and the head."""
    rs = _records(log)
    return {"count": len(log), "head": _chain.head(log),
            "from": rs[0]["when"] if rs else None, "to": rs[-1]["when"] if rs else None}
