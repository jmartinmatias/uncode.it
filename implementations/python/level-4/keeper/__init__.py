"""
keeper — Level 4 Primitive

Keeps a gate's log in a file, so that programs and people can share one gate across runs:
load and save with the head checked, one writer at a time, the clock, the signing key, and the
pattern for acting on the outside world at most once (specs/level-4/keeper/SPEC.md).

As a command:
  python3 keeper/__init__.py <log.json> <rules.json> init
  ...  request --as <who> --what "<text>" --rule <rule> [--data '<json>']
  ...  pending | requests | audit
  ...  submit <inbox folder> --as <who> --what "<text>" --rule <rule> [--data '<json>']    ask from another machine: writes a slip
  ...  ingest <inbox folder>                                                             the keeper takes the slips in
  ...  approve|deny <request id> --as <who> [--key <key file>]
  ...  check <request id> --as <who> --command "<shell command>" [--key <key file>]     runs it; exit code 0 is a pass
  ...  start <request id> | done <request id> [--result '<json>'] | fail <request id> --reason "<text>"
  python3 keeper/__init__.py keygen <key file>
"""

import datetime
import importlib.util
import inspect
import json
import os
import socket
import sys
import time
import uuid
from typing import Any, Callable, Optional, Tuple

__all__ = ["KeeperError", "init", "open_log", "load", "save", "update", "lock_owner", "clear_dead_lock", "running", "now", "request", "answer", "check", "run_command", "act", "resolve",
           "submit", "slips", "ingest",
           "requests", "pending", "find", "audit", "keygen", "read_key", "gate"]

_spec = importlib.util.spec_from_file_location(
    "uncode_level3_gate_for_keeper",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-3", "gate", "__init__.py"))
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)
_chain, _signature = gate._chain, gate._signature

OPEN = ("waiting", "allowed", "started")


class KeeperError(Exception):
    pass


# One KeeperError for every copy of this file that is loaded: the toolbox and the kept machine each
# load the keeper by path, and until 29 Nov 2026 each copy had its own KeeperError, so
# `except keeper.KeeperError` missed an error raised by another brick's copy (found by the fourth
# outside user). The same is done for the result classes (BUGS row 198).
import types as _types
_shared = sys.modules.get("uncode_keeper_classes")
if _shared is None:
    _shared = _types.ModuleType("uncode_keeper_classes")
    _shared.KeeperError = KeeperError
    sys.modules["uncode_keeper_classes"] = _shared
else:
    KeeperError = _shared.KeeperError


# ---- the file ----
def _json_text(value, **kw) -> str:
    """JSON with characters written as they are, or as \\u escapes when the value holds a lone
    surrogate (a JSON escape such as "\\ud800" gives one), which has no UTF-8 form: until 29 Nov 2026
    such a value made the write fail. Read back, it is the same value either way."""
    text = json.dumps(value, ensure_ascii=False, **kw)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        text = json.dumps(value, ensure_ascii=True, **kw)
    return text


def _write_to(file: str, log) -> None:
    with open(file, "x", encoding="utf-8") as fh:  # a new file, never through a link
        fh.write(_json_text({"log": list(log), "head": _chain.head(log)}, indent=1))
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())


def _write(path: str, log) -> None:
    # Until 29 Nov 2026 the save went through a fixed <log>.tmp, opened for writing, so a link put at that name by someone who could write to the log's folder had a file of the keeper's owner overwritten. Now a new file of this writer's own, created exclusively; one left by a writer that died is swept.
    tmp = f"{path}.tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}"
    try:
        _write_to(tmp, log)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise
    os.replace(tmp, path)  # the file is the old log or the new one, never half of each


def _create(path: str) -> bool:
    """Put an empty log at path only if nothing is there. True when this call made it.
    The log appears whole or not at all, and a log that exists is never replaced, however many
    programs start at the same moment. Until 25 Nov 2026 init checked and then wrote, through the
    file the writers use: two programs starting together crashed, and a late init could replace a
    log that already held records."""
    mine = f"{path}.new.{os.getpid()}.{uuid.uuid4().hex[:8]}"
    try:
        _write_to(mine, ())
    except OSError as err:
        raise KeeperError(f"keeper: cannot create a log at {path}: {err.strerror or err}")
    try:
        os.link(mine, path)  # fails when path exists; never replaces it
        return True
    except FileExistsError:
        return False
    except OSError as err:
        raise KeeperError(f"keeper: cannot create a log at {path}: {err.strerror or err}")
    finally:
        os.remove(mine)


