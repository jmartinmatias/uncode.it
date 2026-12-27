"""
keeper — Level 4 Primitive

Keeps a gate's log in a file, so that programs and people can share one gate across runs:
load and save with the head checked, one writer at a time, the clock, the signing key, and the
pattern for acting on the outside world at most once (specs/level-4/keeper/SPEC.md).

As a command (with the package installed: python -m uncode.keeper in place of python3 keeper/__init__.py):
  python3 keeper/__init__.py <log.json> <rules.json> init [--limit <records>]     with a limit the log goes on in a new file once it holds that many
  ...  request --as <who> --what "<text>" --rule <rule> [--data '<json>'] [--key <key file>]
  ...  pending | requests | audit                                                         pending also shows the data of each request: read it before you approve
  ...  submit <inbox folder> --as <who> --what "<text>" --rule <rule> [--data '<json>']    ask from another machine: writes a slip
  ...  ingest <inbox folder>                                                             the keeper takes the slips in
  ...  approve|deny <request id> --as <who> [--key <key file>]
  ...  check <request id> --as <who> --command "<shell command>" [--key <key file>]     runs it; exit code 0 is a pass
  ...  start <request id> | done <request id> [--result '<json>'] | fail <request id> --reason "<text>"    written under the asker's name
  ...  resolve <request id> --as <who> --done "<what you found>" | --failed "<why>"     a person says how a request left started ended
  python3 keeper/__init__.py keygen <key file>
"""

import bisect
import datetime
import errno
import functools
import hashlib
import importlib.util
import inspect
import json
import os
import re
import socket
import stat
import sys
import threading
import time
import unicodedata
import uuid
from typing import Any, Callable, Optional, Tuple

__all__ = ["KeeperError", "init", "open_log", "load", "save", "update", "lock_owner", "clear_dead_lock", "running", "now", "request", "sign_request", "answer", "check", "run_command", "act", "resolve",
           "submit", "slips", "ingest", "parts", "set_limit",
           "requests", "pending", "find", "audit", "keygen", "read_key", "gate"]

_spec = importlib.util.spec_from_file_location(
    "uncode_level3_gate_for_keeper",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-3", "gate", "__init__.py"))
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)
_chain, _signature = gate._chain, gate._signature
# Whether a signature fits its message and key never changes, and in Python one check takes 3 to 4 ms.
# An action checks the whole log first, some signatures more than once: with 1,000 signed yeses in the
# log each action took 10 seconds. So a program remembers the signatures it has checked. A new process
# starts with none, and its first action on that log takes 4 seconds.
_signature.ed25519_verify = functools.lru_cache(maxsize=2 ** 16)(_signature.ed25519_verify)

OPEN = ("waiting", "allowed", "started")

# How many records a file of a log may hold before the keeper goes on in a new file, for a log
# whose own file names no limit. None: such a log never rolls over. (7 Dec 2026: the owner's
# default is 1000. It is not switched on here: level 5 reads a log in several files since that
# day, and switching the default on is left to the owner's word. See "A log in several files"
# in specs/level-4/keeper/SPEC.md.)
DEFAULT_LIMIT = None


class KeeperError(Exception):
    pass


# One KeeperError for every copy of this file that is loaded: the toolbox and the kept machine each
# load the keeper by path, and `except keeper.KeeperError` must hold an error raised by another
# brick's copy (BUGS row 207; the same is done for the result classes, row 198).
import types as _types
_shared = sys.modules.get("uncode_keeper_classes")
if _shared is None:
    _shared = _types.ModuleType("uncode_keeper_classes")
    _shared.KeeperError = KeeperError
    sys.modules["uncode_keeper_classes"] = _shared
else:
    KeeperError = _shared.KeeperError


# ---- what a log may hold ----
# The three keepers refuse the same values with the same words, before anything is written: one of
# them made the log unreadable in another language (BUGS row 517).
MAX_WHOLE = 2 ** 53 - 1  # the largest whole number every language reads back as it was written
MAX_DEPTH = 100          # how deep lists and objects may be nested in what a caller hands over
MAX_SLIP_BYTES = 1024 * 1024
NOT_FINITE = "a number that is NaN or infinite cannot be kept in a log"
TOO_BIG = "a whole number beyond 9007199254740991 (2^53 - 1) cannot be kept in a log: write it as text"
TOO_DEEP = "data nested more than 100 levels deep cannot be kept in a log"
TOO_LARGE = "a slip larger than 1 MB is not taken"
NOT_TEXT = "text that is not valid Unicode cannot be kept in a log"
_LINK_DEPTH = MAX_DEPTH + 10  # a stored record wraps the caller's data in a few levels of its own


def _unkept(value: Any, room: int = MAX_DEPTH) -> Optional[str]:
    """Why value cannot be kept in a log, or None when it can. Only numbers and nesting are
    judged here; what is not plain data at all is refused by the bricks below, as before."""
    if value is None or isinstance(value, (str, bool)):
        return None
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return NOT_FINITE
        return TOO_BIG if abs(value) > MAX_WHOLE else None  # a number that large has no fraction
    if isinstance(value, int):
        return TOO_BIG if abs(value) > MAX_WHOLE else None
    if isinstance(value, (list, tuple, dict)):
        if room <= 0:
            return TOO_DEEP
        for item in (value.values() if isinstance(value, dict) else value):
            if item is None or type(item) is str:  # most of a log is text: not worth a call each
                continue
            reason = _unkept(item, room - 1)
            if reason:
                return reason
    return None


def _keep(value: Any) -> None:
    reason = _unkept(value)
    if reason:
        raise KeeperError("keeper: " + reason)


def _keep_links(links) -> None:
    for link in links:
        reason = _unkept(link, _LINK_DEPTH)
        if reason:
            raise KeeperError("keeper: " + reason)


def _locked(message: str) -> Exception:
    """A KeeperError that says the lock was the trouble, not the log and not what was asked:
    the caller may try again (see _record_outcome)."""
    err = KeeperError(message)
    err.locked = True
    return err


# ---- the file ----
def _json_text(value, **kw) -> str:
    """JSON with characters written as they are, or as \\u escapes when the value holds a lone
    surrogate (a JSON escape such as "\\ud800" gives one), which has no UTF-8 form: until 29 Nov 2026
    such a value made the write fail. Read back, it is the same value either way."""
    text = json.dumps(value, ensure_ascii=False, **kw)
    if not gate._record._valid_text.valid(text):  # the level 0 brick valid-text (7 Dec 2026)
        text = json.dumps(value, ensure_ascii=True, **kw)
    return text


def _real(path: str) -> str:
    """The file a log path stands for: a symbolic link is followed once, here, and the real file is
    the one locked and written (BUGS row 521)."""
    return os.path.realpath(path) if os.path.islink(path) else path


def _ns() -> str:
    """The pid namespace of this process, where the system says it (Linux), else "". Two
    containers that share a folder can have the same host name and the same pids; this tells
    them apart."""
    try:
        return os.readlink("/proc/self/ns/pid")
    except OSError:
        return ""


def _tag() -> str:
    """Eight characters that stand for this host and pid namespace in the name of a writer's own
    file, the same in the three languages: the first 8 hex of SHA-256 of host, a newline, namespace."""
    return hashlib.sha256((socket.gethostname() + "\n" + _ns()).encode("utf-8", "replace")).hexdigest()[:8]


def _own(prefix: str) -> str:
    """The name of a file of this writer's own: <prefix><pid>.<8 hex>.<tag of host and namespace>.
    The tag is there so that a file is swept only by a keeper on the host and namespace that made
    it: a pid says nothing on another machine (BUGS row 519)."""
    return f"{prefix}{os.getpid()}.{uuid.uuid4().hex[:8]}.{_tag()}"


# What the sync of a folder answers on a system that cannot sync a folder at all.
_NO_FOLDER_SYNC = {errno.EINVAL, errno.EBADF, errno.ENOTSUP, errno.EOPNOTSUPP}


def _sync_dir(folder: str) -> None:
    """Ask the system to put a rename on disk. A failure is raised, as an OSError (BUGS row 649).
    Nothing is done only where the system cannot sync a folder at all, which is exactly: on
    Windows, the folder cannot be opened for reading (a permission error); on any system, the
    sync itself answers EINVAL, EBADF, ENOTSUP or EOPNOTSUPP. See specs/level-neg2/STORAGE.md."""
    try:
        fd = os.open(folder or ".", os.O_RDONLY)
    except PermissionError:
        if os.name == "nt":
            return
        raise
    try:
        os.fsync(fd)
    except OSError as err:
        if err.errno not in _NO_FOLDER_SYNC:
            raise
    finally:
        os.close(fd)


def _in_place(message: str) -> Exception:
    """A KeeperError that says the save was made and is not known to be on disk: the file is in
    place, a reader sees it, and a power cut may still take it back."""
    err = KeeperError(message)
    err.in_place = True
    return err


def _settle(what: str, folder: str) -> None:
    """Sync the folder after `what` was put into it; when that fails, say that `what` is in place
    and not known to survive."""
    try:
        _sync_dir(folder)
    except OSError as err:
        raise _in_place(f"keeper: {what} is in place, but its folder could not be synced "
                        f"({err.strerror or err}): it is not known to survive a power cut") from None


def _limit_ok(limit: Any) -> bool:
    """A limit is a whole number of records, at least 2, or 0 for a log that never rolls over."""
    return type(limit) is int and (limit == 0 or 2 <= limit <= MAX_WHOLE)


def _write_to(file: str, log, mode: Optional[int] = None, limit: Optional[int] = None) -> None:
    # A file that goes on from an older one keeps its records under "rolled", not "log": a
    # keeper from before 7 Dec 2026 finds no "log" in it and refuses the file ("cannot read a
    # log from ..."), where it would otherwise have taken the carry record for a bad record and
    # refused good slips for it. For the same reason a file whose carry record is of the third form
    # keeps them under "goes_on" (26 Dec 2026): a keeper from before would have taken a key that was
    # used three files ago for a new one.
    stored = {_name_for(gate.carried(log)): list(log), "head": _chain.head(log)}
    if limit is not None:
        stored["limit"] = limit
    with open(file, "x", encoding="utf-8") as fh:  # a new file, never through a link
        fh.write(_json_text(stored, indent=1))
        fh.write("\n")
        fh.flush()
        if mode is not None:
            os.fchmod(fh.fileno(), mode)
        os.fsync(fh.fileno())


def _write(path: str, log, lock: Optional[str] = None, token: Optional[str] = None, limit: Optional[int] = None) -> None:
    # A new file of this writer's own, created exclusively: a link put at a fixed name was written
    # through (BUGS row 461). It gets the mode of the log, and just before the rename the lock is read
    # again: a writer whose lock was taken from it saves nothing (rows 518 and 521).
    tmp = _own(path + ".tmp.")
    try:
        try:
            mode = stat.S_IMODE(os.stat(path).st_mode)
        except OSError:
            mode = None
        _write_to(tmp, log, mode, limit)
        _still_locked(path, lock, token)
        os.replace(tmp, path)  # the file is the old log or the new one, never half of each
    except BaseException as err:
        try:
            os.remove(tmp)
        except OSError:
            pass
        if isinstance(err, OSError):
            raise KeeperError(f"keeper: cannot save {path}: {err.strerror or err}")
        raise
    # (8 Dec 2026) From here the new log is at the name. A folder sync that fails is an error:
    # the caller is told the save is in place and not known to survive.
    _settle(f"the save of {path}", os.path.dirname(path))


def _still_locked(path: str, lock: Optional[str], token: Optional[str]) -> None:
    if lock is not None and _token(lock) != token:
        raise _locked(f"keeper: the lock of {path} was taken from this writer before it saved "
                      f"(it was cleared or deleted while the writer was alive); nothing was written")


def _create(path: str, limit: Optional[int] = None) -> bool:
    """Put an empty log at path only if nothing is there. True when this call made it.
    The log appears whole or not at all, and a log that exists is never replaced, however many
    programs start at the same moment (BUGS row 200)."""
    if limit is not None and not _limit_ok(limit):
        raise KeeperError("keeper: a limit is a whole number of records, at least 2, or 0 for a log that never rolls over")
    mine = _own(path + ".new.")
    try:
        _write_to(mine, (), None, limit)
    except OSError as err:
        try:
            os.remove(mine)
        except OSError:
            pass
        raise KeeperError(f"keeper: cannot create a log at {path}: {err.strerror or err}")
    try:
        os.link(mine, path)  # fails when path exists; never replaces it
    except FileExistsError:
        return False
    except OSError as err:
        raise KeeperError(f"keeper: cannot create a log at {path}: {err.strerror or err}")
    finally:
        os.remove(mine)
    _settle(f"the new log {path}", os.path.dirname(path))
    return True


def init(path: str, limit: Optional[int] = None) -> None:
    """Create an empty log. Refused when the file exists: a log is never started over.
    With a limit, the log goes on in a new file once a file holds that many records."""
    if not _create(path, limit):
        raise KeeperError(f"keeper: {path} exists; a log is never started over (open_log goes on with it)")


