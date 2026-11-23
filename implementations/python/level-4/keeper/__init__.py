"""
keeper — Level 4 Primitive

Keeps a gate's log in a file, so that programs and people can share one gate across runs:
load and save with the head checked, one writer at a time, the clock, the signing key, and the
pattern for acting on the outside world at most once (specs/level-4/keeper/SPEC.md).

As a command:
  python3 keeper/__init__.py <log.json> <rules.json> init
  ...  request --as <who> --what "<text>" --rule <rule> [--data '<json>']
  ...  pending | requests | audit
  ...  approve|deny <request id> --as <who> [--key <key file>]
  ...  check <request id> --as <who> --command "<shell command>" [--key <key file>]     runs it; exit code 0 is a pass
  ...  start <request id> | done <request id> [--result '<json>'] | fail <request id> --reason "<text>"
  python3 keeper/__init__.py keygen <key file>
"""

import datetime
import importlib.util
import json
import os
import sys
import time
from typing import Any, Callable, Optional, Tuple

__all__ = ["KeeperError", "init", "load", "save", "update", "now", "request", "answer", "check", "run_command", "act", "resolve",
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


# ---- the file ----
def _write(path: str, log) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump({"log": list(log), "head": _chain.head(log)}, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)  # the file is the old log or the new one, never half of each


def init(path: str) -> None:
    """Create an empty log. Refused when the file exists: a log is never started over."""
    if os.path.exists(path):
        raise KeeperError(f"keeper: {path} exists; a log is never started over")
    _write(path, ())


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
            fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            os.close(fd)
            break
        except FileExistsError:
            if time.monotonic() >= deadline:
                raise KeeperError(f"keeper: {path} is locked by another writer; if none is running, delete {lock}")
            time.sleep(0.05)
    try:
        log = change(load(path))
        _write(path, log)
        return log
    finally:
        os.remove(lock)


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


def act(path: str, rules, prefix: str, effect: Callable[[dict], Any], at: Optional[str] = None) -> dict:
    """Carry out an allowed request, at most once.

    "start" is saved to the file before effect runs. effect gets the request and returns the
    result, or raises to report a failure. The outcome is then saved as done or failed.
    Returns {ok, result} or {ok, reason}. A request found started, with no outcome, is not run:
    a person has to find out what happened and call resolve."""
    def begin(log):
        q = _find_in(rules, log, prefix)
        if q["status"] == "started":
            raise KeeperError("keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it")
        if q["status"] != "allowed":
            raise KeeperError(f"keeper: that request is {q['status']}, not allowed")
        return _gate(lambda: gate.start(rules, log, q["id"], now(log, at)))

    q = _find_in(rules, update(path, begin), prefix)
    try:
        result = effect(q)
    except Exception as err:  # the effect's own failure is an outcome, not a crash of the keeper
        reason = (str(err) or type(err).__name__)[:300]
        update(path, lambda log: _gate(lambda: gate.fail(rules, log, q["id"], now(log, at), reason)))
        return {"ok": False, "reason": reason}
    update(path, lambda log: _gate(lambda: gate.done(rules, log, q["id"], now(log, at), result)))
    return {"ok": True, "result": result}


def resolve(path: str, rules, prefix: str, who: str, done: Any = None, failed: Optional[str] = None, at: Optional[str] = None) -> dict:
    """A person records how a started request ended, after checking the outside world."""
    if (done is None) == (failed is None):
        raise KeeperError("keeper: say how it ended: done (what you found) or failed (why)")

    def change(log):
        q = _find_in(rules, log, prefix)
        if q["status"] != "started":
            raise KeeperError(f"keeper: that request is {q['status']}; only a started one with no outcome is resolved")
        if done is not None:
            return _gate(lambda: gate.done(rules, log, q["id"], now(log, at), {"resolved_by": who, "found": done}))
        return _gate(lambda: gate.fail(rules, log, q["id"], now(log, at), f"resolved by {who}: {failed}"))

    return _find_in(rules, update(path, change), prefix)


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