def init(path: str) -> None:
    """Create an empty log. Refused when the file exists: a log is never started over."""
    if not _create(path):
        raise KeeperError(f"keeper: {path} exists; a log is never started over")


def open_log(path: str) -> bool:
    """Make sure there is a log at path: create an empty one if nothing is there, otherwise check
    that what is there is a log. Safe to call from any number of programs at once. True when this
    call created it."""
    made = _create(path)
    load(path)
    return made


def load(path: str) -> tuple:
    """Read the log and check it against its recorded head."""
    try:
        with open(path, encoding="utf-8") as fh:
            stored = json.load(fh)
        log, head = tuple(stored["log"]), stored["head"]
    except (OSError, ValueError, KeyError, TypeError):
        raise KeeperError(f"keeper: cannot read a log from {path}")
    try:
        if _chain.head(log) != head:
            raise KeeperError(f"keeper: {path}: the log was cut or its head changed")
    except (TypeError, KeyError, IndexError):
        raise KeeperError(f"keeper: {path} does not hold a log")
    return log


def save(path: str, log) -> None:
    _write(path, log)


def update(path: str, change: Callable[[tuple], tuple], wait: float = 5.0) -> tuple:
    """Load, change, save, with one writer at a time. Nothing is saved when change raises."""
    lock, deadline = path + ".lock", time.monotonic() + wait
    while True:
        try:
            if _take(lock):
                break
            raise FileExistsError
        except FileExistsError:
            owner = lock_owner(path)
            if owner is not None and owner["alive"] is False:
                raise KeeperError(f"keeper: {path} is locked by another writer, process {owner['pid']} on this machine, "
                                  f"which is no longer running; call clear_dead_lock or delete {lock}")
            if time.monotonic() >= deadline:
                raise KeeperError(f"keeper: {path} is locked by another writer; if none is running, delete {lock}")
            time.sleep(0.05)
        except OSError as err:
            # Not a lock held by someone: the folder is missing or may not be written. Waiting will not help.
            raise KeeperError(f"keeper: cannot take the lock for {path}: {err.strerror or err}")
    try:
        log = change(load(path))
        _write(path, log)
        return log
    finally:
        os.remove(lock)