def open_log(path: str, limit: Optional[int] = None) -> bool:
    """Make sure there is a log at path: create an empty one if nothing is there, otherwise check
    that what is there is a log. Safe to call from any number of programs at once. True when this
    call created it. The limit is given to a log this call creates and to no other."""
    made = _create(path, limit)
    _read_file(path)
    return made


def load(path: str, rolled: bool = False) -> tuple:
    """Read the log and check it against its recorded head. A log that holds a value no keeper
    writes (see MAX_WHOLE, MAX_DEPTH) is refused with the reason. (6 Dec 2026: such a log, written
    by another language, made Python stop with a RecursionError, or be called cut by the others.)

    (7 Dec 2026) A log may be in several files. load gives a log that is whole in one file, as it
    always did, and refuses a file that goes on from an older one: a program that takes what it
    is handed for the whole history would misread it. With rolled=True it gives that one file,
    its carry record first; parts gives every file."""
    log = _read_file(path)[0]
    if not rolled and gate.carried(log) is not None:
        raise KeeperError(f"keeper: {path} goes on from an older file (it starts with a carry record), and load reads a log "
                          f"that is whole in one file: read every file with parts, or this one with load(path, rolled=True)")
    return log


def _name_for(carry: Optional[dict]) -> str:
    """The name the records of a file stand under, by the carry record it starts with."""
    return "log" if carry is None else "rolled" if gate.names_all(carry) else "goes_on"


def _carry_ok(d: dict) -> bool:
    """Whether the detail of a carry record has the keeper's own fields; the gate judges the rest."""
    if not (type(d.get("file")) is int and d["file"] >= 1 and gate._is_id(d.get("from"))
            and type(d.get("records")) is int and d["records"] >= d["file"]
            and isinstance(d.get("open"), list) and all(isinstance(row, dict) for row in d["open"])):
        return False
    if not gate.names_all(d):
        return gate._is_id(d.get("first")) and gate.ended_ok(d.get("ended")) and not d.keys() & {"slips", "keys", "machines"}
    slips = d.get("slips")
    return (isinstance(d["finished"], dict) and not d.keys() & {"ended", "first"}
            and isinstance(slips, list) and all(gate._is_id(x) for x in slips)
            and all(a < b for a, b in zip(slips, slips[1:]))
            and _keys_ok(d.get("keys"), d["file"]) and _machines_ok(d.get("machines"), d["file"]))


def _file_ok(n: Any, top: int) -> bool:
    return type(n) is int and 1 <= n <= top


def _finished_ok(finished: Any) -> bool:
    """{rule: {how: [ids in text order]}}: no empty part. The gate asks this of the file it is given;
    of the carry record of an older file, which the gate is not given, the walk back asks it (_carry_of)."""
    return isinstance(finished, dict) and all(
        rule and isinstance(by, dict) and by and all(
            how in ("done", "failed", "denied") and isinstance(ids, list) and ids and all(gate._is_id(x) for x in ids)
            and all(a < b for a, b in zip(ids, ids[1:])) for how, ids in by.items()) for rule, by in finished.items())


def _keys_ok(keys: Any, top: int) -> bool:
    """{who: {key: [[id, file], ...]}}: no empty part, and the files of one key never go down."""
    if not isinstance(keys, dict):
        return False
    for who, by in keys.items():
        if not who or not isinstance(by, dict) or not by:
            return False
        for ended in by.values():
            if not isinstance(ended, list) or not ended:
                return False
            if not all(isinstance(pair, list) and len(pair) == 2 and gate._is_id(pair[0]) and _file_ok(pair[1], top) for pair in ended):
                return False
            if any(a[1] > b[1] for a, b in zip(ended, ended[1:])):
                return False
    return True


def _machines_ok(machines: Any, top: int) -> bool:
    """{who: {machine: {last, file, steps}}}: the id of the last step, its file, how many steps."""
    if not isinstance(machines, dict):
        return False
    for who, by in machines.items():
        if not who or not isinstance(by, dict) or not by:
            return False
        for m in by.values():
            if not isinstance(m, dict) or sorted(m) != ["file", "last", "steps"] or not gate._is_id(m["last"]) \
                    or not _file_ok(m["file"], top) or type(m["steps"]) is not int or m["steps"] < 1:
                return False
    return True


FIRST_FORM = ('starts with a carry record of the first form, without "keys" and "machines": no released keeper wrote '
              "that form, and this keeper does not read it")


def _read_file(path: str) -> tuple:
    """One file of a log, checked against its recorded head: (the links, the limit it names or None).
    The first file of a log is {"log": [...], "head"}; a file that goes on from an older one is
    {"goes_on": [...], "head"} and starts with a carry record; {"rolled": [...], "head"} is what
    keepers wrote until 26 Dec 2026. Each may name a "limit"."""
    return _links(path, _bytes_of(path))


def _bytes_of(path: str) -> bytes:
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except (OSError, ValueError):
        raise KeeperError(f"keeper: cannot read a log from {path}")


def _links(path: str, data: bytes, gives: Optional[Callable[[bool], Optional[dict]]] = None) -> tuple:
    """_read_file, of the bytes that were read from path. gives: the carry record the file before
    this one gives, worked out by the caller, in the second form (True) or the third (False), or
    None. A file that starts with that very record has it as its first link, the one worked out,
    and it is not looked through again."""
    try:
        stored = json.loads(data.decode("utf-8"), parse_constant=_no_constant)
        name, = (n for n in ("log", "rolled", "goes_on") if n in stored)  # one of the three, and one only
        log, head = tuple(stored[name]), stored["head"]
        # (24 Dec 2026) {} and "" are not a list of no records, though Python can walk both
        if not isinstance(stored[name], list):
            raise TypeError("log")
        limit = stored.get("limit")
        if limit is not None and not _limit_ok(limit):
            raise ValueError("limit")
    except RecursionError:
        raise KeeperError(f"keeper: {path}: {TOO_DEEP}") from None
    except (ValueError, KeyError, TypeError, AttributeError):
        raise KeeperError(f"keeper: cannot read a log from {path}")
    given = gives(name == "rolled") if gives is not None and name != "log" else None
    known = given is not None and len(log) > 0 and _is_given(log[0], given)
    if known:
        log = (given,) + log[1:]
    for at, link in enumerate(log):
        reason = None if known and at == 0 else _unkept(link, _LINK_DEPTH)
        if reason:
            raise KeeperError(f"keeper: {path}: record {at}: {reason}")
    try:
        if _chain.head(log) != head:
            raise KeeperError(f"keeper: {path}: the log was cut or its head changed")
        before = gate.carried(log)
    except (TypeError, KeyError, IndexError, AttributeError):
        raise KeeperError(f"keeper: {path} does not hold a log")
    if name == "rolled" and before is not None and gate.names_all(before) and "keys" not in before and "machines" not in before:
        # (7 Dec 2026) The carry record gained two fields the day it was made. A log rolled over
        # by the form of that morning was never in a release: it is refused, by name.
        raise KeeperError(f"keeper: {path} {FIRST_FORM}")
    if name != _name_for(before) or (before is not None and not known and not _carry_ok(before)):
        raise KeeperError(f"keeper: {path} does not hold a log")
    return log, limit


def _is_given(link: Any, given: dict) -> bool:
    """Whether a link read from a file is this carry record, and one the file may hold. Python's ==
    takes true and 1.0 for 1: the numbers of the keeper's own fields must be whole numbers as written
    (`_carry_ok`), and those of what was asked are compared as the seals see them."""
    if link != given:
        return False
    d = link["entry"]["detail"]
    pairs = [n for by in d.get("keys", {}).values() for ended in by.values() for _, n in ended]
    machines = [n for by in d.get("machines", {}).values() for m in by.values() for n in (m["file"], m["steps"])]
    if not all(type(n) is int for n in (d["file"], d["records"], *pairs, *machines)):
        return False
    return _same(d["open"], given["entry"]["detail"]["open"]) and _unkept({"entry": {"detail": {"open": d["open"]}}}, _LINK_DEPTH) is None


def save(path: str, log, limit: Optional[int] = None) -> None:
    """Write a whole log to path, as one file. The file names a limit only when one is given."""
    _keep_links(log)
    if limit is not None and not _limit_ok(limit):
        raise KeeperError("keeper: a limit is a whole number of records, at least 2, or 0 for a log that never rolls over")
    _write(_real(path), log, limit=limit)


# ---- a log in several files (7 Dec 2026; SPEC.md, "A log in several files") ----
def _slip_made(who: Any, what: Any, rule: Any, data: Any) -> Optional[str]:
    """The id of the slip that ingest made this request of, or None when it made it of none: the
    data is exactly {slip, asked_at, payload} and, put back together as a slip, has that very id."""
    if not isinstance(data, dict) or sorted(data) != ["asked_at", "payload", "slip"]:
        return None
    try:
        sid = _slip_id({"who": who, "what": what, "rule": rule, "data": data["payload"], "asked_at": data["asked_at"]})
    except Exception:
        return None
    return sid if sid == data["slip"] else None


def _carry(rules, old, second: bool = False) -> tuple:
    """The file that goes on from `old`, before anything is added to it: one carry record.
    second: in the second form, to compare one that a log has."""
    e = _handed_on(rules, old, False, second)
    return _chain.append((), _gate(lambda: gate._record.make(e["who"], e["what"], e["rule"], e["when"], e["detail"])))


def _handed_on(rules, old, known: bool = False, second: bool = False) -> dict:
    """What the carry record after `old` says.
    It holds what a call reads from the history and would no longer find: the number of the file
    before, its last stamp and the stamp of its first record; how many records all the files before
    hold; every open request in full; and `ended`, one row for each request that ended in `old`, in the order gate.requests
    gives them: {id, who, rule, how}, and `key`, `machine` and `slip` for one whose data is an
    object with a text `key`, with a text `machine`, or made of a slip. Its time is the time of the
    last record before it. It is a function of the rules and of `old` alone, so a checker computes
    it again and compares. What ended in the files before `old` stands in the carry record `old`
    starts with, and so on back to the first: see _Past.

    (26 Dec 2026) That is the third form. The second named every finished request of all the files
    before, so on a log of 20 000 calls the carry records were 122 of its 158 MB, each file's as long
    as the history. second: the record in that form, for a log that has it:
      finished  {rule: {how: [ids in text order]}};
      slips     the ids of the slips whose requests are finished, in text order;
      keys      {who: {key: [[id, file], ...]}}: the finished requests whose data is an object
                with a text `key`, under who asked and that key, each with the number of the file
                it ended in, in the order they ended;
      machines  {who: {machine: {last, file, steps}}}: for the requests that are done and whose
                data is an object with a text `machine`: the id of the last of them, the number
                of the file it was done in, and how many there are.
    Both are what the carry record of `old` held, and what the requests that ended in `old` add,
    taken in the order gate.requests gives them: those carried into `old` first, then those
    asked in it.

    known: the carry record `old` starts with is one this function gave, not one read from a file."""
    before = gate.carried(old)
    rows = _gate(lambda: gate.requests(rules, old, int(known)))
    number = (before["file"] if before else 0) + 1
    detail = {"kind": "carry", "file": number, "from": _chain.head(old), **({} if second else {"first": old[0]["seal"]}),
              "records": (before["records"] if before else 0) + len(old),
              "open": [row for row in rows if row["status"] in OPEN]}
    entry = {"who": "keeper", "what": "carry", "rule": "carry", "when": old[-1]["entry"]["when"], "detail": detail}
    if not second:
        detail["ended"] = [_ended_row(row) for row in rows if row["status"] not in OPEN]
        return entry
    if before is not None and not gate.names_all(before):
        raise KeeperError("the carry record names every finished request, and the one of the file before it does not")
    state = _gate(lambda: gate.carry_state(rules, old, rows))
    taken = set(before["slips"]) if before else set()
    keys = {who: dict(by) for who, by in before["keys"].items()} if before else {}
    added = set()
    machines = {who: {name: dict(m) for name, m in by.items()} for who, by in before["machines"].items()} if before else {}
    for row in rows:
        if row["status"] in OPEN:
            continue
        sid = _slip_made(row["who"], row["what"], row["rule"], row["data"])
        if sid:
            taken.add(sid)
        data = row["data"]
        if not isinstance(data, dict):
            continue
        if isinstance(data.get("key"), str):
            by, key = keys.setdefault(row["who"], {}), data["key"]
            if (row["who"], key) not in added:  # the first of this file: a list of its own, for nothing of old is written to
                added.add((row["who"], key))
                by[key] = list(by.get(key, ()))
            by[key].append([row["id"], number])
        if row["status"] == "done" and isinstance(data.get("machine"), str):
            m = machines.setdefault(row["who"], {}).setdefault(data["machine"], {"steps": 0})
            m["last"], m["file"], m["steps"] = row["id"], number, m["steps"] + 1
    detail.update(finished=state["finished"], slips=sorted(taken), keys=keys, machines=machines)
    return entry


def _ended_row(row: dict) -> dict:
    """What a carry record says of a request that ended in the file before it."""
    out, data = {"id": row["id"], "who": row["who"], "rule": row["rule"], "how": row["status"]}, row["data"]
    if isinstance(data, dict):
        out.update({name: data[name] for name in ("key", "machine") if isinstance(data.get(name), str)})
        sid = _slip_made(row["who"], row["what"], row["rule"], data)
        if sid:
            out["slip"] = sid
    return out