def _take(file: str) -> bool:
    """Create file holding who takes it ({pid, host, at}), only if it is not there. True when this
    call made it. The owner is written to a file of this writer's own first, which is then linked
    into place: the file appears with its owner in it, or not at all. Until 29 Nov 2026 the lock was
    created empty and the owner written after, so a writer killed in between left a lock that said
    nobody, which no program could tell from a live one. A writer killed between the link and the
    removal of its own file leaves that file (`<file>.<pid>.<hex>`); clear_dead_lock removes it."""
    mine = f"{file}.{os.getpid()}.{uuid.uuid4().hex[:8]}"
    fd = os.open(mine, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        os.write(fd, json.dumps({"pid": os.getpid(), "host": socket.gethostname(), "at": _utc_now()}).encode())
    finally:
        os.close(fd)
    try:
        os.link(mine, file)  # fails when file is there; never replaces it
        return True
    except FileExistsError:
        return False
    finally:
        os.remove(mine)


def _utc_now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _zombie(pid: int) -> bool:
    """A process that has ended but whose parent has not collected it yet: it still answers a
    signal, but it runs nothing and holds nothing. Until 29 Nov 2026 such a writer's lock counted as
    held by a live one, and every other writer waited for ever (found by writers in three languages
    killed on one log). Read where the system says it (Linux /proc); elsewhere, not known: False."""
    try:
        with open(f"/proc/{pid}/stat", encoding="ascii", errors="replace") as fh:
            return fh.read().rsplit(")", 1)[1].split()[0] == "Z"
    except (OSError, IndexError):
        return False


def lock_owner(path: str) -> Optional[dict]:
    """Who holds the lock of the log at path: {pid, host, at, alive}, or None when there is no
    lock or it does not say (a lock from an older writer). alive is True or False for a process
    on this machine, None when the lock was taken on another machine."""
    return _owner(path + ".lock")


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass  # it exists; we may not signal it
    return not _zombie(pid)


def _owner(file: str) -> Optional[dict]:
    try:
        with open(file, encoding="utf-8") as fh:
            owner = json.load(fh)
        pid, host = owner["pid"], owner["host"]
        if type(pid) is not int or pid <= 0 or not isinstance(host, str):
            return None
    except (OSError, ValueError, KeyError, TypeError):
        return None
    alive: Optional[bool] = _pid_alive(pid) if host == socket.gethostname() else None
    return {"pid": pid, "host": host, "at": owner.get("at"), "alive": alive}


def clear_dead_lock(path: str) -> bool:
    """Remove the lock of the log at path, only when it says it was taken by a process on this
    machine that is no longer running. True when a lock was removed. A lock that does not say
    who took it, or was taken on another machine, or whose process is running, is left alone.
    The log itself is safe either way: a writer that died before its save changed nothing."""
    lock, clearing = path + ".lock", path + ".lock.clearing"
    _sweep(path)
    try:
        if not _take(clearing):  # one clearer at a time
            mate = _owner(clearing)
            if mate is None or mate["alive"] is not False or not _take_over(clearing):
                return False
    except OSError:
        return False
    try:
        owner = lock_owner(path)
        if owner is None or owner["alive"] is not False:
            return False
        os.remove(lock)
        return True
    except OSError:
        return False
    finally:
        try:
            os.remove(clearing)
        except OSError:
            pass


def _take_over(clearing: str) -> bool:
    """A clearer that was killed left its file: remove it and take it, once."""
    try:
        os.remove(clearing)
    except OSError:
        pass
    return _take(clearing)


def _sweep(path: str) -> None:
    """Remove what killed writers left of their own files (`<log>.lock.<pid>.<hex>`), when that
    process is gone. A live writer's own file is left alone."""
    folder, base = os.path.split(os.path.abspath(path))
    for prefix in (base + ".lock.", base + ".lock.clearing.", base + ".running.", base + ".tmp."):
        try:
            names = os.listdir(folder)
        except OSError:
            return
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
                rest = rest[1:]  # <log>.running.<id>.<pid>.<hex>: a marker's own file
            if len(rest) == 2 and rest[0].isdigit() and len(rest[1]) == 8 and not _pid_alive(int(rest[0])):
                try:
                    os.remove(os.path.join(folder, name))
                except OSError:
                    pass


def now(log, at: Optional[str] = None) -> str:
    """The time for the next record: the clock in UTC, never earlier than the last record."""
    t = at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return max(t, log[-1]["entry"]["when"]) if log else t


# ---- reading ----
def requests(path: str, rules) -> list:
    return _gate(lambda: gate.requests(rules, load(path)))


def pending(path: str, rules) -> list:
    """The requests that still need something: an approval, to be run, or a person to resolve them."""
    return [q for q in requests(path, rules) if q["status"] in OPEN]


def find(path: str, rules, prefix: str) -> dict:
    """The one request whose id starts with prefix (at least 6 characters)."""
    hits = [q for q in requests(path, rules) if isinstance(prefix, str) and len(prefix) >= 6 and q["id"].startswith(prefix)]
    if len(hits) != 1:
        raise KeeperError(f"keeper: {'no' if not hits else 'more than one'} request starts with {prefix!r} (give at least 6 characters)")
    return hits[0]


def audit(path: str, rules) -> dict:
    """{ok, at, reason}: the head, every link, every rule and every signature, checked again."""
    try:
        log = load(path)
    except KeeperError as err:
        return {"ok": False, "at": 0, "reason": str(err)}
    return gate.audit(rules, log)


def _gate(call):
    try:
        return call()
    except ValueError as err:
        raise KeeperError(str(err))


# ---- writing ----
def request(path: str, rules, who: str, what: str, rule: str, data: Any = None, at: Optional[str] = None) -> str:
    """Record a request and return its id."""
    log = update(path, lambda log: _gate(lambda: gate.request(rules, log, who, what, rule, now(log, at), data)))
    return _chain.head(log)


def answer(path: str, rules, kind: str, prefix: str, who: str, secret: Optional[str] = None, at: Optional[str] = None) -> dict:
    """Approve or deny (kind "approve" or "deny"). With a secret key the answer is signed."""
    if kind not in ("approve", "deny"):
        raise KeeperError('keeper: an answer is "approve" or "deny"')

    def change(log):
        q = _find_in(rules, log, prefix)
        when = now(log, at)
        sig = None
        if secret is not None:
            try:
                sig = _signature.sign(gate.approval_message("approval" if kind == "approve" else "denial", q["id"], who, when), secret)
            except ValueError:
                raise KeeperError("keeper: that is not a signing key")
        return _gate(lambda: (gate.approve if kind == "approve" else gate.deny)(rules, log, who, q["id"], when, sig))

    log = update(path, change)
    return _find_in(rules, log, prefix)


def run_command(command: str, cwd: Optional[str] = None, timeout: float = 60.0) -> Tuple[bool, dict]:
    """Run a check command in a shell and report (passed, evidence). It passes when it ends with
    code 0 in time. The evidence is the command, the exit code, a fingerprint of everything it
    printed and the last 400 characters of it."""
    import hashlib
    import subprocess
    try:
        r = subprocess.run(command, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        code, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        code, out = -1, f"no answer within {timeout:g} s"
    return code == 0, {"command": command, "exit": code, "output_sha256": hashlib.sha256(out.encode("utf-8")).hexdigest(),
                       "output_tail": out.strip()[-400:]}


def check(path: str, rules, prefix: str, who: str, run: Callable[[dict], Tuple[bool, Any]], secret: Optional[str] = None,
          at: Optional[str] = None) -> dict:
    """Run a request's check and record what was seen: run gets the request and returns
    (passed, evidence). With a secret key the record is signed. The check runs outside the lock."""
    q = find(path, rules, prefix)
    passed, evidence = run(q)
    passed = passed is True

    def change(log):
        when = now(log, at)
        sig = None
        if secret is not None:
            try:
                sig = _signature.sign(gate.check_message(q["id"], who, when, passed, evidence), secret)
            except ValueError:
                raise KeeperError("keeper: that is not a signing key")
        return _gate(lambda: gate.checked(rules, log, who, q["id"], when, passed, evidence, sig))

    return _find_in(rules, update(path, change), prefix)


def _find_in(rules, log, prefix: str) -> dict:
    hits = [q for q in _gate(lambda: gate.requests(rules, log)) if isinstance(prefix, str) and len(prefix) >= 6 and q["id"].startswith(prefix)]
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
        attempts: int = 1, wait_ms: float = 0) -> dict:
    """Carry out an allowed request, at most once.

    With attempts above 1 the effect is tried again when it fails, up to that many times, inside
    the one "start", waiting wait_ms between tries. Ask for that only when a failed attempt
    leaves the outside world as it was: the keeper cannot check it. The result then also says
    how many attempts were made. A process that dies during the tries leaves the request
    started, and it is not tried again.

    "start" is saved to the file before effect runs. effect gets the request and returns the
    result, or raises to report a failure. The outcome is then saved as done or failed.
    Returns {ok, result} or {ok, reason}. A request found started, with no outcome, is not run:
    a person has to find out what happened and call resolve."""
    # The marker says, while the effect runs, which process is carrying it out (see running). It is
    # made inside the update, before "start" is saved, so nobody can see the request started with no
    # marker. Until 29 Nov 2026 it was made after: in between, another program saw a started request
    # that no live process was running, and stuck() called a person (found by a toolbox test that
    # failed once when the machine was busy).
    taken = []

    def begin(log):
        q = _find_in(rules, log, prefix)
        if q["status"] == "started":
            raise KeeperError("keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it")
        if q["status"] != "allowed":
            raise KeeperError(f"keeper: that request is {q['status']}, not allowed")
        if not taken:
            marker = _running_file(path, q["id"])
            try:
                if _take(marker):
                    taken.append(marker)
            except OSError:
                pass
        return _gate(lambda: gate.start(rules, log, q["id"], now(log, at)))

    try:
        q = _find_in(rules, update(path, begin), prefix)
    except BaseException:
        for marker in taken:
            try:
                os.remove(marker)
            except OSError:
                pass
        raise
    marker = taken[0] if taken else None
    try:
        return _act_started(path, rules, q, effect, at, attempts, wait_ms)
    finally:
        if marker:
            try:
                os.remove(marker)
            except OSError:
                pass


def _running_file(path: str, rid: str) -> str:
    return f"{path}.running.{rid[:16]}"


def running(path: str, prefix: str, rules=None) -> Optional[bool]:
    """Whether the request is being carried out right now by a live process: True when a process on
    this machine that is still running started it, False when none is (the process that started it
    died, or nothing is running it), None when it was started on another machine and this one
    cannot tell. A request left started with running False needs a person; with True it is only
    busy. Added 29 Nov 2026: until then a call another live program was running looked exactly
    like one left by a dead program (found by the fourth outside user)."""
    rid = prefix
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


def _act_started(path: str, rules, q: dict, effect, at, attempts, wait_ms) -> dict:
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
            reason = (str(err) or type(err).__name__)[:300]
            if made > 1:
                reason = f"{reason[:270]} (after {made} attempts)"
            update(path, lambda log: _gate(lambda: gate.fail(rules, log, q["id"], now(log, at), reason)))
            return {"ok": False, "reason": reason} if tries == 1 else {"ok": False, "reason": reason, "attempts": made}
    # The effect ran. If what it gave cannot be written to the log, the log still says done,
    # with a note in place of the result: "started" is kept for a process that died.
    recorded = result
    try:
        gate._record._hash.hash_value(result)
    except Exception:
        recorded = {"result_not_recorded": f"a {type(result).__name__} is not plain data"}
    update(path, lambda log: _gate(lambda: gate.done(rules, log, q["id"], now(log, at), recorded)))
    return {"ok": True, "result": result} if tries == 1 else {"ok": True, "result": result, "attempts": made}


def resolve(path: str, rules, prefix: str, who: str, *, done: Any = None, failed: Optional[str] = None, at: Optional[str] = None) -> dict:
    """A person records how a started request ended, after checking the outside world.
    Say which by name: done=<what you found> or failed=<why>. Until 25 Nov 2026 the outcome could
    be given without its name, and resolve(..., "failed") then recorded the request as done."""
    if (done is None) == (failed is None):
        raise KeeperError("keeper: say how it ended: done (what you found) or failed (why)")

    def change(log):
        q = _find_in(rules, log, prefix)
        if q["status"] != "started":
            raise KeeperError(f"keeper: that request is {q['status']}; only a started one with no outcome is resolved")
        if q["who"] == who:
            # Until 25 Nov 2026 the program that asked could say how its own stuck request ended and move on.
            raise KeeperError("keeper: self resolve: whoever asked cannot say how it ended; someone else checks the outside world")
        if done is not None:
            return _gate(lambda: gate.done(rules, log, q["id"], now(log, at), {"resolved_by": who, "found": done}))
        return _gate(lambda: gate.fail(rules, log, q["id"], now(log, at), f"resolved by {who}: {failed}"))

    return _find_in(rules, update(path, change), prefix)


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
    try:
        sid = _slip_id(slip)
    except Exception:
        raise KeeperError("keeper: the data of a slip must be plain data")
    os.makedirs(inbox, exist_ok=True)
    target = os.path.join(inbox, sid[:16] + ".json")
    _write_new(target, _json_text(slip, indent=1, sort_keys=True) + "\n")  # not through a link (29 Nov 2026)
    return sid


def slips(inbox: str) -> list:
    """The slips waiting in the inbox, in name order: [{id, file, slip}] or [{file, problem}]."""
    out = []
    if not os.path.isdir(inbox):
        return out
    for name in sorted(os.listdir(inbox)):
        path = os.path.join(inbox, name)
        if not name.endswith(".json") or name.endswith(".refused.json") or os.path.islink(path) or not os.path.isfile(path):
            continue  # a link is not read (see _write_new)
        try:
            with open(path, encoding="utf-8") as fh:
                slip = json.load(fh)
            ok = isinstance(slip, dict) and sorted(slip) == ["asked_at", "data", "rule", "what", "who"]
            sid = _slip_id(slip) if ok else ""
        except Exception:
            ok, sid, slip = False, "", None
        if not ok:
            out.append({"file": path, "problem": "not a slip"})
        elif sid[:16] + ".json" != name:
            out.append({"file": path, "problem": "the name does not match the content: the slip was edited"})
        else:
            out.append({"id": sid, "file": path, "slip": slip})
    return out


def _write_new(target: str, text: str) -> None:
    """Write text to target without following what stands at its name. Until 29 Nov 2026 the refused note was written through whatever stood at its name: an inbox writer (an agent) who put a link there, to a file of the keeper's owner, had that file overwritten. Now it is written to a new file of its own and renamed into place, which replaces a link instead of following it; and a link in the inbox is not read as a slip."""
    tmp = f"{target}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.replace(tmp, target)


def _remove(file: str) -> None:
    """Remove a slip's file. Another keeper working on the same inbox may have removed it already."""
    try:
        os.remove(file)
    except FileNotFoundError:
        pass


def _has_slip(log, sid: str) -> bool:
    return any(link["entry"]["detail"].get("kind") == "request" and isinstance(link["entry"]["detail"].get("data"), dict)
               and link["entry"]["detail"]["data"].get("slip") == sid for link in log)


def ingest(path: str, rules, inbox: str, accept: Optional[Callable[[dict], Optional[str]]] = None, at: Optional[str] = None) -> dict:
    """Take every slip in the inbox into the log, one request each, and remove its file.
    Only the keeper of the log calls this, so the log has one writer however many parties ask.

    The request's data is {slip, asked_at, payload}. A slip already in the log is not taken twice.
    accept(slip) may return a reason to refuse one. A refused slip is renamed <name>.refused.json
    with the reason inside. Returns {taken: [{slip, id}], refused: [{file, reason}], known: n}."""
    report = {"taken": [], "refused": [], "known": 0}
    for item in slips(inbox):
        reason = item.get("problem")
        if reason is None and _has_slip(load(path), item["id"]):  # it came round again: drop it quietly, before judging it
            report["known"] += 1
            _remove(item["file"])
            continue
        if reason is None and accept is not None:
            reason = accept(item["slip"])
        if reason is None:
            slip, sid = item["slip"], item["id"]

            took = []

            def change(log, slip=slip, sid=sid, took=took):
                # Asked again inside the lock: another keeper may have taken it in the meantime.
                if _has_slip(log, sid):
                    return None
                took.append(True)
                data = {"slip": sid, "asked_at": slip["asked_at"], "payload": slip["data"]}
                return _gate(lambda: gate.request(rules, log, slip["who"], slip["what"], slip["rule"], now(log, at), data))

            try:
                log = update(path, lambda log: change(log) or log)
                if not took:
                    report["known"] += 1
                else:
                    report["taken"].append({"slip": sid, "id": _chain.head(log)})
                _remove(item["file"])
                continue
            except KeeperError as err:
                if "locked by another writer" in str(err) or "cannot read a log" in str(err) or "was cut" in str(err):
                    raise
                reason = str(err)
        refused = item["file"][:-len(".json")] + ".refused.json"
        _write_new(refused, _json_text({"reason": reason, "slip": item.get("slip")}, indent=1, sort_keys=True) + "\n")
        _remove(item["file"])
        report["refused"].append({"file": refused, "reason": reason})
    return report


# ---- keys ----
def keygen(keyfile: str) -> str:
    """Make a signing key. The secret goes into the file, readable by its owner only; the public key is returned."""
    if os.path.exists(keyfile):
        raise KeeperError(f"keeper: {keyfile} exists; a key file is never overwritten")
    secret = os.urandom(32).hex()
    fd = os.open(keyfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(secret + "\n")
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


def main(argv) -> int:
    argv = list(argv)
    try:
        if len(argv) == 2 and argv[0] == "keygen":
            print(f"secret key written to {argv[1]} (keep it private)\npublic key: {keygen(argv[1])}")
            return 0
        if len(argv) < 3:
            print(__doc__)
            return 2
        path, cmd, rest = argv[0], argv[2], argv[3:]
        if cmd == "init":
            init(path)
            print(f"empty log at {path}")
            return 0
        try:
            with open(argv[1], encoding="utf-8") as fh:
                rules = json.load(fh)
        except (OSError, ValueError):
            raise KeeperError(f"keeper: cannot read rules from {argv[1]}")
        who, key = _flag(rest, "--as"), _flag(rest, "--key")
        if cmd == "request":
            what, rule, data = _flag(rest, "--what"), _flag(rest, "--rule"), _json(_flag(rest, "--data"))
            if not (who and what and rule):
                raise KeeperError('keeper: request --as <who> --what "<text>" --rule <rule>')
            rid = request(path, rules, who, what, rule, data)
            print(f"{rid[:12]} {find(path, rules, rid)['status']}")
        elif cmd == "submit" and len(rest) >= 1:
            what, rule, data = _flag(rest, "--what"), _flag(rest, "--rule"), _json(_flag(rest, "--data"))
            if not (who and what and rule and len(rest) == 1):
                raise KeeperError('keeper: submit <inbox folder> --as <who> --what "<text>" --rule <rule>')
            print(f"slip {submit(rest[0], who, what, rule, data)[:16]} written to {rest[0]}")
        elif cmd == "ingest" and len(rest) == 1:
            report = ingest(path, rules, rest[0])
            for t in report["taken"]:
                print(f"taken: slip {t['slip'][:16]} is request {t['id'][:12]}")
            for r in report["refused"]:
                print(f"refused: {os.path.basename(r['file'])}: {r['reason']}")
            print(f"{len(report['taken'])} taken, {len(report['refused'])} refused, {report['known']} already in the log")
        elif cmd in ("pending", "requests"):
            rows = pending(path, rules) if cmd == "pending" else requests(path, rules)
            for q in rows:
                print(f"{q['id'][:12]}  {q['status']:8}  {q['rule']}: {q['what'][:70]}  ({q['who']}"
                      + (f", approved by {', '.join(q['approvals'])}" if q["approvals"] else "") + ")")
            print(f"{len(rows)} request(s)")
        elif cmd == "check" and len(rest) >= 1 and who:
            command = _flag(rest, "--command")
            if not command:
                raise KeeperError('keeper: check <request id> --as <who> --command "<shell command>"')
            q = check(path, rules, rest[0], who, lambda _q: run_command(command), read_key(key) if key else None)
            print(f"{q['id'][:12]} check {'passed' if q['checked'] else 'FAILED'}, {q['status']}")
        elif cmd in ("approve", "deny") and len(rest) == 1 and who:
            q = answer(path, rules, cmd, rest[0], who, read_key(key) if key else None)
            print(f"{q['id'][:12]} {q['status']}")
        elif cmd == "start" and len(rest) == 1:
            q = find(path, rules, rest[0])
            update(path, lambda log: _gate(lambda: gate.start(rules, log, q["id"], now(log))))
            print(f"{q['id'][:12]} started")
        elif cmd == "done" and len(rest) >= 1:
            result = _flag(rest, "--result")
            q = find(path, rules, rest[0])
            update(path, lambda log: _gate(lambda: gate.done(rules, log, q["id"], now(log), _json(result)) if result is not None
                                           else gate.done(rules, log, q["id"], now(log))))
            print(f"{q['id'][:12]} done")
        elif cmd == "fail" and len(rest) >= 1:
            reason = _flag(rest, "--reason")
            q = find(path, rules, rest[0])
            update(path, lambda log: _gate(lambda: gate.fail(rules, log, q["id"], now(log), reason or "no reason given")))
            print(f"{q['id'][:12]} failed")
        elif cmd == "audit":
            verdict = audit(path, rules)
            print(f"ok: {len(load(path))} record(s)" if verdict["ok"] else f"FAIL record {verdict['at']}: {verdict['reason']}")
            return 0 if verdict["ok"] else 1
        else:
            print(__doc__)
            return 2
        return 0
    except (KeeperError, ValueError) as err:
        print(f"refused: {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