# The last stamp of an older file -> the last stamp of the file before it, for the files whose every seal this
# process has checked: see _Past.stamp.
_BEFORE: dict = {}


def _note_before(log) -> None:
    """Remember what an older file, whose every seal has been checked, says of the file before it."""
    carry = gate.carried(log)
    if carry is not None:
        _BEFORE[_chain.head(log)] = carry["from"]


class _Past:
    """What the files before the newest hold of finished requests, for one call. (26 Dec 2026) A carry
    record names what ended in the file before it. So whoever looks for a key, a slip, a machine or
    a finished request goes back from the newest file, from one carry record to the one before: that of
    the file it names, which must end at the stamp it names and start with the record whose stamp it names. One
    of the second form names everything before it, and there the way ends. Of each older file only the start
    and the last lines are read (_first_link). What was read is held for as long as the one call lasts.

    So the newest file, which the gate checks whole, stands for every one of these records: a record
    changed in an older file, and sealed again, is not the one named. Without the stamp of the first
    record a writer believed it, and a key it no longer named was asked anew. Before an action runs the
    whole log is checked (_whole_log)."""

    def __init__(self, path: str):
        self._path, self._held = path, {}

    def links(self, log):
        """The carry records of the log whose newest file is `log`, newest first."""
        link = log[0] if gate.carried(log) is not None else None
        while link is not None:
            yield link
            d = link["entry"]["detail"]
            if gate.names_all(d) or d["file"] == 1:
                return
            if (d["from"], d["first"]) not in self._held:
                self._held[d["from"], d["first"]] = _carry_of(_real(self._path), d["file"], d["from"], d["first"])
            link = self._held[d["from"], d["first"]]

    def details(self, log):
        return (link["entry"]["detail"] for link in self.links(log))

    def stamp(self, log, number: int, older: Optional[dict] = None) -> str:
        """The stamp the older file with this number ends at, as the carry record after it names it.
        (27 Dec 2026) The way back ends at a record of the second form, which does not name the first record of
        the file before it. Past it each file is read whole: when it ends at the stamp the one after it names and
        has its seals, the stamp its own first record names holds too. Until then such a file had only its
        own word, and one written anew, every seal of it, was believed: a machine went on from a state it never
        was in. What a file with a given last stamp says of the one before it cannot change, so it is read
        for this once in a process, and not at all once an action has checked the whole log (_BEFORE).
        `older` is as in _older_file; nothing is put in it here."""
        d = None
        for d in self.details(log):
            if d["file"] == number:
                return d["from"]
        real = _real(self._path)
        if d is None or not 1 <= number < d["file"]:
            raise KeeperError(f"keeper: {real} does not go on from a file {number}")
        stamp = d["from"]
        for at in range(d["file"], number, -1):
            if stamp not in _BEFORE:
                _older_file(real, at, stamp, dict(older or {}))
            stamp = _BEFORE[stamp]
        return stamp

    def older_file(self, log, number: int, older: Optional[dict] = None) -> tuple:
        """The older file with this number: _older_file, with the stamp it must end at."""
        return _older_file(_real(self._path), number, self.stamp(log, number, older), older)

    def starts_with(self, log, prefix: str) -> list:
        """The finished requests whose id starts with prefix: [(id, rule, how, link)], link being the
        carry record that names it."""
        hits = []
        for link in self.links(log):
            d = link["entry"]["detail"]
            if not gate.names_all(d):
                hits += [(row["id"], row["rule"], row["how"], link) for row in d["ended"] if row["id"].startswith(prefix)]
                continue
            for rule, by in d["finished"].items():
                for how, ids in by.items():
                    at = bisect.bisect_left(ids, prefix)
                    while at < len(ids) and ids[at].startswith(prefix):
                        hits.append((ids[at], rule, how, link))
                        at += 1
        return hits

    def took(self, log, sid: str) -> bool:
        """Whether a finished request was made of this slip."""
        for d in self.details(log):
            if gate.names_all(d):
                at = bisect.bisect_left(d["slips"], sid)
                if at < len(d["slips"]) and d["slips"][at] == sid:
                    return True
            elif any(row.get("slip") == sid for row in d["ended"]):
                return True
        return False

    def keyed(self, log, who: str, key: str) -> list:
        """The finished requests `who` asked with this key: [[id, the file it ended in], ...], in the
        order they ended."""
        parts = [d["keys"].get(who, {}).get(key, ()) if gate.names_all(d) else
                 [[row["id"], d["file"]] for row in d["ended"] if row.get("key") == key and row["who"] == who] for d in self.details(log)]
        return [list(pair) for part in reversed(parts) for pair in part]

    def with_keys(self, log):
        """Every finished request asked with a key: (who, key, id, how, the file it ended in)."""
        for d in self.details(log):
            if gate.names_all(d):
                how = {rid: how for by in d["finished"].values() for how, ids in by.items() for rid in ids}
                stray = next((rid for by in d["keys"].values() for ended in by.values() for rid, _ in ended if rid not in how), None)
                if stray is not None:
                    raise KeeperError(f"keeper: the carry record names under a key a request the files before it do not show ({stray[:12]})")
                yield from ((who, key, rid, how[rid], n) for who, by in d["keys"].items() for key, ended in by.items() for rid, n in ended)
            else:
                yield from ((row["who"], row["key"], row["id"], row["how"], d["file"]) for row in d["ended"] if "key" in row)

    def where(self, log, rid: str) -> Optional[int]:
        """The number of the file a finished request ended in; None when no record says it: one of the
        second form says it of a request with a key only (keyed)."""
        return next((d["file"] for d in self.details(log) if not gate.names_all(d) and any(row["id"] == rid for row in d["ended"])), None)

    def _machine(self, log, who: str, name: str):
        """The steps done of a machine, from the newest carry record back: (the last one that record
        names, the file it was done in, how many it stands for)."""
        for d in self.details(log):
            if gate.names_all(d):
                m = d["machines"].get(who, {}).get(name)
                if m:
                    yield m["last"], m["file"], m["steps"]
            else:
                steps = [row["id"] for row in d["ended"] if row.get("machine") == name and row["who"] == who and row["how"] == "done"]
                if steps:
                    yield steps[-1], d["file"], len(steps)

    def last_step(self, log, who: str, name: str) -> Optional[tuple]:
        """The last step done of a machine: (its id, the number of the file it was done in), or None."""
        return next(((rid, number) for rid, number, _ in self._machine(log, who, name)), None)

    def steps(self, log, who: str, name: str) -> int:
        """How many steps of a machine were done in the files before the newest."""
        return sum(count for _, _, count in self._machine(log, who, name))


def _ends_at(fh, stamp: str) -> bool:
    """Whether the last lines of an open file, as keepers write them, say that it ends at this stamp."""
    fh.seek(max(0, fh.seek(0, os.SEEK_END) - 200))
    return re.search(rb'\n "head": "%s"(,\n "limit": [0-9]+)?\n}\n\Z' % stamp.encode(), fh.read()) is not None


def _first_link(file: str, number: int, stamp: str) -> Optional[dict]:
    """The carry record file `number` of a log starts with, when the file ends at this stamp: read from
    the start and the last lines of the file, without what lies between. A keeper gives every item its
    own line, one space further in for each level, so the first record ends at the first line that is
    two spaces and a brace. None for a file that is laid out in another way or is not the one asked
    for: the caller then reads all of it."""
    try:
        with open(file, "rb") as fh:
            if not _ends_at(fh, stamp):
                return None
            fh.seek(0)
            data = fh.read(2 ** 18)
            name = next((n for n in ("rolled", "goes_on") if data.startswith(b'{\n "%s": [\n  {' % n.encode())), None)
            if name is None:
                return None
            while b"\n  }" not in data:
                more = fh.read(len(data))
                if not more:
                    return None
                data += more
        link = json.loads(data[data.index(b"  {"):data.index(b"\n  }") + 4].decode("utf-8"), parse_constant=_no_constant)
        d = gate.carried((link,))
        if d is None or _name_for(d) != name or not _carry_ok(d) or d["file"] != number - 1 or _unkept(link, _LINK_DEPTH):
            return None
        return link
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        return None


def _carry_of(real: str, number: int, stamp: str, first: str) -> dict:
    """The carry record file `number` of the log starts with; the file must end at this stamp, and this
    record must have the stamp `first`. While a roll-over is under way the file may still stand at the name
    of the log: see _older_file."""
    held = _rolling(real, number)
    if held is not None and _chain.head(held) == stamp:
        return held[0]
    link = _first_link(f"{real}.{number}", number, stamp) or _read_older(real, number, stamp)[0]
    if link.get("prev") != _chain.GENESIS or link.get("seal") != _chain._seal(link["prev"], link["entry"]):
        raise KeeperError(f"keeper: {real}.{number}: broken link at its first record: the carry record was changed")
    if link["seal"] != first:
        raise KeeperError(f"keeper: {real}.{number} does not start with the record the file after it names: it was changed, cut or replaced")
    d = link["entry"]["detail"]
    if gate.names_all(d) and not _finished_ok(d["finished"]):
        raise KeeperError(f"keeper: {real}.{number} does not hold a log")
    return link


def _same_file(a: str, b: str) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def _stale_copy(file: str, old) -> bool:
    """Whether file holds an earlier length of this very log: what a roll-over that was killed
    leaves behind when a keeper that does not roll has written to the log since."""
    try:
        links = _read_file(file)[0]
    except KeeperError:
        return False
    return 0 < len(links) <= len(old) and links == tuple(old[:len(links)])


def _holds(file: str, old) -> bool:
    """Whether file holds these records: it ends at their last stamp."""
    try:
        with open(file, "rb") as fh:
            return _ends_at(fh, _chain.head(old)) or _read_file(file)[0] == tuple(old)
    except (OSError, KeeperError):
        return False


def _keep_old(path: str, number: int, old) -> None:
    """The first half of a roll-over: give the file of the log a second name, `<log>.<number>`,
    and put that name on disk. Nothing is copied: the name is a hard link to the same file,
    whose content was synced when it was saved. The name is made under a name of this writer's
    own first and renamed into place, so `<log>.<number>` is this file or is not there. After
    this the log is still not rolled: no file names `<log>.<number>` as the file before it.
    (26 Dec 2026) What was linked is read before it gets the name: a writer whose lock was deleted, while
    another rolled the log over, put that one's new file in the place of the full one, which was gone."""
    target = f"{path}.{number}"
    mine = _own(path + ".tmp.")
    try:
        try:
            os.link(path, mine)
            if not _holds(mine, old):
                raise KeeperError(f"keeper: {path} was written by another writer while this one was at work; nothing was written")
            if os.path.lexists(target) and not _same_file(target, path) and not _stale_copy(target, old):
                raise KeeperError(f"keeper: cannot go on from {path} in a new file: {target} is in the way and is not "
                                  f"an earlier length of this log; move it away")
            os.replace(mine, target)
        finally:
            try:
                os.remove(mine)  # still there when the name already was this file: such a rename does nothing
            except OSError:
                pass
        _sync_dir(os.path.dirname(path))
    except OSError as err:
        raise KeeperError(f"keeper: cannot go on from {path} in a new file: {target} could not be put on disk "
                          f"({err.strerror or err}); nothing was written")


def parts(path: str) -> list:
    """Every file of the log, oldest first, each as load gives a log: the newest is the file at
    path, the others stand beside it as `<path>.1`, `<path>.2` and so on. Each file is checked
    against its own head, and each must end at the stamp the carry record after it names and be
    the file with the number that record names. A file that is missing is an error. What the
    records and the carry records say is not judged here: audit does that."""
    log = _read_file(path)[0]
    path = _real(path)
    out, before = [log], gate.carried(log)
    while before is not None:
        number, older = before["file"], f"{path}.{before['file']}"
        if not os.path.lexists(older):
            raise KeeperError(f"keeper: {older} is missing: the log goes on from it")
        log = _read_file(older)[0]
        if _chain.head(log) != before["from"]:
            raise KeeperError(f"keeper: {older} does not end at the stamp the file after it names: it was changed, cut or replaced")
        earlier = gate.carried(log)
        if (earlier["file"] if earlier else 0) != number - 1:
            raise KeeperError(f"keeper: {older} is not file {number} of the log")
        out.append(log)
        before = earlier
    return out[::-1]


def _same(a: Any, b: Any) -> bool:
    """Equal as the seals see it (in Python True == 1; in a seal it is not)."""
    try:
        return gate._record._hash.hash_value(a) == gate._record._hash.hash_value(b)
    except Exception:
        return False


def _carry_fault(rules, before, log) -> str:
    """What is wrong with the carry record `log` starts with, given the file before it, or "".
    The carry record is not believed: it is computed again from the file before and compared."""
    second = gate.names_all(gate.carried(log))
    want, got = _carry(rules, before, second)[0]["entry"], log[0]["entry"]
    if _same(want, got):
        return ""
    w, g = want["detail"], got["detail"]

    def ended(d):
        if not second:
            return {(row["rule"], row["how"], row["id"]) for row in d["ended"]}
        return {(rule, how, rid) for rule, by in d["finished"].items() for how, ids in by.items() for rid in ids}

    extra, missing = sorted(ended(g) - ended(w)), sorted(ended(w) - ended(g))
    if extra:
        return f"the carry record claims a finished request the file before it does not show ({extra[0][2][:12]} as {extra[0][1]})"
    if missing:
        return f"the carry record leaves out a finished request of the file before it ({missing[0][2][:12]}, {missing[0][1]})"
    wo, go = {row["id"]: row for row in w["open"]}, {row["id"]: row for row in g["open"]}
    for rid in wo:
        if rid not in go:
            return f"the carry record drops an open request of the file before it ({rid[:12]})"
        if not _same(wo[rid], go[rid]):
            return f"the carry record alters an open request of the file before it ({rid[:12]})"
    for rid in go:
        if rid not in wo:
            return f"the carry record holds an open request the file before it does not ({rid[:12]})"
    if [row["id"] for row in w["open"]] != [row["id"] for row in g["open"]]:
        return "the carry record does not hold the open requests in their order"
    if second and not _same(w["slips"], g["slips"]):
        return "the carry record does not hold the slips the file before it took"
    if not _same(w["records"], g["records"]):
        return "the carry record does not count the records before it rightly"
    if not second:
        if w["first"] != g["first"]:
            return "the carry record does not name the first record of the file before it"
        rows = {row["id"]: row for row in g["ended"]}
        for row in w["ended"]:
            if rows[row["id"]] != row:
                return f"the carry record alters a finished request of the file before it ({row['id'][:12]})"
        if w["ended"] != g["ended"]:
            return "the carry record does not hold the finished requests in their order"
        return "the carry record is not the one the file before it gives"
    if not _same(w["keys"], g["keys"]):
        def keyed(d):  # each request named under a key, with the file it is said to have ended in (the smallest, when it is named twice)
            out: dict = {}
            for by in d["keys"].values():
                for ended in by.values():
                    for rid, number in ended:
                        out[rid] = min(out.get(rid, number), number)
            return out

        wk, gk = keyed(w), keyed(g)
        for rid in sorted(set(gk) - set(wk)):
            return f"the carry record names under a key a request the files before it do not show ({rid[:12]})"
        for rid in sorted(set(wk) - set(gk)):
            return f"the carry record leaves out a request asked with a key ({rid[:12]})"
        for rid in sorted(wk):
            if gk[rid] != wk[rid]:
                return f"the carry record names another file than the one a request ended in ({rid[:12]}: {gk[rid]} for {wk[rid]})"
        return "the carry record does not hold the keys of the files before it"
    if not _same(w["machines"], g["machines"]):
        def moved(d):
            return {(who, name): m for who, by in d["machines"].items() for name, m in by.items()}

        wm, gm = moved(w), moved(g)
        for at in sorted(wm):
            if at not in gm:
                return f"the carry record leaves out a machine of the files before it (last step {wm[at]['last'][:12]})"
            if gm[at]["last"] != wm[at]["last"]:
                return f"the carry record names a last step of a machine that is not its last ({gm[at]['last'][:12]} for {wm[at]['last'][:12]})"
            if gm[at]["file"] != wm[at]["file"]:
                return (f"the carry record names another file than the one the last step of a machine is in "
                        f"({wm[at]['last'][:12]}: {gm[at]['file']} for {wm[at]['file']})")
            if gm[at]["steps"] != wm[at]["steps"]:
                return (f"the carry record does not count the steps of a machine rightly "
                        f"({wm[at]['last'][:12]}: {gm[at]['steps']} for {wm[at]['steps']})")
        for at in sorted(gm):
            if at not in wm:
                return f"the carry record holds a machine the files before it do not (last step {gm[at]['last'][:12]})"
    return "the carry record is not the one the file before it gives"


# The full file a roll-over under way goes on from, for the thread that runs the change: see _rolling.
_ROLLING = threading.local()


def _rolling(path: str, number: int) -> Optional[tuple]:
    """Inside a change that update has handed the file that goes on from a full one: that full
    file, as update read and checked it under the lock it still holds, when it is file `number`
    of the log at `path` (the real file); else None. The change is handed the new file alone,
    and the name `<log>.<number>` is not there yet; a reader of level 5 that needs the file
    before (for a key, for the last step of a machine) took it from disk a second time, at the
    name of the log, and checked it a second time. Now it asks here. (7 Dec 2026, evening.)"""
    held = getattr(_ROLLING, "held", {}).get(path)
    return held[1] if held is not None and held[0] == number else None


def _older_file(real: str, number: int, stamp: str, older: Optional[dict] = None) -> tuple:
    """The older file with this number: it must end at this stamp, which the file after it names, and
    have every seal (26 Dec 2026: only its last one was looked at, so a result changed in it was
    believed). While a roll-over is under way (inside the keeper's update, or
    after a kill half way through one) the file before the new one still stands at the name of
    the log, and `<log>.<number>` is not there yet or holds an earlier length: then the file at
    the name of the log is the one. For the toolbox and the kept machine: `older` holds the files one of their
    calls has read already, by number; one of them is given again when it ends at the stamp, and
    what is read is put in."""
    if older is not None and number in older and _chain.head(older[number]) == stamp:
        return older[number]
    part = _read_older(real, number, stamp)
    _note_before(part)
    if older is not None:
        older[number] = part
    return part


def _read_older(real: str, number: int, stamp: str) -> tuple:
    held = _rolling(real, number)  # inside a roll-over: the full file the keeper has just read and checked
    if held is not None and _chain.head(held) == stamp:
        return held
    name = f"{real}.{number}"
    for file in (name, real):
        if not os.path.lexists(file):
            continue
        try:
            part = load(file, rolled=True)
        except KeeperError:
            if file == name:
                continue
            raise
        if _chain.head(part) == stamp:
            earlier = gate.carried(part)
            if (earlier["file"] if earlier else 0) != number - 1:
                raise KeeperError(f"keeper: {file} is not file {number} of the log")
            at = _chain.first_broken(part)
            if at >= 0:
                raise KeeperError(f"keeper: {file}: broken link at record {at}: the file was changed")
            return part
    if not os.path.lexists(name):
        raise KeeperError(f"keeper: {name} is missing: the log goes on from it")
    raise KeeperError(f"keeper: {name} does not end at the stamp the file after it names: it was changed, cut or replaced")


def _lock(path: str, lock: str, wait: float) -> str:
    """Take the lock of the log at path, waiting up to `wait` seconds. Returns this holder's token."""
    deadline = time.monotonic() + wait
    while True:
        try:
            token = _take(lock)
            if token:
                break
            raise FileExistsError
        except FileExistsError:
            late = time.monotonic() >= deadline
            owner = _owner(lock, ask=late)  # starting `ps` at every try would slow a busy log: once, at the end
            if owner is not None and owner["alive"] is False:
                raise _locked(f"keeper: {path} is locked by another writer, process {owner['pid']} on this machine, "
                              f"which is no longer running; call clear_dead_lock or delete {lock}")
            if late:
                raise _locked(f"keeper: {path} is locked by another writer; if none is running, delete {lock}")
            time.sleep(0.05)
        except OSError as err:
            # Not a lock held by someone: the folder is missing or may not be written. Waiting will not help.
            raise KeeperError(f"keeper: cannot take the lock for {path}: {err.strerror or err}")
    return token


def update(path: str, change: Callable[[tuple], tuple], wait: float = 5.0, rules=None) -> tuple:
    """Load, change, save, with one writer at a time. Nothing is saved when change raises.

    (7 Dec 2026) A log may be in several files. A caller that gives the rules says it knows that:
    change may then be handed the newest file alone, which starts with a carry record, and when
    that file has reached its limit, a new file that holds the carry record alone. The log rolls
    over only when change adds a record to it. Without the rules a log in several files is
    refused, and a log in one file is never rolled over, however long it is."""
    path = _real(path)
    lock = path + ".lock"
    token = _lock(path, lock, wait)
    try:
        old, limit = _read_file(path)
        if rules is None and gate.carried(old) is not None:
            raise KeeperError(f"keeper: {path} goes on from an older file (it starts with a carry record), and update "
                              f"without the rules reads a log that is whole in one file")
        full = limit if limit is not None else DEFAULT_LIMIT
        if rules is not None and full and len(old) >= full:
            # The file is full. The change is tried on the file that would go on from it. Only
            # when it adds a record is anything rolled: first the old file gets its name and that
            # name is put on disk, then the new file takes the name of the log in one rename.
            fresh = _carry(rules, old)
            if not hasattr(_ROLLING, "held"):
                _ROLLING.held = {}
            _ROLLING.held[path] = (gate.carried(fresh)["file"], old)
            try:
                log = tuple(change(fresh))
            finally:
                _ROLLING.held.pop(path, None)
            if log[:1] != fresh:
                raise KeeperError("keeper: a change may only add records to a log that goes on in a new file")
            if len(log) > 1:
                _keep_links(log)
                _still_locked(path, lock, token)
                _keep_old(path, gate.carried(fresh)["file"], old)
                _write(path, log, lock, token, limit)
                return log
            log = old  # nothing was added: nothing rolls, and the file is saved as every update saves it
        else:
            log = change(old)
            _keep_links(list(log)[len(old):])  # what this change adds; what was there was checked by load
        _write(path, log, lock, token, limit)
        return log
    finally:
        # (6 Dec 2026: the release removed whatever lock file was there, also another writer's.)
        _release(lock, token)


def set_limit(path: str, limit: Optional[int], wait: float = 5.0) -> None:
    """Say after how many records a file of this log is full (at least 2; 0: never; None: the
    keeper's default). The limit is kept in the file of the log, beside its head, and every save
    of this keeper keeps it. It decides when a writer rolls over, and nothing else: a checker
    does not read it."""
    if limit is not None and not _limit_ok(limit):
        raise KeeperError("keeper: a limit is a whole number of records, at least 2, or 0 for a log that never rolls over")
    path = _real(path)
    lock = path + ".lock"
    token = _lock(path, lock, wait)
    try:
        _write(path, _read_file(path)[0], lock, token, limit)
    finally:
        _release(lock, token)


def _take(file: str) -> Optional[str]:
    """Create file holding who takes it ({pid, host, at, ns, start, token}), only if it is not there.
    Returns the token when this call made it, else None. The owner is written to a file of this
    writer's own first, which is then linked into place: the file appears with its owner in it,
    or not at all (BUGS row 205). A writer killed between the link and the removal of its own file
    leaves that file (`<file>.<pid>.<hex>.<tag>`); clear_dead_lock removes it.
    ns, the pid namespace, tells two containers with one host name apart; token, a random word of
    this holder, tells a writer that the lock at the name is no longer its own (BUGS row 518).
    start, when this process was started, tells it from a later one with the same pid (see _started)."""
    mine, token = _own(file + "."), uuid.uuid4().hex
    try:
        fd = os.open(mine, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            os.write(fd, json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "at": _utc_now(),
                                     "ns": _ns(), "start": _started(os.getpid()), "token": token}).encode())
        finally:
            os.close(fd)
        os.link(mine, file)  # fails when file is there; never replaces it
        return token
    except FileExistsError:
        return None
    finally:
        try:
            os.remove(mine)
        except OSError:
            pass


def _token(file: str) -> Optional[str]:
    seen = _seen(file)
    return seen["token"] if seen else None


def _release(file: str, token: Optional[str]) -> None:
    """Remove a lock, a clearer's file or a marker, only when it is still this holder's own."""
    try:
        if token and _token(file) == token:
            os.remove(file)
    except OSError:
        pass


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _state(file: str) -> str:
    try:
        with open(file, encoding="ascii", errors="replace") as fh:
            return fh.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return ""


def _ps_state(pid: int) -> str:
    """The state letter `ps` gives a process, for a system without /proc (a Mac): "Z" for a zombie,
    "" when it cannot be asked."""
    import subprocess
    try:
        return subprocess.run(["/bin/ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True, timeout=5).stdout.strip()[:1]
    except (OSError, ValueError, subprocess.SubprocessError):
        return ""


def _zombie(pid: int, ask: bool = True) -> bool:
    """A process that has ended but whose parent has not collected it yet: it still answers a
    signal, but it runs nothing and holds nothing (BUGS row 204). Read from /proc on Linux; on a
    system without it `ps` is asked, unless ask is False (row 694). Only when none of its threads is
    alive: a live process whose first thread has ended shows Z there (row 518)."""
    try:
        threads = os.listdir(f"/proc/{pid}/task")
    except OSError:
        threads = []
    states = [s for s in (_state(f"/proc/{pid}/task/{t}/stat") for t in threads) if s]
    if states:
        return all(s in ("Z", "X") for s in states)
    state = _state(f"/proc/{pid}/stat")
    if not state and ask and not os.path.exists("/proc/self/stat"):
        state = _ps_state(pid)
    return state == "Z"


def _started(pid: int) -> str:
    """When the process with this pid was started, in the system's own count (field 22 of
    /proc/<pid>/stat, clock ticks since the machine started: no change of the clock moves it), or ""
    where the system does not say it. Two processes that had one pid, one after the other, differ in it.
    /proc is asked only when it shows this process under its own pid: a /proc of another pid
    namespace shows somebody else at that number."""
    try:
        if os.readlink("/proc/self") != str(os.getpid()):
            return ""
        with open(f"/proc/{pid}/stat", encoding="ascii", errors="replace") as fh:
            return fh.read().rsplit(")", 1)[1].split()[19]
    except (OSError, IndexError):
        return ""


def lock_owner(path: str) -> Optional[dict]:
    """Who holds the lock of the log at path: {pid, host, at, alive}, or None when there is no
    lock or it does not say (a lock from an older writer). alive is True or False for a process
    on this machine, None when the lock was taken on another machine, or in another pid
    namespace (another container), where this one cannot look."""
    owner = _owner(_real(path) + ".lock")
    return None if owner is None else {key: owner[key] for key in ("pid", "host", "at", "alive")}


def _pid_alive(pid: int, ask: bool = True) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass  # it exists; we may not signal it
    return not _zombie(pid, ask)


def _seen(file: str) -> Optional[dict]:
    """What an owner file says: {pid, host, at, ns, start, token}, or None when it does not say."""
    try:
        with open(file, encoding="utf-8") as fh:
            owner = json.load(fh)
        pid, host = owner["pid"], owner["host"]
        if type(pid) is not int or pid <= 0 or not isinstance(host, str):
            return None
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None
    ns, token, start = owner.get("ns"), owner.get("token"), owner.get("start")
    return {"pid": pid, "host": host, "at": owner.get("at"), "ns": ns if isinstance(ns, str) else "",
            "start": start if isinstance(start, str) else "", "token": token if isinstance(token, str) else None}


def _owner(file: str, ask: bool = True) -> Optional[dict]:
    """_seen, and whether that process is alive: True or False when it is on this host and in
    this pid namespace, None when it is somewhere this process cannot look. An owner record with
    no namespace (written by a keeper older than 6 Dec 2026, or on a system that has none) is
    judged by host name and pid, as before. ask: see _zombie.
    (24 Dec 2026) A pid is used again: a container that is started again has the same host name,
    the same process 1 and mostly the same namespace number, and after a reboot any program can
    have the pid. The dead holder then counted as alive for as long as the other one ran. So the
    process must also have been started when the record says, where both can be read."""
    seen = _seen(file)
    if seen is None:
        return None
    here = seen["host"] == socket.gethostname() and (not seen["ns"] or not _ns() or seen["ns"] == _ns())
    alive = _pid_alive(seen["pid"], ask) if here else None
    if alive and seen["start"] and _started(seen["pid"]) not in ("", seen["start"]):
        alive = False
    return dict(seen, alive=alive)


def _steal(file: str, judged: dict) -> bool:
    """Remove file, only if it is still the one that was judged. It is renamed to a name of this
    process's own first, which one process at most can do, and looked at again there; another
    one found in its place is put back. True when the judged file was removed.
    Removed by name after it was read, it could be the file another clearer had just made in its
    place (BUGS row 519)."""
    mine = _own(file + ".")
    try:
        os.rename(file, mine)
    except OSError:
        return False
    got = _seen(mine)
    same = got is not None and all(got[key] == judged[key] for key in ("pid", "host", "at", "ns", "token"))
    if not same:
        try:
            os.link(mine, file)  # put it back, unless another one stands there by now
        except OSError:
            pass
    try:
        os.remove(mine)
    except OSError:
        pass
    return same


def clear_dead_lock(path: str) -> bool:
    """Remove the lock of the log at path, only when it says it was taken by a process on this
    machine that is no longer running. True when a lock was removed. A lock that does not say
    who took it, or was taken on another machine or in another pid namespace, or whose process
    is running, is left alone.
    The log itself is safe either way: a writer that died before its save changed nothing."""
    path = _real(path)
    lock, clearing = path + ".lock", path + ".lock.clearing"
    _sweep(path)
    try:
        token = _take(clearing)  # one clearer at a time
        if not token:
            mate = _owner(clearing)
            if mate is None or mate["alive"] is not False:
                return False
            token = _take_over(clearing, mate)
            if not token:
                return False
    except OSError:
        return False
    try:
        owner = _owner(lock)
        if owner is None or owner["alive"] is not False:
            return False
        return _steal(lock, owner)
    except OSError:
        return False
    finally:
        _release(clearing, token)  # (6 Dec 2026: removed whatever clearer's file was there)


def _take_over(clearing: str, mate: dict) -> Optional[str]:
    """A clearer that was killed left its file: remove exactly that file and take its place."""
    return _take(clearing) if _steal(clearing, mate) else None


def _sweep(path: str) -> None:
    """Remove what killed writers left of their own files (`<log>.lock.<pid>.<hex>.<tag>`, and
    the same under .lock.clearing, .running.<id>, .tmp and .new), when the tag says they were
    made on this host and pid namespace and that process is gone. A live writer's own file, and
    a file made somewhere else, is left alone. So is a file named without the tag (keepers before
    6 Dec 2026): it is never read and can be deleted by hand."""
    folder, base = os.path.split(os.path.abspath(path))
    try:
        names = os.listdir(folder)
    except OSError:
        return
    tag = _tag()
    for prefix in (base + ".lock.", base + ".lock.clearing.", base + ".running.", base + ".tmp.", base + ".new."):
        for name in names:
            rest = name[len(prefix):].split(".") if name.startswith(prefix) else []
            if prefix.endswith(".running."):
                if len(rest) == 1 and len(rest[0]) == 16:  # a marker itself, left by a process that died after its outcome
                    owner = _owner(os.path.join(folder, name))
                    if owner is not None and owner["alive"] is False:
                        try:
                            os.remove(os.path.join(folder, name))
                        except OSError:
                            pass
                    continue
                rest = rest[1:]  # <log>.running.<id>.<pid>.<hex>.<tag>: a marker's own file
            if (len(rest) == 3 and rest[0].isascii() and rest[0].isdigit() and len(rest[1]) == 8 and rest[2] == tag
                    and not _pid_alive(int(rest[0]))):
                try:
                    os.remove(os.path.join(folder, name))
                except OSError:
                    pass


def now(log, at: Optional[str] = None) -> str:
    """The time for the next record: the clock in UTC, never earlier than the last record."""
    t = at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return max(t, log[-1]["entry"]["when"]) if log else t


# ---- reading ----
def _newest(path: str) -> tuple:
    """The file at path: the whole log, or the newest file of a log in several."""
    return _read_file(path)[0]


def _count(log) -> int:
    """How many records the log holds up to the end of this file, in all its files."""
    before = gate.carried(log)
    return (before["records"] if before else 0) + len(log)


def requests(path: str, rules) -> list:
    """Every request of the log, oldest first. For a log in several files every file is read."""
    files = parts(path)
    today = now(files[-1])
    if len(files) == 1:
        return _gate(lambda: gate.requests(rules, files[0], at=today))
    rows: dict = {}
    for log in files:
        for q in _gate(lambda: gate.requests(rules, log, at=today if log is files[-1] else None)):
            rows[q["id"]] = q  # a request carried on is told again by each file, as it stood at that file's end
    return list(rows.values())


def pending(path: str, rules, at: Optional[str] = None) -> list:
    """The requests that still need something: an approval, to be run, or a person to resolve them.
    For a log in several files only the newest is read: every open request is in it.
    It tells where they stand now (or at `at`): one whose approval has run out waits again (27 Dec 2026)."""
    log = _newest(path)
    return [q for q in _gate(lambda: gate.requests(rules, log, at=now(log, at))) if q["status"] in OPEN]


def find(path: str, rules, prefix: str, at: Optional[str] = None) -> dict:
    """The one request whose id starts with prefix (at least 6 characters). For a request that
    finished in an older file of the log, that file is found and read."""
    log = _read_file(path)[0]
    path = _real(path)
    q = _find_in(rules, log, prefix, _Past(path), at)
    if q["who"] is not None:
        return q
    # A carry record of the third form names what ended in the very file before it; one of the
    # second, what ended there or in any file before that. Each file must be the one the file after it
    # names (26 Dec 2026: a file cut before the end of a request told that it was still waiting).
    named = gate.carried(q["named_by"])
    stamp = named["from"]
    for number in range(named["file"], 0 if gate.names_all(named) else named["file"] - 1, -1):
        part = _older_file(path, number, stamp)
        for row in _gate(lambda: gate.requests(rules, part)):
            if row["id"] == q["id"]:
                return row
        stamp = (gate.carried(part) or {"from": ""})["from"]
    raise KeeperError(f"keeper: the older files of {path} do not hold the request {q['id'][:12]} its carry record names")


def audit(path: str, rules) -> dict:
    """{ok, at, reason}: the head, every link, every rule and every signature, checked again.
    For a log in several files: every file, oldest first, each as a log of its own; that each
    ends at the stamp the next one names; and that each carry record is exactly the one the file
    before it gives, computed again here. `at` is then the position in the file the reason names."""
    if _all_check_out(_real(path), rules, anew=True) is not None:
        return {"ok": True, "at": -1, "reason": ""}
    return _audited(path, rules)[0]


# The older files that checked out while this process ran, for its next action: see _all_check_out.
_CHECKED: dict = {}


def _plain_copy(value):
    """A copy of rules that are plain data, whose repr tells them from any others. Raises TypeError for
    a value of any other type. (The hash of level 0 will not do: it reads half a character as U+FFFD, and
    the gate does not, so two tables of rules that judge a log differently had one hash.)"""
    kind = type(value)
    if kind is dict:
        return {_plain_copy(name): _plain_copy(v) for name, v in value.items()}
    if kind in (list, tuple, set, frozenset):
        return kind([_plain_copy(v) for v in value])
    if value is None or kind in (str, bool, int, float):
        return value
    raise TypeError("rules that are not plain data")


def _all_check_out(real: str, rules, anew: bool = False) -> Optional[str]:
    """For a log in several files that checks out, every file of it: the seal of the carry record the
    newest starts with. None for every other log; `_audited` then says what is wrong, if anything is.

    From the oldest file on, with a file and the one before it in hand. A file checks out when the gate
    accepts it from its own carry record; the log does when each file starts with the carry record the
    file before it gives, by its seal: that covers its number, its last stamp and all it hands on.

    Each carry record is worked out here, from the file before, and sealed once. The file that follows
    must start with that very record: it is compared with it (`_links`), and what is read after that is
    the one worked out, not the one in the file.

    What a file gives depends on the rules and on its bytes alone, and on the form the next file has.
    _CHECKED holds, by the first two, the seal of the carry record each file that checked out starts
    with (None for the first file) and, by the form, the seal of the one it gives. So a file is read
    every time, and checked again only when one of the two is another. anew: every file is checked
    again, for audit, which believes nothing.
    Rules that are not plain data are not remembered, and the files are judged by a copy of the rules,
    the one the key is made of: a caller's own table may be changed by another thread meanwhile.
    (25 Dec 2026: every action checked every file again, 32 seconds on a log of 20 000 calls.)"""
    if not os.path.lexists(f"{real}.1"):
        return None
    try:
        rules = _plain_copy(rules)
        law = hashlib.sha256(repr(rules).encode("utf-8")).digest()
        log = _read_file(real)[0]
        gate.requests(rules, log)
        newest = gate.carried(log)
        if newest is None:
            return None
        before = None  # the file before
        for number in range(1, newest["file"] + 1):
            file = f"{real}.{number}"
            data = _bytes_of(file)
            key = (law, hashlib.sha256(data).digest())
            part = _Checked(rules, file, data, before, None if anew else _CHECKED.get(key))
            starts, second, _ = part.kept
            if starts != (before.seal(second) if before else None):
                return None
            if len(_CHECKED) >= 2 ** 16:
                _CHECKED.clear()
            _CHECKED[key], before = part.kept, part
        return log[0]["seal"] if log[0]["seal"] == before.seal(gate.names_all(newest)) else None
    except Exception:  # whatever is wrong, _audited finds it again and says it
        return None


class _Checked:
    """An older file in the hand of _all_check_out: read this time, or known by its bytes (`kept`).
    kept: the seal of the carry record it starts with (None for the first file), whether that is of
    the second form, and the seals of the carry records it gives, by their form. The gate has judged
    every record of the file by the time one of those is there."""

    def __init__(self, rules, file: str, data: bytes, before: Optional["_Checked"], kept: Optional[tuple]):
        self._rules, self._file, self._data, self._given, self._log = rules, file, data, {}, None
        if kept is None:
            self._read(before)
            carry = gate.carried(self._log)
            kept = _carry_seal(self._log), carry is not None and gate.names_all(carry), {}
        self.kept = kept

    def _read(self, before: Optional["_Checked"]) -> None:
        self._log = _links(self._file, self._data, before.gives if before else None)[0]
        self._known = before is not None and any(link is self._log[0] for link in before._given.values())

    def gives(self, second: bool) -> Optional[dict]:
        """The carry record the next file must start with, worked out; None when this file was not read."""
        if second not in self._given and self._log is not None:
            link = self._given[second] = _chain.append((), _handed_on(self._rules, self._log, self._known, second))[0]
            self.kept[2][second] = link["seal"]
            _note_before(self._log)
        return self._given.get(second)

    def seal(self, second: bool) -> str:
        if second not in self.kept[2]:
            if self._log is None:  # known, but the file after it was of the other form when it was checked
                self._read(None)
            self.gives(second)
        return self.kept[2][second]


def _audited(path: str, rules) -> tuple:
    """What audit says, and the newest file it read (None when the files could not be read)."""
    try:
        files = parts(path)
    except KeeperError as err:
        return {"ok": False, "at": 0, "reason": str(err)}, None
    if len(files) == 1:
        return gate.audit(rules, files[0]), files[0]
    real = _real(path)
    for number, log in enumerate(files, 1):
        verdict = gate.audit(rules, log)
        if verdict["ok"] and number > 1:
            try:
                fault = _carry_fault(rules, files[number - 2], log)
            except KeeperError as err:
                fault = str(err)
            if fault:
                verdict = {"ok": False, "at": 0, "reason": fault}
        if not verdict["ok"]:
            name = real if number == len(files) else f"{real}.{number}"
            return {"ok": False, "at": verdict["at"], "reason": f"{verdict['reason']} (in {name})"}, files[-1]
    return {"ok": True, "at": -1, "reason": ""}, files[-1]


def _carry_seal(log) -> Optional[str]:
    """The seal of the carry record this file starts with; None for a log that is whole in one file."""
    return log[0]["seal"] if gate.carried(log) is not None else None


def _whole_log(path: str, rules) -> Callable[[tuple], None]:
    """Before anything is run: the whole log checked, as audit does. (25 Dec 2026, the owner's
    decision. Until then act believed the carry record, so whoever could write the file could put
    a request there that nobody asked for, as allowed, and act ran it.)

    It reads every file, so it is called before the lock is taken: other writers wait for a start,
    not for the reading. What it gives is called inside the change, with the log as it is under the
    lock. The gate judges every record of that file there, so all that is left is that its carry
    record is still the one checked. When another writer has rolled the log over since, the whole
    log is checked again, under the lock. A log in one file has no carry record and costs nothing.
    An older file this process has checked before is read and compared, not checked anew."""
    def check() -> Optional[str]:
        seal = _all_check_out(path, rules)
        if seal is not None:
            return seal
        verdict, newest = _audited(path, rules)
        if not verdict["ok"]:
            reason = verdict["reason"]
            raise KeeperError(f"keeper: the log does not check out, and nothing was run: {reason[len('keeper: '):] if reason.startswith('keeper: ') else reason}")
        return _carry_seal(newest)

    checked = check() if os.path.lexists(path + ".1") else None

    def still(log) -> None:
        before = gate.carried(log)
        # this start rolls the log over: the new file was just made from the full one, which is the one to look at
        seal = _carry_seal((before and _rolling(path, before["file"])) or log)
        if seal is not None and seal != checked and seal != check():
            raise KeeperError("keeper: the log was changed while it was checked, and nothing was run")

    return still


def _gate(call):
    # (6 Dec 2026: only a ValueError was turned into a KeeperError. Data with two keys that
    # differ only in a lone surrogate came out of the hash brick as a bare TypeError.)
    try:
        return call()
    except (ValueError, TypeError, RecursionError, OverflowError) as err:
        raise KeeperError(str(err) or type(err).__name__)


# ---- writing ----
def sign_request(log, who: str, what: str, rule: str, when: str, data: Any, secret: Optional[str], rules=None) -> Optional[str]:
    """The asker's signature of a request about to be added to this log, or None without a key.
    It is made for this place: the head of the log as it is now, inside the lock.
    rules: the rules the request is asked under; where its rule is stamped, the stamp is signed too."""
    if secret is None:
        return None
    try:
        stamp = gate.stamp_for(rules, rule) if rules is not None else None
        return _signature.sign(gate.request_message(_chain.head(log), who, what, rule, when, data, stamp), secret)
    except ValueError:
        raise KeeperError("keeper: that is not a signing key")


def request(path: str, rules, who: str, what: str, rule: str, data: Any = None, at: Optional[str] = None,
            secret: Optional[str] = None) -> str:
    """Record a request and return its id. With a secret key the request is signed by its asker,
    which a rule that lists askers demands."""
    _keep(data)

    def change(log):
        when = now(log, at)
        sig = sign_request(log, who, what, rule, when, data, secret, rules)
        return _gate(lambda: gate.request(rules, log, who, what, rule, when, data, sig))

    log = update(path, change, rules=rules)
    return _chain.head(log)


def answer(path: str, rules, kind: str, prefix: str, who: str, secret: Optional[str] = None, at: Optional[str] = None,
           until: Optional[str] = None) -> dict:
    """Approve or deny (kind "approve" or "deny"). With a secret key the answer is signed.
    until: the last time at which an approval is good, as 2026-11-22T10:00:00Z; without it, it has no end."""
    if kind not in ("approve", "deny"):
        raise KeeperError('keeper: an answer is "approve" or "deny"')
    if until is not None and (kind == "deny" or not gate._record.is_when(until)):
        raise KeeperError("keeper: only an approval has an end, and it is a time such as 2026-11-22T10:00:00Z")

    past, found = _Past(path), []

    def change(log):
        q = _find_in(rules, log, prefix, past, at)
        found[:] = [q["id"]]
        when = now(log, at)
        if until is not None and until < when:
            raise KeeperError(f"keeper: that approval would have ended already: it is {when}")
        sig, end = None, () if until is None else (until,)
        if secret is not None:
            try:
                sig = _signature.sign(gate.approval_message("approval" if kind == "approve" else "denial", q["id"], who, when, *end), secret)
            except ValueError:
                raise KeeperError("keeper: that is not a signing key")
        return _gate(lambda: (gate.approve if kind == "approve" else gate.deny)(rules, _judges(log, q["id"], past), who, q["id"], when, sig, *end))

    log = update(path, change, rules=rules)
    return _find_in(rules, log, found[0], None, at)


def run_command(command: str, cwd: Optional[str] = None, timeout: float = 60.0) -> Tuple[bool, dict]:
    """Run a check command in a shell and report (passed, evidence). It passes when it ends with
    code 0 in time. The evidence is the command, the exit code, a fingerprint of everything it
    printed and the last 400 characters of it."""
    import hashlib
    import subprocess
    try:
        # (6 Dec 2026: output that was not UTF-8 raised UnicodeDecodeError and nothing was recorded.
        # A byte that is no text is now read as U+FFFD.)
        r = subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
        code, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        code, out = -1, f"no answer within {timeout:g} s"
    return code == 0, {"command": command, "exit": code, "output_sha256": hashlib.sha256(out.encode("utf-8")).hexdigest(),
                       "output_tail": out.strip()[-400:]}


def check(path: str, rules, prefix: str, who: str, run: Callable[[dict], Tuple[bool, Any]], secret: Optional[str] = None,
          at: Optional[str] = None) -> dict:
    """Run a request's check and record what was seen: run gets the request and returns
    (passed, evidence). With a secret key the record is signed. The check runs outside the lock."""
    q = find(path, rules, prefix, at)
    passed, evidence = run(q)
    passed = passed is True
    _keep(evidence)

    def change(log):
        when = now(log, at)
        sig = None
        if secret is not None:
            try:
                sig = _signature.sign(gate.check_message(q["id"], who, when, passed, evidence), secret)
            except ValueError:
                raise KeeperError("keeper: that is not a signing key")
        return _gate(lambda: gate.checked(rules, _judges(log, q["id"], past), who, q["id"], when, passed, evidence, sig))

    past = _Past(path)
    return _find_in(rules, update(path, change, rules=rules), q["id"], None, at)


def _judges(log, rid: str, past: _Past) -> tuple:
    """The log whose gate is asked for a change of this request: `log`, the newest file, when that holds
    it; for one that finished in an older file, the carry record that names it, as a log of its own.
    The gate refuses every change of a finished request, and there it knows it and says why in the
    words it has for it in a log that is whole in one file."""
    if any(link["seal"] == rid for link in log) or any(row.get("id") == rid for row in (gate.carried(log) or {"open": ()})["open"]):
        return log
    return next(((link,) for _, _, _, link in past.starts_with(log, rid)), log)


def _find_in(rules, log, prefix: str, past: Optional[_Past] = None, at: Optional[str] = None) -> dict:
    """The one request of the log whose id starts with prefix; `log` is its newest file. A request that
    finished in an older file is found in a carry record (`past`) by its id, its rule and how it
    ended, and is given with those, with that record as `named_by`, and nothing else (who, what,
    when and data are None): enough to refuse it by name. Without `past` only this file is looked in."""
    known = isinstance(prefix, str) and len(prefix) >= 6
    hits = [q for q in _gate(lambda: gate.requests(rules, log, at=now(log, at))) if known and q["id"].startswith(prefix)]
    if known and past is not None and not (hits and len(prefix) == 64):  # a whole id is one request's
        hits += [{"id": rid, "who": None, "what": None, "rule": rule, "when": None, "data": None, "status": how, "approvals": [],
                  "checked": None, "named_by": (link,)} for rid, rule, how, link in past.starts_with(log, prefix)]
    if len(hits) != 1:
        raise KeeperError(f"keeper: {'no' if not hits else 'more than one'} request starts with {prefix!r} (give at least 6 characters)")
    return hits[0]


def _whole_tries(attempts: Any) -> int:
    """How many tries: a whole number, at least 1. Anything else is one try."""
    try:
        if isinstance(attempts, bool) or attempts != attempts or attempts < 1:
            return 1
        return int(attempts) if attempts != float("inf") else 1
    except (TypeError, ValueError, OverflowError):
        return 1


def act(path: str, rules, prefix: str, effect: Callable[[dict], Any], at: Optional[str] = None,
        attempts: int = 1, wait_ms: float = 0, outcome_wait: float = 60.0) -> dict:
    """Carry out an allowed request, at most once.

    With attempts above 1 the effect is tried again when it fails, up to that many times, inside
    the one "start", waiting wait_ms between tries. Ask for that only when a failed attempt
    leaves the outside world as it was: the keeper cannot check it. The result then also says
    how many attempts were made. A process that dies during the tries leaves the request
    started, and it is not tried again.

    The whole log is checked first, every file of it, as audit does; when it does not check out
    nothing is run and nothing is written.

    "start" is saved to the file before effect runs. effect gets the request and returns the
    result, or raises to report a failure. The outcome is then saved as done or failed.
    Returns {ok, result} or {ok, reason}. A request found started, with no outcome, is not run:
    a person has to find out what happened and call resolve.

    When the outcome cannot be saved because another writer holds the lock, act keeps trying for
    outcome_wait seconds. If it still cannot be saved, act raises a KeeperError that says the
    effect ran and its outcome is not recorded, and the request stays started: resolve it."""
    return _act(path, rules, prefix, effect, at, attempts, wait_ms, outcome_wait)[0]


def _act(path: str, rules, prefix: str, effect: Callable[[dict], Any], at: Optional[str] = None,
         attempts: int = 1, wait_ms: float = 0, outcome_wait: float = 60.0) -> Tuple[dict, tuple]:
    """act, and with what it gives the newest file of the log as the save of the outcome left it,
    for a caller that goes on reading (the toolbox tells the story of the call from it): so that
    the file is not read from disk and checked once more when nothing was written in between.
    Within one act each of its two saves reads the newest file once, under the lock, and before
    them a log in several files is read once whole, to check it (7 Dec 2026: the request handed to the effect was found a second time in the log
    "start" had just been added to, which checked every stamp of that log again. It is the request
    found under the lock, now started: "start" changes nothing else of it)."""
    path = _real(path)
    # The marker says, while the effect runs, which process is carrying it out (see running). It is
    # made inside the update, before "start" is saved, so nobody can see the request started with no
    # marker. Until 29 Nov 2026 it was made after: in between, another program saw a started request
    # that no live process was running, and stuck() called a person (found by a toolbox test that
    # failed once when the machine was busy).
    taken = {}
    found: list = []
    past = _Past(path)
    still_whole = _whole_log(path, rules)

    def begin(log):
        q = _find_in(rules, log, prefix, past, at)
        found[:] = [q]
        if q["status"] == "started":
            raise KeeperError("keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it")
        if q["status"] != "allowed":
            raise KeeperError(f"keeper: that request is {q['status']}, not allowed")
        still_whole(log)
        if not taken:
            marker = _running_file(path, q["id"])
            try:
                token = _take(marker)
                if token:
                    taken[marker] = token
            except OSError:
                pass
        return _gate(lambda: gate.start(rules, log, q["id"], now(log, at)))

    try:
        try:
            update(path, begin, rules=rules)
        except KeeperError as err:
            if getattr(err, "in_place", False):
                # (8 Dec 2026) "start" is in the log and not known to be on disk: the effect must
                # not run, or a power cut could let it run a second time.
                raise _in_place(f"{err}. The effect was not run and the request stays started: resolve it") from None
            raise
        q = dict(found[0], status="started")
        return _act_started(path, rules, q, effect, at, attempts, wait_ms, outcome_wait)
    finally:
        for marker, token in taken.items():
            _release(marker, token)


def _running_file(path: str, rid: str) -> str:
    return f"{path}.running.{rid[:16]}"


def running(path: str, prefix: str, rules=None) -> Optional[bool]:
    """Whether the request is being carried out right now by a live process: True when a process on
    this machine that is still running started it, False when none is (the process that started it
    died, or nothing is running it), None when it was started on another machine and this one
    cannot tell. A request left started with running False needs a person; with True it is only
    busy. Added 29 Nov 2026: until then a call another live program was running looked exactly
    like one left by a dead program (found by the fourth outside user)."""
    path, rid = _real(path), prefix
    if rules is not None:
        rid = find(path, rules, prefix)["id"]
    marker = _running_file(path, rid)
    owner = _owner(marker)
    if owner is None:
        return False
    if owner["alive"] is False:
        try:
            os.remove(marker)  # left by a process that died
        except OSError:
            pass
        return False
    return owner["alive"]


def _record_outcome(path: str, change, outcome_wait: float, rules=None) -> tuple:
    """Save the outcome of an effect that has run. Tried again for outcome_wait seconds while
    another writer holds the lock, so that only a death leaves a request started; when it still
    fails the error says so in plain words (BUGS row 520)."""
    deadline = time.monotonic() + max(outcome_wait, 0.0)
    while True:
        try:
            return update(path, change, wait=max(0.0, min(5.0, deadline - time.monotonic())), rules=rules)
        except KeeperError as err:
            if getattr(err, "locked", False) and time.monotonic() < deadline:
                time.sleep(0.05)
                continue
            reason = str(err)
            if reason.startswith("keeper: "):
                reason = reason[len("keeper: "):]
            if getattr(err, "in_place", False):  # (8 Dec 2026) the outcome is in the log
                raise _in_place(f"keeper: the effect ran and its outcome is in the log; {reason}") from None
            raise KeeperError(f"keeper: the effect ran and its outcome is not recorded: {reason}. "
                              f"The request stays started: resolve it") from None


def _why_failed(err: BaseException) -> str:
    """What an error says, as text a record can hold: a lone surrogate is read as U+FFFD, and an
    error that cannot say anything is told by its type. (24 Dec 2026: such an error could not be
    recorded, so the effect had failed and its request stayed started, as if the process had died.)"""
    try:
        text = str(err)
    except Exception:
        text = ""
    return gate._record._valid_text.repaired(text or type(err).__name__)


def _act_started(path: str, rules, q: dict, effect, at, attempts, wait_ms, outcome_wait: float = 60.0) -> Tuple[dict, tuple]:
    tries, made = _whole_tries(attempts), 0
    while True:
        made += 1
        try:
            result = effect(q)
            if inspect.iscoroutine(result):
                # act does not wait for async work, and a coroutine handed back has not run at all.
                result.close()
                tries = made  # trying again would hand back the same
                raise KeeperError("the effect handed back async work, which act does not run; nothing was done")
            break
        except Exception as err:  # the effect's own failure is an outcome, not a crash of the keeper
            if made < tries:
                if wait_ms and wait_ms > 0:
                    time.sleep(wait_ms / 1000.0)
                continue
            reason = _why_failed(err)[:300]
            if made > 1:
                reason = f"{reason[:270]} (after {made} attempts)"
            log = _record_outcome(path, lambda log: _gate(lambda: gate.fail(rules, log, q["id"], now(log, at), reason)), outcome_wait, rules)
            return ({"ok": False, "reason": reason} if tries == 1 else {"ok": False, "reason": reason, "attempts": made}), log
    # The effect ran. If what it gave cannot be written to the log, the log still says done,
    # with a note in place of the result: "started" is kept for a process that died.
    # (6 Dec 2026: the same for a result no log may hold, a NaN or a number too large: see _unkept.
    # 24 Dec 2026: and for text that is not valid Unicode, a file name that is not UTF-8, say.)
    recorded = result
    try:
        unkept = _unkept(result)
        gate._record._hash.hash_value(result)
        if not unkept and not gate._record._valid_text.valid_value(result):
            unkept = NOT_TEXT
    except Exception:
        recorded = {"result_not_recorded": f"a {type(result).__name__} is not plain data"}
    else:
        if unkept:
            recorded = {"result_not_recorded": unkept}
    log = _record_outcome(path, lambda log: _gate(lambda: gate.done(rules, log, q["id"], now(log, at), recorded)), outcome_wait, rules)
    return ({"ok": True, "result": result} if tries == 1 else {"ok": True, "result": result, "attempts": made}), log


def resolve(path: str, rules, prefix: str, who: str, *, done: Any = None, failed: Optional[str] = None, at: Optional[str] = None) -> dict:
    """A person records how a started request ended, after checking the outside world.
    Say which by name: done=<what you found> or failed=<why>. (BUGS row 201)"""
    if (done is None) == (failed is None):
        raise KeeperError("keeper: say how it ended: done (what you found) or failed (why)")
    _keep(done)

    past, found = _Past(path), []

    def change(log):
        q = _find_in(rules, log, prefix, past, at)
        found[:] = [q["id"]]
        if q["status"] != "started":
            raise KeeperError(f"keeper: that request is {q['status']}; only a started one with no outcome is resolved")
        if q["who"] == who:
            # Until 25 Nov 2026 the program that asked could say how its own stuck request ended and move on.
            raise KeeperError("keeper: self resolve: whoever asked cannot say how it ended; someone else checks the outside world")
        if done is not None:
            return _gate(lambda: gate.done(rules, log, q["id"], now(log, at), {"resolved_by": who, "found": done}))
        return _gate(lambda: gate.fail(rules, log, q["id"], now(log, at), f"resolved by {who}: {failed}"))

    return _find_in(rules, update(path, change, rules=rules), found[0], None, at)


# ---- slips: asking from a machine that does not hold the log ----
def _slip_id(slip: dict) -> str:
    return gate._record._hash.hash_value(slip)


def submit(inbox: str, who: str, what: str, rule: str, data: Any = None, at: Optional[str] = None) -> str:
    """Write a request slip into the inbox folder and return its id. A slip is one small file named
    after its own content, so two parties writing slips never touch the same file, and the same
    slip written twice is one file. The keeper of the log takes slips in with ingest."""
    slip = {"who": who, "what": what, "rule": rule, "data": data,
            "asked_at": at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    for key in ("who", "what", "rule"):
        if not isinstance(slip[key], str) or not slip[key]:
            raise KeeperError(f"keeper: a slip needs {key}")
    _keep(data)
    try:
        sid = _slip_id(slip)
        text = _json_text(slip, indent=1, sort_keys=True) + "\n"
    except Exception:
        raise KeeperError("keeper: the data of a slip must be plain data")
    if len(text.encode("utf-8", "surrogatepass")) > MAX_SLIP_BYTES:
        raise KeeperError("keeper: " + TOO_LARGE)
    target = os.path.join(inbox, sid[:16] + ".json")
    try:
        _make_dirs(inbox)
        _write_new(target, text)  # not through a link (29 Nov 2026)
    except OSError as err:
        raise KeeperError(f"keeper: cannot write a slip into {inbox}: {err.strerror or err}")
    return sid


def _make_dirs(folder: str) -> None:
    """Make folder, and the folders above it that are missing. The folder above each folder made
    here is synced, under the rule of _sync_dir, before anything is written into the new one
    (BUGS row 652)."""
    made, at = [], folder
    while at and not os.path.lexists(at):
        made.append(at)
        above = os.path.dirname(at)
        if above == at:
            break
        at = above
    os.makedirs(folder, exist_ok=True)
    for new in reversed(made):
        _settle(f"the new folder {new}", os.path.dirname(new))


def _no_constant(name: str):
    raise ValueError(f"{name} is not JSON")


def slips(inbox: str) -> list:
    """The slips waiting in the inbox, in name order: [{id, file, slip}] or [{file, problem}].
    The three keepers refuse the same slips with the same words: see _unkept and MAX_SLIP_BYTES
    (BUGS rows 517 and 521)."""
    out = []
    if not os.path.isdir(inbox):
        return out
    for name in sorted(os.listdir(inbox)):
        path = os.path.join(inbox, name)
        if not name.endswith(".json") or name.endswith(".refused.json") or os.path.islink(path) or not os.path.isfile(path):
            continue  # a link is not read (see _write_new)
        problem, sid, slip = "not a slip", "", None
        try:
            if os.path.getsize(path) > MAX_SLIP_BYTES:
                problem = TOO_LARGE
            else:
                with open(path, encoding="utf-8") as fh:
                    slip = json.load(fh, parse_constant=_no_constant)
                if isinstance(slip, dict) and sorted(slip) == ["asked_at", "data", "rule", "what", "who"]:
                    problem = _unkept(slip["data"])
                    if problem is None:
                        sid = _slip_id(slip)
                        if sid[:16] + ".json" != name:
                            problem = "the name does not match the content: the slip was edited"
        except RecursionError:
            problem = TOO_DEEP
        except Exception:
            problem = "not a slip"
        if problem is not None:
            out.append({"file": path, "problem": problem})
        else:
            out.append({"id": sid, "file": path, "slip": slip})
    return out


def _write_new(target: str, text: str) -> None:
    """Write text to target without following what stands at its name: it goes to a new file of its
    own, renamed into place, which replaces a link instead of following it (BUGS row 460).
    When the rename fails, because a folder stands at the name, the new file is removed (row 520)."""
    tmp = f"{target}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    _settle(f"the file {target}", os.path.dirname(target))


def _remove(file: str) -> None:
    """Remove a slip's file. Another keeper working on the same inbox may have removed it already."""
    try:
        os.remove(file)
    except FileNotFoundError:
        pass


def _has_slip(log, sid: str, past: _Past) -> bool:
    """Whether the log whose newest file is `log` holds the request ingest made of this slip: a request whose data is
    {slip, asked_at, payload} and which, put back together as a slip, has this very id.
    Any other request that names a slip does not count: it could make somebody else's slip vanish
    (BUGS row 521).
    (7 Dec 2026) In a file that goes on from an older one, the carry records say which slips the
    older files took: by id for a request that is finished (`past`), and in the open request itself."""
    before = gate.carried(log)
    if before is not None:
        for row in before["open"]:
            data = row.get("data")
            if isinstance(data, dict) and data.get("slip") == sid and _slip_made(row.get("who"), row.get("what"), row.get("rule"), data) == sid:
                return True
    for link in (log[1:] if before is not None else log):
        entry = link["entry"]
        detail = entry["detail"]
        data = detail.get("data")
        if detail.get("kind") != "request" or not isinstance(data, dict) or data.get("slip") != sid:
            continue
        if _slip_made(entry["who"], entry["what"], entry["rule"], data) == sid:
            return True
    return past.took(log, sid)


def _verdict(answer: Any) -> Optional[str]:
    """What accept said: a text that is not empty is the reason to refuse the slip; False refuses
    it with no reason of its own; nothing (None) or an empty text takes it. Anything else is a
    mistake in accept. (6 Dec 2026: Python refused on "" and TypeScript took the slip on false.)"""
    if answer is None or (isinstance(answer, str) and answer == ""):
        return None
    if answer is False:
        return "refused by accept"
    if isinstance(answer, str):
        return answer
    raise KeeperError("keeper: accept gives a reason (a text) to refuse a slip, or nothing to take it")


def ingest(path: str, rules, inbox: str, accept: Optional[Callable[[dict], Optional[str]]] = None, at: Optional[str] = None) -> dict:
    """Take every slip in the inbox into the log, one request each, and remove its file.
    Only the keeper of the log calls this, so the log has one writer however many parties ask.

    The request's data is {slip, asked_at, payload}. A slip already in the log is not taken twice.
    accept(slip) may return a reason to refuse one. A refused slip is renamed <name>.refused.json
    with the reason inside. Returns {taken: [{slip, id}], refused: [{file, reason}], known: n},
    and skipped: [{file, reason}] when a slip had to be left where it is (its note could not
    be written, or it is in the log and the folder of the log could not be synced)."""
    report = {"taken": [], "refused": [], "known": 0}
    past = _Past(path)
    for item in slips(inbox):
        reason = item.get("problem")
        if reason is None and _has_slip(_newest(path), item["id"], past):  # it came round again: drop it quietly, before judging it
            # In the log is not yet safely stored: the save that put it there may have failed to sync
            # its folder. So the folder is synced after the log was read and before the slip, the
            # one other copy, goes; when that fails the slip stays (BUGS row 665).
            try:
                _sync_dir(os.path.dirname(_real(path)))
            except OSError as err:
                report.setdefault("skipped", []).append({"file": item["file"], "reason": (
                    f"the slip is in the log, but the folder of the log could not be synced ({err.strerror or err}): "
                    f"its request is not known to survive a power cut, so the slip was left in place")})
                continue
            report["known"] += 1
            _remove(item["file"])
            continue
        if reason is None and accept is not None:
            reason = _verdict(accept(item["slip"]))
        if reason is None:
            slip, sid = item["slip"], item["id"]

            took, refusal = [], []

            def change(log, slip=slip, sid=sid, took=took, refusal=refusal):
                # Asked again inside the lock: another keeper may have taken it in the meantime.
                if _has_slip(log, sid, past):
                    return log
                took.append(True)
                data = {"slip": sid, "asked_at": slip["asked_at"], "payload": slip["data"]}
                try:
                    return _gate(lambda: gate.request(rules, log, slip["who"], slip["what"], slip["rule"], now(log, at), data))
                except KeeperError as err:
                    refusal.append(str(err))  # the gate refuses this slip: that is the slip's reason
                    raise

            try:
                log = update(path, change, rules=rules)
            except KeeperError:
                # Only what the gate says of the slip refuses it. Anything else (a full disk, a lock
                # that could not be made) leaves the slip where it is and is raised (BUGS row 521).
                if not refusal:
                    raise
                reason = refusal[0]
            else:
                if not took:
                    report["known"] += 1
                else:
                    report["taken"].append({"slip": sid, "id": _chain.head(log)})
                _remove(item["file"])
                continue
        refused = item["file"][:-len(".json")] + ".refused.json"
        try:
            _write_new(refused, _json_text({"reason": reason, "slip": item.get("slip")}, indent=1, sort_keys=True) + "\n")
        except OSError as err:
            # (6 Dec 2026: a folder at the note's name stopped the whole ingest with a bare
            # IsADirectoryError, on every run, before the good slips after it were taken.)
            report.setdefault("skipped", []).append({"file": item["file"], "reason": (
                f"the note {refused} could not be written ({err.strerror or err}), so the slip was left in place; "
                f"it is refused because: {reason}")})
            continue
        except KeeperError as err:
            if not getattr(err, "in_place", False):
                raise
            # (8 Dec 2026) The note is written and not known to be on disk: the slip stays, so the
            # next ingest writes the note again.
            report.setdefault("skipped", []).append({"file": item["file"], "reason": (
                f"{str(err)[len('keeper: '):]}, so the slip was left in place; it is refused because: {reason}")})
            continue
        _remove(item["file"])
        report["refused"].append({"file": refused, "reason": reason})
    return report


# ---- keys ----
def _sweep_keys(folder: str) -> None:
    """Remove what killed keygens left in folder: files named `<key file>.new.<pid>.<8 hex>.<tag>`,
    when the tag says they were made on this host and pid namespace and that process is gone
    (the rule of _sweep). Such a file holds a secret key, or part of one. A file of a keygen that
    is still running, one made somewhere else, one named without a tag, and anything that is not
    a regular file is left alone. No file is opened or read here. The same name is used by a new
    log, so what a killed init left in this folder goes too (BUGS row 666)."""
    try:
        names = os.listdir(folder or ".")
    except OSError:
        return
    tag = _tag()
    for name in names:
        head, found, rest = name.rpartition(".new.")
        parts = rest.split(".")
        if not (found and head and len(parts) == 3 and parts[0].isascii() and parts[0].isdigit() and len(parts[0]) <= 10
                and len(parts[1]) == 8 and parts[2] == tag):
            continue
        file = os.path.join(folder, name)
        try:
            if not stat.S_ISREG(os.lstat(file).st_mode) or int(parts[0]) > 2 ** 31 - 1 or _pid_alive(int(parts[0])):
                continue
            os.remove(file)
        except OSError:
            pass


def keygen(keyfile: str) -> str:
    """Make a signing key. The secret goes into the file, readable by its owner only; the public key is returned.
    Before anything else it removes what a killed keygen left in the folder (see _sweep_keys)."""
    _sweep_keys(os.path.dirname(keyfile))
    if os.path.exists(keyfile):
        raise KeeperError(f"keeper: {keyfile} exists; a key file is never overwritten")
    secret = os.urandom(32).hex()
    # The four steps of a save (BUGS row 650): a new file of this writer's own, readable by its owner
    # only from the moment it is made, synced, then linked to the name, which fails when the name is
    # taken and so never replaces a key, then the folder synced.
    mine = _own(keyfile + ".new.")
    try:
        fd = os.open(mine, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(secret + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.link(mine, keyfile)
    finally:
        try:
            os.remove(mine)
        except OSError:
            pass
    try:
        _sync_dir(os.path.dirname(keyfile))
    except OSError as err:
        # Nobody has seen the public key yet: the key is taken back, so nothing is left half made.
        try:
            os.remove(keyfile)
        except OSError:
            pass
        raise KeeperError(f"keeper: cannot make a key at {keyfile}: its folder could not be synced "
                          f"({err.strerror or err}); the key file was removed") from None
    return _signature.public_key(secret)


def read_key(keyfile: str) -> str:
    try:
        with open(keyfile, encoding="utf-8") as fh:
            secret = fh.read().strip()
        _signature.public_key(secret)
    except (OSError, ValueError):
        raise KeeperError(f"keeper: {keyfile} does not hold a signing key")
    return secret


# ---- the command ----
def _say(text: str) -> None:
    """Print, with what the output cannot show written as an escape. (6 Dec 2026: `pending`
    stopped with a UnicodeEncodeError at the first request whose text held a lone surrogate.)"""
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
    except UnicodeError:
        text = text.encode(encoding, "backslashreplace").decode(encoding, "replace")
    print(text)


def _shown(text: str) -> str:
    """Text of a request as a terminal may show it, for a line a person decides on: control characters,
    line marks and format characters nobody can see (a mark that turns the direction of writing) come
    out as escapes, so that what was asked cannot change what the person who approves sees. The two
    joiners, which some scripts and emoji need, stay."""
    return "".join(c if c in "\u200c\u200d" or unicodedata.category(c) not in ("Cc", "Cf", "Cs", "Zl", "Zp")
                   else f"\\u{ord(c):04x}" if ord(c) < 0x10000 else f"\\U{ord(c):08x}" for c in text)


def _flag(argv, name):
    if name not in argv:
        return None
    i = argv.index(name)
    if i + 1 >= len(argv):
        raise KeeperError(f"keeper: {name} needs a value")
    value = argv[i + 1]
    del argv[i:i + 2]
    return value


def _json(text):
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError:
        return text


def _asked_by(path, rules, cmd, prefix, who):
    """The request, for a command that writes under its asker's name. Until 25 Dec 2026 --as was passed
    over here: a person who closed a request left started wrote it down as the asker's own word, with
    no trace of who had looked."""
    q = find(path, rules, prefix)
    if who and who != q["who"]:
        raise KeeperError(f"keeper: {cmd} is written under the name of the one who asked, not {who}'s; to say how a request left started ended, use resolve")
    return q


def read_rules(path) -> dict:
    """The rules in a JSON file. A name given twice in one object is refused: json.load takes the last
    one without a word, so of two rules "pay" the first could ask for two people and nobody was asked."""
    def once(pairs):
        read = {}
        for name, value in pairs:
            if name in read:
                raise KeeperError(f"keeper: cannot read rules from {path}: it gives a name twice in one object, {json.dumps(name)}, so two readers can read two rules in it")
            read[name] = value
        return read
    try:
        with open(path, encoding="utf-8") as fh:
            rules = json.load(fh, object_pairs_hook=once)
    except (OSError, ValueError):
        rules = None
    if not isinstance(rules, dict):
        raise KeeperError(f"keeper: cannot read rules from {path}")
    return rules


def main(argv) -> int:
    argv = list(argv)
    try:
        if len(argv) == 2 and argv[0] == "keygen":
            _say(f"secret key written to {argv[1]} (keep it private)\npublic key: {keygen(argv[1])}")
            return 0
        if len(argv) < 3:
            print(__doc__)
            return 2
        path, cmd, rest = argv[0], argv[2], argv[3:]
        if cmd == "init":
            limit = _flag(rest, "--limit")
            if limit is not None and not (limit.isascii() and limit.isdigit()):
                raise KeeperError("keeper: --limit needs a whole number of records")
            init(path, int(limit) if limit is not None else None)
            _say(f"empty log at {path}" + (f", a new file every {int(limit)} records" if limit and int(limit) else ""))
            return 0
        rules = read_rules(argv[1])
        who, key = _flag(rest, "--as"), _flag(rest, "--key")
        if cmd == "request":
            what, rule, data = _flag(rest, "--what"), _flag(rest, "--rule"), _json(_flag(rest, "--data"))
            if not (who and what and rule):
                raise KeeperError('keeper: request --as <who> --what "<text>" --rule <rule>')
            rid = request(path, rules, who, what, rule, data, secret=read_key(key) if key else None)
            _say(f"{rid[:12]} {find(path, rules, rid)['status']}")
        elif cmd == "submit" and len(rest) >= 1:
            what, rule, data = _flag(rest, "--what"), _flag(rest, "--rule"), _json(_flag(rest, "--data"))
            if not (who and what and rule and len(rest) == 1):
                raise KeeperError('keeper: submit <inbox folder> --as <who> --what "<text>" --rule <rule>')
            _say(f"slip {submit(rest[0], who, what, rule, data)[:16]} written to {rest[0]}")
        elif cmd == "ingest" and len(rest) == 1:
            report = ingest(path, rules, rest[0])
            for t in report["taken"]:
                _say(f"taken: slip {t['slip'][:16]} is request {t['id'][:12]}")
            for r in report["refused"]:
                _say(f"refused: {os.path.basename(r['file'])}: {r['reason']}")
            skipped = report.get("skipped", [])
            for r in skipped:  # left where it is; the next ingest tries again (row 663)
                _say(f"skipped: {os.path.basename(r['file'])}: {r['reason']}")
            _say(f"{len(report['taken'])} taken, {len(report['refused'])} refused, {report['known']} already in the log"
                 + (f", {len(skipped)} skipped and left in the inbox" if skipped else ""))
        elif cmd in ("pending", "requests"):
            rows = pending(path, rules) if cmd == "pending" else requests(path, rules)
            for q in rows:
                # `pending` is what an approver reads, so it leaves nothing out: the whole text, and the
                # data on a line of its own (until 24 Dec 2026 the text was cut at 70 characters with no
                # sign of it, and the data, where the toolbox puts the arguments of a call, was not
                # shown at all: a person approved without seeing the amount and the receiver).
                what = q["what"] if cmd == "pending" or len(q["what"]) <= 70 else f"{q['what'][:70]}... ({len(q['what'])} characters)"
                _say(_shown(f"{q['id'][:12]}  {q['status']:8}  {q['rule']}: {what}  ({q['who']}"
                            + (f", approved by {', '.join(q['approvals'])}" if q["approvals"] else "") + ")"))
                if cmd == "pending" and q["data"] is not None:
                    _say("    data: " + _shown(json.dumps(q["data"], ensure_ascii=False, sort_keys=True)))
            _say(f"{len(rows)} request(s)")
        elif cmd == "check" and len(rest) >= 1 and who:
            command = _flag(rest, "--command")
            if not command:
                raise KeeperError('keeper: check <request id> --as <who> --command "<shell command>"')
            q = check(path, rules, rest[0], who, lambda _q: run_command(command), read_key(key) if key else None)
            _say(f"{q['id'][:12]} check {'passed' if q['checked'] else 'FAILED'}, {q['status']}")
        elif cmd in ("approve", "deny") and len(rest) == 1 and who:
            q = answer(path, rules, cmd, rest[0], who, read_key(key) if key else None)
            _say(f"{q['id'][:12]} {q['status']}")
        elif cmd == "resolve" and len(rest) >= 1 and who:
            found, why = _json(_flag(rest, "--done")), _flag(rest, "--failed")
            if len(rest) != 1 or (found is None) == (why is None):
                raise KeeperError('keeper: resolve <request id> --as <who> --done "<what you found>" | --failed "<why>"')
            q = resolve(path, rules, rest[0], who, done=found, failed=why)
            _say(f"{q['id'][:12]} {q['status']}, resolved by {who}")
        elif cmd == "start" and len(rest) == 1:
            q = _asked_by(path, rules, cmd, rest[0], who)
            still_whole, past = _whole_log(_real(path), rules), _Past(path)
            update(path, lambda log: still_whole(log) or _gate(lambda: gate.start(rules, _judges(log, q["id"], past), q["id"], now(log))), rules=rules)
            _say(f"{q['id'][:12]} started")
        elif cmd == "done" and len(rest) >= 1:
            result = _flag(rest, "--result")
            q = _asked_by(path, rules, cmd, rest[0], who)
            past, with_result = _Past(path), () if result is None else (_json(result),)
            update(path, lambda log: _gate(lambda: gate.done(rules, _judges(log, q["id"], past), q["id"], now(log), *with_result)), rules=rules)
            _say(f"{q['id'][:12]} done")
        elif cmd == "fail" and len(rest) >= 1:
            reason = _flag(rest, "--reason")
            q = _asked_by(path, rules, cmd, rest[0], who)
            past = _Past(path)
            update(path, lambda log: _gate(lambda: gate.fail(rules, _judges(log, q["id"], past), q["id"], now(log), reason or "no reason given")), rules=rules)
            _say(f"{q['id'][:12]} failed")
        elif cmd == "audit":
            verdict = audit(path, rules)
            _say(f"ok: {_count(_newest(path))} record(s)" if verdict["ok"] else f"FAIL record {verdict['at']}: {verdict['reason']}")
            return 0 if verdict["ok"] else 1
        else:
            print(__doc__)
            return 2
        return 0
    except (KeeperError, ValueError) as err:
        _say(f"refused: {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
