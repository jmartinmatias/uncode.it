#!/usr/bin/env python3
"""The broker: a program that holds an agent's tools, their passwords and the log, so that the agent
can only ask. Read broker/README.md first. install.sh puts it in its place, and `uncode` is the
command for every day. This file run by itself is the same broker for a setup of your own making; it
does not judge the Python that runs it, which `uncode check` does.

  broker.py check   SETUP                              say what is unsafe about a setup, and run nothing
  broker.py serve   SETUP                              hold the tools and answer, as a user of its own
  broker.py accept-log SETUP                           go on with a log that is older than what the broker has started

For a person, from their own user:
  broker.py pending SOCKET                             what waits for an answer
  broker.py approve SOCKET ID --key FILE               sign a yes      (deny: a no)
  broker.py resolve SOCKET ID --done TEXT | --failed TEXT   say how a call ended that was left started
  broker.py copy    SOCKET FOLDER                      the log and the rules, for verify/verify.sh

Who is calling is never read from a message: the kernel says which user is at the other end of the
socket. It runs on Linux and macOS.
"""
import collections
import contextlib
import errno
import fcntl
import hashlib
import importlib.util
import json
import os
import pwd
import re
import socket
import stat
import struct
import sys
import threading
import time
import traceback
import unicodedata

HERE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(HERE)
BRICKS = os.path.join(ROOT, "implementations", "python")
MAX_BYTES = 64 * 1024     # the longest message taken
MAX_WAIT = 10.0           # seconds for a message to arrive
MAX_AT_ONCE = 8           # connections of one user at a time
MAX_A_MINUTE = 120        # messages of one agent in a minute
MAX_OPEN = 50             # requests of one agent that wait for a person
SHORT = (errno.EMFILE, errno.ENFILE, errno.ENOBUFS, errno.ENOMEM, errno.ECONNABORTED)  # accept fails with these and may work again
LOG_LIMIT = 1000          # records in one file of the log
NOT_BEGUN = "the broker could not write down that it starts this, so the tool did not run"
UNSEEN = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u2800\u3164\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]")  # printable, says Python, and yet they show nothing
RAN_BEFORE = "this call ran before an older log was put back, and what came of it is not in the log, so it is not run again: a person has to look"


def brick(level, name):
    spec = importlib.util.spec_from_file_location("broker_" + name, os.path.join(BRICKS, f"level-{level}", name, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


box = brick(5, "toolbox")
keeper, gate, chain, signature = box.keeper, box.keeper.gate, box.keeper._chain, box.keeper._signature
# Every step of the gate checks every signature in the file of the log again: with 240 signed yeses in
# the file one payment took 9 seconds, and calls made at the same moment were refused because the log
# was locked. The keeper keeps the answer of each check since 25 Dec 2026, so the broker does not have to.


class Refused(Exception):
    """The caller is told why."""


class LineStays(OSError):
    """A line could neither be saved nor be cut off again. It counts, though its tool did not begin."""


class DoesNotRun(BaseException):
    """The start of a call is in the log, and its tool may not begin: the call began before, or a
    copy of the log was put back meanwhile. No Exception, so that the keeper does not write it down
    as the end of the call: a call that is started stays so."""


# ---- the setup ----
def load_setup(path, **usual):
    """The setup is a Python file of the broker's own user: it holds the tools, and so their
    passwords. Reading it runs it, and what it imports from beside this file, so whether others
    could have written any of that is asked first. usual: what holds for a name the setup leaves out."""
    for what, where in (("the setup", path), ("the code of the broker", HERE), ("the code of the bricks", BRICKS)):
        why = open_to_others(where) or where != path and next(filter(None, map(open_to_others, inside(where))), "")
        if why:
            raise Refused(f"{what} is not safe to {'read' if where == path else 'run'}: {why}")
    if HERE not in sys.path:
        sys.path.insert(0, HERE)  # a setup may say `from ready import api`
    spec = importlib.util.spec_from_file_location("broker_setup", path)
    s = importlib.util.module_from_spec(spec)
    vars(s).update(usual)
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(s)
    except (Exception, SystemExit) as err:
        line = err.lineno if isinstance(err, SyntaxError) else next((f.lineno for f in reversed(traceback.extract_tb(err.__traceback__)) if f.filename == path), "?")
        raise Refused(f"the setup stops at its line {line}: {type(err).__name__}: {err}") from None
    s.FILE = os.path.realpath(path)
    missing = [n for n in ("SOCKET", "LOG", "AGENTS", "PEOPLE", "RULES", "TOOLS") if not hasattr(s, n)]
    if missing:
        raise Refused(f"the setup does not say {', '.join(missing)}")
    hide = getattr(s, "HIDE", [])
    s.HIDE = sorted((t for t in hide if t), key=lambda t: len(str(t)), reverse=True) if isinstance(hide, (list, tuple, set)) else hide
    odd = [n for n in ("AGENTS", "PEOPLE", "RULES", "TOOLS") if not isinstance(getattr(s, n), dict)]
    if odd:
        raise Refused(f"{', '.join(odd)} in the setup must be written with names in braces: {{name: what it stands for}}")
    for name in ("AGENTS", "PEOPLE"):
        setattr(s, name, {uid_of(u): who for u, who in getattr(s, name).items()})
    return s


def uid_of(user):
    try:
        return user if type(user) is int else pwd.getpwnam(user).pw_uid
    except (KeyError, TypeError):
        raise Refused(f"the setup names the user {user!r}, whom this system does not have") from None


def is_key(text):
    """Whether text is a public key that a signature can be checked with: 64 small hex characters, as keygen prints them."""
    raw = signature._unhex(text, 32)
    return raw is not None and not signature.small_order(raw) and signature._decompress(raw) is not None


def way(path):
    """Every folder, link and file passed on the way to path, as it is written: a link is one of
    them, and so is all that leads to where it points."""
    left, at, links = os.path.join(os.getcwd(), path).split("/")[::-1], "/", 0
    yield at
    while left:
        name = left.pop()
        if name == "..":
            at = os.path.dirname(at)
        elif name not in ("", "."):
            here = os.path.join(at, name)
            yield here
            if not os.path.islink(here):
                at = here
                continue
            links += 1
            if links > 40:
                raise Refused(f"{path} goes through more than 40 links")
            to = os.readlink(here)
            at = "/" if to.startswith("/") else at
            left += to.split("/")[::-1]


def inside(folder):
    """Everything in a folder and in the folders in it, through links too, each folder once."""
    left, seen = [folder], set()
    while left:
        here = left.pop()
        if os.path.realpath(here) not in seen:
            seen.add(os.path.realpath(here))
            try:
                names = sorted(os.listdir(here))
            except PermissionError:
                continue  # closed to this user, such as a cache that root made for itself; the folder was judged
            for name in names:
                yield os.path.join(here, name)
                if os.path.isdir(os.path.join(here, name)):
                    left.append(os.path.join(here, name))


def open_to_others(path):
    """Why someone other than root or this user could change what is at path, or ''. Every folder
    and every link on the way counts: whoever may rename a folder, or point a link somewhere else,
    may put another thing in its place. The path is used as it is written, so it is judged as it is written."""
    for p in way(path):
        if not os.path.lexists(p):
            return f"{p} is missing"
        st = os.lstat(p)
        if st.st_uid not in (0, os.getuid()):
            return f"{p} belongs to user {st.st_uid}"
        if st.st_mode & 0o022 and not stat.S_ISLNK(st.st_mode) and not (stat.S_ISDIR(st.st_mode) and st.st_mode & stat.S_ISVTX and p != os.path.realpath(path)):
            return f"others may write to {p}"
    return ""


# ---- the broker's own record of what it has started ----
# An older copy of the log, put back from a backup, is whole: nothing in it shows that a call ran
# after it was made, and that call would run again. So before a tool runs, one line goes to a file
# of the broker's own: whose call it is, and the head of the log at that moment. It does two things.
# A key that is in the record never begins again, whatever the log says (but for a tool that is
# declared repeatable). And a log that does not have the last head written here is older, or another
# one: every record is sealed over the one before it, so one that has it has every start before it.
def started_file(s):
    return getattr(s, "STARTED", None) or s.LOG + ".started"


def whole_lines(path, at=0):
    """The record from there on. A last line without its end was cut short by a crash, and its tool had not begun."""
    with open(path, "rb") as fh:
        fh.seek(at)
        raw = fh.read()
    return raw[:raw.rfind(b"\n") + 1]


def rows_of(path, raw):
    rows = []
    for n, line in enumerate(raw.split(b"\n")[:-1], 1):
        try:
            rows.append(json.loads(line))
            rows[-1]["head"].lower(), rows[-1].get("had")
        except (ValueError, TypeError, KeyError, AttributeError):
            raise Refused(f"the broker's own record {path} is damaged at line {n}: look at who could write it, move it away and then use accept-log") from None
    return rows


def read_started(path):
    """The lines of the record, none when there is no file. A broker writes the first line before it takes a call."""
    return rows_of(path, whole_lines(path)) if os.path.lexists(path) else []


def last_line(fh):
    """The head in the last whole line of the record ('' when there is none), and where that line ends."""
    size, back = fh.seek(0, os.SEEK_END), 4096
    while True:
        fh.seek(max(0, size - back))
        lines = fh.read(min(back, size)).split(b"\n")
        if len(lines) > 2 or back >= size:
            return (json.loads(lines[-2])["head"] if len(lines) > 1 else ""), size - len(lines[-1])
        back *= 16


@contextlib.contextmanager
def locked(path, new=False):
    """The record, open for one writer at a time. Every decision that outlasts the moment is made
    in here: read, decide and write, and then give the lock back. A line whose save fails is cut off
    again before that, so what was read outside may be gone. The lock is given back by name: a tool
    that forks hands its child this open file, and the lock would last as long as the child."""
    with open(os.open(path, os.O_RDWR | (os.O_CREAT if new else 0), 0o600), "r+b", buffering=0) as fh:
        until = time.monotonic() + MAX_WAIT
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > until:
                    raise Refused(f"another broker has held the broker's own record {path} for {MAX_WAIT:.0f} seconds: try again") from None
                time.sleep(0.01)
        try:
            if new:
                keeper._sync_dir(os.path.dirname(os.path.realpath(path)))
            yield fh
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def add_line(fh, row):
    """One line more in the record, which the caller holds locked: on disk before this returns, or not there."""
    line, end = json.dumps(row).encode() + b"\n", last_line(fh)[1]
    fh.seek(end)
    fh.truncate()
    try:
        if fh.write(line) != len(line):
            raise OSError(errno.ENOSPC, "the line was not written whole")
        os.fsync(fh.fileno())
        if hasattr(fcntl, "F_FULLFSYNC"):
            # On a Mac fsync leaves the bytes in the memory of the disk itself, where a power cut takes
            # them. This empties it, and so what was synced before, such as the start in the log, is safe too.
            fcntl.fcntl(fh, fcntl.F_FULLFSYNC)
    except OSError as err:
        try:
            fh.truncate(end)  # the tool will not run, so its key may not stay
        except OSError:
            raise LineStays(err.errno, err.strerror) from None
        raise


def holds(path, log, head):
    """Whether the log, whose newest file is given, has the record with this seal: read from the newest file back."""
    while head and head != chain.head(()) and all(link["seal"] != head for link in log):
        before = gate.carried(log)
        if before is None:
            return False
        log = keeper._older_file(keeper._real(path), before["file"], before["from"])
    return True


def calls_in(path, noted):
    """The calls in a log, by asker and key, each as [who, key, tool, when]: those that began, and
    those of them that a tool ended, and not a person's word or a tool that could not begin. Read
    from the records as they are, and not judged: a rule that only an older file used may be gone.
    The carry records name every call that ended in an older file, and the file. That one is read
    only for calls that `noted` lacks."""
    asked, began, ended = {}, {}, {}

    def read(log):
        for row in (gate.carried(log) or {"open": ()})["open"]:
            if isinstance(row["data"], dict) and isinstance(row["data"].get("key"), str):
                asked[row["id"]] = [row["who"], row["data"]["key"], row["data"].get("tool")]
                if row["status"] == "started":
                    began[row["who"], row["data"]["key"]] = [*asked[row["id"]], row["when"]]
        for link in log:
            entry, detail = link["entry"], link["entry"].get("detail") or {}
            kind, data, ref = detail.get("kind"), detail.get("data"), detail.get("ref")
            if kind == "request" and isinstance(data, dict) and isinstance(data.get("key"), str):
                asked[link["seal"]] = [entry["who"], data["key"], data.get("tool")]
            elif ref in asked and kind in ("start", "done", "failure"):
                of, call = tuple(asked[ref][:2]), [*asked[ref], entry["when"]]
                by_person = kind == "done" and isinstance(detail.get("result"), dict) and set(detail["result"]) == {"resolved_by", "found"}
                if kind == "start":
                    began[of] = call
                elif not by_person and not (kind == "failure" and str(detail.get("reason")).startswith(("resolved by ", box.LEFT_STARTED, NOT_BEGUN))):
                    ended[of] = call
                    began.setdefault(of, call)  # a copy put back while the tool worked has its end and not its start

    log, unknown = keeper.load(path, rolled=True) if os.path.lexists(path) else (), set()
    before = gate.carried(log)
    if before:
        past = keeper._Past(path)
        for who, key, _, how, n in past.with_keys(log):
            if how in ("done", "failed"):
                began[who, key] = [who, key, "a tool", "in an older file"]
                if (who, key) not in noted:
                    unknown.add(n)
        for n in sorted(unknown):
            read(past.older_file(log, n))
    read(log)
    return began, ended


def noted_calls(rows):
    """Every call in the record, by asker and key, as calls_in gives them."""
    return {(c[0], c[1]): c for r in rows for c in r.get("had", []) + ([[r["who"], r["key"], r["tool"], r["when"]]] if "key" in r else [])}


def mark(who, key):
    """What the broker remembers of a call: an agent can make its keys long."""
    return hashlib.sha256(json.dumps([who, key]).encode()).digest()


def named(calls):
    """The last ten of these calls for the screen. The agent chose the keys, so they are cut and spelled out."""
    return "; ".join(f"{tool} for {who}, key {str(key)[:60]!r}, {when}" for who, key, tool, when in calls[-10:]) + (f"; and {len(calls) - 10} before these" if len(calls) > 10 else "")


def older(s):
    """Why the log cannot be the one this broker worked with last, or ''. A broker may run meanwhile:
    it writes a start to the log, then to the record, and then the outcome to the log. So the record
    is read before the log to look for its last head, and after it to look for the calls that ended."""
    rows, there = read_started(started_file(s)), os.path.lexists(s.LOG)
    has = holds(s.LOG, keeper.load(s.LOG, rolled=True) if there else (), rows[-1]["head"]) if rows else True
    began, ended = calls_in(s.LOG, noted_calls(rows))
    rows = read_started(started_file(s)) if rows else []
    noted = noted_calls(rows)
    if not has:
        lost = [c for of, c in noted.items() if of not in began]
        return (f"the log is {'older than what this broker has started, as when a backup is put back' if there else 'gone'}. "
                + (f"Calls that ran and are not in it ({len(lost)}): {named(lost)}. " if lost else "")
                + "Put the newest log back; if there is none, use accept-log")
    unknown = [c for of, c in (ended if rows else began).items() if of not in noted]
    return (f"the broker's own record, {started_file(s)}, does not have calls that ran and are in the log ({len(unknown)}): {named(unknown)}. So it is gone or not of this log, "
            f"and nobody can tell whether this log is the newest. Compare its head, {chain.head(keeper.load(s.LOG, rolled=True))}, with the last one that copy gave you; "
            f"if it is the newest, use accept-log") if unknown else ""


def in_the_way(s, again=True):
    """Why the log could not go on in a new file later, or '': it takes the next numbers, and files
    with such numbers are there already, as when only the newest file was lost or a backup was
    copied over the others. A number far from the next one, such as a date, is no concern of the log."""
    real = keeper._real(s.LOG)
    folder, name = os.path.split(real)
    files = set(os.listdir(folder or "."))  # before the log is read: it may go on in a new file meanwhile
    log = keeper.load(s.LOG, rolled=True) if os.path.lexists(s.LOG) else ()
    own = (gate.carried(log) or {"file": 0})["file"]
    ahead = [n for n in range(own + 1, own + 1001) if f"{name}.{n}" in files]

    def part(n):
        try:
            return keeper.load(f"{real}.{n}", rolled=True) if n in ahead else ()
        except keeper.KeeperError:
            return ()
    newest, last = part(own + 1), own + 1
    if newest and newest[:len(log)] == log:  # it has the whole log: how far do the files go on from there?
        while (gate.carried(part(last + 1)) or {"from": ""})["from"] == chain.head(newest):
            newest, last = part(last + 1), last + 1
        if last > own + 1 or len(newest) > len(log):
            return in_the_way(s, False) if again else (f"the newest file of the log was lost, or an older one was put in its place: "
                                                       f"{name}.{last} is newer than {name}. Let it take that place")
    if newest and newest == log[:len(newest)]:
        ahead.remove(own + 1)  # left by a roll-over that was stopped half way, and the keeper goes on from it
    if not ahead:
        return ""
    names, top = ", ".join(f"{name}.{n}" for n in ahead), max((n for n in ahead if (gate.carried(part(n)) or {"file": 0})["file"] == n - 1), default=0)
    if top and not newest:  # the file between was moved away or cannot be read
        return in_the_way(s, False) if again else (f"files stand where the log would go on later: {names}. Without {name}.{own + 1} nobody can tell whether they are of this log. "
                                                   f"If they are, {name}.{top} is newer than {name}: let it take that place. If not, move them away")
    return in_the_way(s, False) if again else f"the log would go on later where files stand that are not of it: move away {names}"


def accept_log(s):
    """A person says that the broker goes on with this log. The calls it does not have stay in the
    record, so the same key never runs them again. Those it has and the record does not are written
    down too, so that they can be missed later: one line, written last, so that nothing is accepted
    when anything fails before."""
    keeper.open_log(s.LOG, getattr(s, "LIMIT", LOG_LIMIT))
    with locked(started_file(s), new=True) as fh:
        noted = noted_calls(read_started(started_file(s)))
        began = calls_in(s.LOG, noted)[0]
        # A call that runs now can go neither way: not written down, it could be missed later; written
        # down, its own broker would take it for one that began before.
        for q in keeper.pending(s.LOG, s.RULES):  # after that look, so that none begins in between
            key = q["data"].get("key") if isinstance(q["data"], dict) else None
            if q["status"] == "started" and isinstance(key, str) and (q["who"], key) not in noted and keeper.running(s.LOG, q["id"]) is True:
                raise Refused(f"another broker is at work on this log now, on key {key[:60]!r} of {q['who']}. When that call has ended, or now if it cannot wait, stop every broker of this log. Then try again")
        row = {"head": chain.head(keeper.load(s.LOG, rolled=True)), "when": keeper.now(()), "had": [c for of, c in began.items() if of not in noted]}
        add_line(fh, row)
    return row["head"], [c for of, c in noted.items() if of not in began]


def problems(s, accepting=False):
    """Everything about a setup that would let an agent past the broker. serve starts only on an
    empty list. A log that is older than the broker's own record is one of them, unless it is being accepted."""
    bad, me = [], os.getuid()
    if me in s.AGENTS:
        bad.append(f"the broker runs as the agent's own user ({me}): that agent can read everything the broker holds")
    if 0 in s.AGENTS:
        bad.append("an agent that runs as root can read everything the broker holds")
    for uid in set(s.AGENTS) & set(s.PEOPLE):
        bad.append(f"user {uid} is both an agent and a person: the agent could answer for the person")
    for who in set(s.AGENTS.values()) & set(s.PEOPLE.values()):
        bad.append(f"{who!r} is the name of an agent and of a person")
    if not s.AGENTS:
        bad.append("no agent may call: AGENTS is empty")
    for what, path in (("the setup", s.FILE), ("the folder of the log", os.path.dirname(s.LOG) or "."), ("the log", s.LOG),
                       ("the folder of the broker's own record", os.path.dirname(started_file(s)) or "."), ("the broker's own record", started_file(s)),
                       ("the folder of the socket", os.path.dirname(s.SOCKET) or ".")):
        if not os.path.exists(path):
            if path not in (s.LOG, started_file(s)) or os.path.islink(path):  # these two are made when they are not there yet
                bad.append(f"{what} is missing: {path}")
            continue
        why = open_to_others(path)
        if why:
            bad.append(f"{what} is not safe: {why}")
    if os.path.realpath(started_file(s)) == os.path.realpath(s.LOG):
        bad.append("STARTED, the broker's own record, is the log itself: give it a file of its own")
    folders = {os.path.dirname(os.path.realpath(started_file(s))): "the folder of the broker's own record", os.path.dirname(os.path.realpath(s.LOG)): "the folder of the log"}
    for path, what in {s.FILE: "the setup", **folders}.items():
        if os.path.exists(path) and os.stat(path).st_mode & 0o077:
            bad.append(f"others may read {what}: chmod go= {path}")
    if not isinstance(s.HIDE, list) or any(not isinstance(t, str) for t in s.HIDE):
        bad.append("HIDE must be a list of texts, [PASSWORD] and not PASSWORD: a password that is not a text cannot be taken out of a result")
    logs = sorted({r["log"] for r in s.RULES.values() if gate._log_name(r)})
    if len(logs) > 1:
        bad.append(f"the rules name more than one log, {', '.join(map(repr, logs))}: every call under them would be refused")
    for name, tool in s.TOOLS.items():
        if not isinstance(name, str) or not re.fullmatch("[A-Za-z0-9_-]{1,64}", name):
            bad.append(f"the tool {name!r} needs a name of letters a to z, digits, _ and -, at most 64: agents take no other")
        odd = sorted(set(tool) - {"fn", "fits", "rule", "about", "args", "attempts", "wait_ms", "repeatable", "only_if"})
        if odd or not callable(tool.get("fn")):
            bad.append(f"tool {name!r} has something the broker does not know: {odd}" if odd else f"tool {name!r} has no function as its fn")
        rule = s.RULES.get(tool.get("rule"))
        if rule is None:
            bad.append(f"tool {name!r} names the rule {tool.get('rule')!r}, which RULES does not have")
            continue
        if not isinstance(rule, dict) or set(rule) - {"approval", "approvers", "keys", "needs", "stamped", "log"}:
            odd = sorted(set(rule) - {"approval", "approvers", "keys", "needs", "stamped", "log"}) if isinstance(rule, dict) else rule
            bad.append(f"rule {tool['rule']!r} has something the broker does not know, a slip of the pen or a check, which cannot be handed to it yet: {odd}")
            continue
        approvers, keys = rule.get("approvers", []), rule.get("keys", {})
        if type(rule.get("approval")) is not bool or not isinstance(approvers, list) or not isinstance(keys, dict):
            bad.append(f"rule {tool['rule']!r} must say approval: True or approval: False, with approvers in a list and keys by name")
            continue
        if type(rule.get("stamped", False)) is not bool:
            bad.append(f"rule {tool['rule']!r} must say stamped: True or stamped: False")
        if rule.get("log") is not None and (gate._log_name(rule) is None or rule.get("stamped") is not True):
            bad.append(f"rule {tool['rule']!r} names its log, so it must say stamped: True, and the name must be a text: every call under it would be refused")
        if not rule["approval"]:
            if approvers or keys or "needs" in rule:
                bad.append(f"rule {tool['rule']!r} says that no approval is needed and yet names approvers: the call would run at once")
            continue
        wrong = [who for who, key in keys.items() if not is_key(key)]
        if wrong:
            bad.append(f"rule {tool['rule']!r} has no key that keygen could have printed for {', '.join(map(repr, wrong))}: no yes of theirs would be taken")
            continue
        needs = rule.get("needs", 1)
        if approvers and (type(needs) is not int or not 1 <= needs <= len(set(approvers))):
            # the gate reads a `needs` that is no number, such as "2", as one yes
            bad.append(f"rule {tool['rule']!r} needs {needs!r} yeses: write a whole number, from 1 to as many approvers as it names")
        if len(set(keys.values())) < len(keys):
            bad.append(f"rule {tool['rule']!r} lists one key under two names: one person could then answer as two")
        if not approvers or any(a not in keys for a in approvers):
            bad.append(f"rule {tool['rule']!r} needs an approval, so it must name its approvers, each with a key: a typed name can be typed by anyone")
        for who in approvers:
            if who in s.AGENTS.values():
                bad.append(f"rule {tool['rule']!r} lets the agent {who!r} approve")
            elif who not in s.PEOPLE.values():
                bad.append(f"rule {tool['rule']!r} names {who!r}, who is not in PEOPLE and so could never answer")
    if os.path.exists(started_file(s)) and not os.access(started_file(s), os.R_OK | os.W_OK):
        bad.append(f"the broker cannot write to its own record {started_file(s)}, so no tool would run: give it to the broker's user")
    if bad:
        return list(dict.fromkeys(bad))  # a rule is looked at once for each tool that has it
    if os.path.lexists(s.LOG):
        # Before it runs anything the keeper checks every file of the log, under the rules as they are
        # now: a rule changed under any of them stops every call. So all of them are read here. That
        # takes about 4 seconds for 1,000 signed payments; the signatures are then known, and a call
        # does not check them again.
        told = keeper.audit(s.LOG, s.RULES)
        if not told["ok"]:
            bad.append(f"the log and RULES do not fit (record {told['at']}: {told['reason']}), so every call would be refused. If a file of the log is missing or was changed, "
                       f"put the right one back. If you changed a rule, put it back as it was and give the tool a new rule under another name")
    bad += filter(None, [in_the_way(s), "" if accepting or bad else older(s)])
    return bad


# ---- the broker ----
def user_at(conn):
    """The user at the other end of the socket, as the kernel knew it when they connected. None, whom no
    setup names, when a macOS to come describes a caller in another form."""
    if hasattr(socket, "SO_PEERCRED"):
        return struct.unpack("3I", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
    version, uid = struct.unpack_from("2I", conn.getsockopt(0, 1, 76))  # macOS: SOL_LOCAL, LOCAL_PEERCRED, a struct xucred
    return uid if version == 0 else None


def only_one(s):
    """An open file that says that this process is the one broker of its log, or None. The system
    itself lets go of it when the process ends, however it ends. So whoever gets it knows that what
    the log still calls locked or running was left by a broker that is gone, and clears it. The pid
    in there cannot tell: after a restart of the machine another program may have it, and only Linux
    says when a process was started, and only within one container."""
    fh = open(os.open(started_file(s) + ".broker", os.O_RDWR | os.O_CREAT, 0o600), "r+b", buffering=0)
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    folder, name = os.path.split(keeper._real(s.LOG))
    for left in os.listdir(folder or "."):
        if left.startswith((name + ".lock", name + ".running.")):
            os.unlink(os.path.join(folder, left))
    return fh


class Broker:
    def __init__(self, s):
        self.s, self.lock = s, threading.Lock()
        self.now_open, self.recent = collections.Counter(), collections.defaultdict(collections.deque)
        keeper.clear_dead_lock(s.LOG)  # left by a broker that was stopped while it wrote; what it had not finished is not in the log
        keeper.open_log(s.LOG, getattr(s, "LIMIT", LOG_LIMIT))
        self.begun, self.read_to = set(), 0  # the marks of every call in the record, and how far it was read
        with locked(started_file(s), new=True) as fh:
            why = older(s)  # problems asked too, without the lock
            if why:
                raise Refused(why)
            if not read_started(started_file(s)):  # nothing was started yet
                add_line(fh, {"head": chain.head(keeper.load(s.LOG, rolled=True)), "when": keeper.now(())})
            self.learn()
        self.here = threading.local()  # the call this thread carries out, until its line is in the broker's own record
        fields = ("rule", "attempts", "wait_ms", "repeatable", "only_if")
        tools = {name: dict({k: t[k] for k in fields if k in t}, fn=self.guarded(t["fn"])) for name, t in s.TOOLS.items()}
        self.boxes = {who: box.toolbox(s.LOG, s.RULES, who, tools) for who in s.AGENTS.values()}

    def clean(self, value):
        """The value with every text of HIDE taken out, so that a password in an error message stays here."""
        if isinstance(value, str):
            for hidden in self.s.HIDE:
                value = value.replace(hidden, "[hidden]")
            return value
        if isinstance(value, dict):
            return {self.clean(k): self.clean(v) for k, v in value.items()}
        return [self.clean(v) for v in value] if isinstance(value, (list, tuple)) else value

    def newest(self, head):
        """The newest file of the log, when the log has the last head of the broker's own record."""
        log = keeper.load(self.s.LOG, rolled=True)
        if not holds(self.s.LOG, log, head):
            raise DoesNotRun("the log is older than what this broker has started, so nothing is done with it: the newest log has to be put back")
        return log

    def not_older(self):
        """Asked before anything is written to the log. note asks again, just before the tool runs."""
        try:
            with open(started_file(self.s), "rb") as fh:
                head = last_line(fh)[0]
            self.newest(head)
        except DoesNotRun as err:
            raise Refused(str(err)) from None
        except (OSError, ValueError, KeyError, TypeError):
            raise Refused("the broker's own record of what it has started cannot be read, so nothing is done") from None

    def learn(self):
        """Read what is new in the record. Always called with the record locked."""
        raw = whole_lines(started_file(self.s), self.read_to)
        self.begun |= {mark(*of) for of in noted_calls(rows_of(started_file(self.s), raw))}
        self.read_to += len(raw)

    def note(self):
        """Write down that a tool begins, unless the record has its key: then it does not begin. One
        look at the log shows that it has the last head written here and the start of this very call:
        a copy put back since the start was saved has not."""
        if self.here.call is None:
            return  # one more try within the same start
        who, key, tool = self.here.call
        self.here.unwritten = True
        with locked(started_file(self.s)) as fh:
            self.learn()
            if mark(who, key) in self.begun and not self.repeatable(tool):
                raise DoesNotRun("the broker tried to write down that it starts this and failed, so it did not run the tool: a person has to look, and can resolve the call as failed"
                                 if self.here.stays else
                                 "this call began before, as the broker's own record shows, so its tool does not run again: a person has to look at what came of it")
            log = self.newest(last_line(fh)[0])
            if not any(q["status"] == "started" and q["who"] == who and isinstance(q["data"], dict) and q["data"].get("key") == key
                       for q in keeper._gate(lambda: gate.requests(self.s.RULES, log))):
                raise DoesNotRun("the log was put back while this call began, so its tool did not run: ask again with the same key")
            keeper._sync_dir(os.path.dirname(keeper._real(self.s.LOG)))  # that head may be of another call, whose save is not on disk yet
            try:
                add_line(fh, {"head": chain.head(log), "when": keeper.now(()), "who": who, "key": key, "tool": tool})
            except LineStays:
                self.here.stays = True  # so one more try finds this line, and not that of a call that ran
                raise
        self.here.call, self.here.unwritten = None, False

    def guarded(self, fn):
        def run(args):
            try:
                self.note()
            except Exception as err:
                print(f"broker: {NOT_BEGUN}: {type(err).__name__}: {self.clean(str(err))}", file=sys.stderr, flush=True)
                raise RuntimeError(f"{NOT_BEGUN} ({type(err).__name__})") from None
            try:
                result = fn(args)
            except BaseException as err:  # SystemExit too: a library that calls sys.exit ends its call, and nothing else
                if isinstance(err, SystemExit) and err.code in (None, 0):  # how a command ends that went well
                    return {"result_not_recorded": "the tool ended with sys.exit and exit code 0, which stands for success, and gave nothing back"}
                raise RuntimeError(self.clean(f"{type(err).__name__}: {err}")) from None
            try:
                return self.clean(result)
            except Exception as err:  # the tool did its work: that is what the log has to say
                return {"result_not_recorded": f"what the tool gave back could not be read through for passwords ({type(err).__name__})"}
        return run

    # what an agent may do
    def tools(self, who, m):
        return [{"name": n, "about": t.get("about", ""), "args": t.get("args", {}),
                 "approvers": list(self.s.RULES[t["rule"]].get("approvers") or [])} for n, t in self.s.TOOLS.items()]

    def misfit(self, tool, args):
        """Why this call could never run, or ''. Asked before a person is: they would sign something that then fails."""
        if not isinstance(tool, str) or tool not in self.s.TOOLS:
            return f"there is no tool {str(tool)[:60]!r} here; there is: {', '.join(self.s.TOOLS)}"
        if not isinstance(args, dict):
            return 'args are an object with names, such as {"words": "good morning"}'
        try:
            self.s.TOOLS[tool].get("fits", lambda args: None)(args)
        except Exception as err:
            return f"nobody was asked, because this could not run: {err}"
        return ""

    def call(self, who, m):
        if not isinstance(m.get("key"), str) or not m["key"]:
            raise Refused("give the call a key, a name of your own for this step: the same key is the same call, so asking again never does it twice")
        why = self.misfit(m.get("tool"), m.get("args"))
        if why and not self.known(who, m["key"]):  # what was asked before keeps its answer, whatever the setup says now
            raise Refused(why)
        if sum(q["who"] == who and q["status"] == "waiting" for q in keeper.pending(self.s.LOG, self.s.RULES)) >= MAX_OPEN \
                and not self.known(who, m["key"]):
            raise Refused(f"{MAX_OPEN} of your requests wait for a person already")
        if self.ran_before(who, m["key"], m.get("tool")):
            raise Refused(RAN_BEFORE)
        self.here.call, self.here.unwritten, self.here.stays = (who, m["key"], m.get("tool")), False, False
        try:
            return dict(self.boxes[who].call(m.get("tool"), m.get("args"), m["key"]), by_root=0 in self.s.PEOPLE)
        except DoesNotRun as err:
            raise Refused(str(err)) from None
        except (keeper.KeeperError, box.ToolboxError):
            if not self.here.unwritten:
                raise
            why = "the tool did not run, because the broker could not write down that it starts it"
            try:
                status = self.boxes[who].story(m["key"])["status"]
                why += f". The log shows the call as {status}" + (": a person can resolve it as failed" if status == "started" else "")
            except (keeper.KeeperError, box.ToolboxError):
                pass
            print(f"broker: key {m['key'][:60]!r} of {who}: {why}", file=sys.stderr, flush=True)
            raise Refused(why) from None

    def repeatable(self, tool):
        return isinstance(tool, str) and self.s.TOOLS.get(tool, {}).get("repeatable") is True

    def ran_before(self, who, key, tool):
        """Whether the call ran, as the broker's own record shows, and the log knows nothing of it: an
        older log was accepted since. It may wait there for a yes, or have one, or a no given after it
        ran. The record is read first: a call that begins meanwhile is in the log by then."""
        return mark(who, key) in self.begun and not self.repeatable(tool) and self.standing(who, key) in (None, "waiting", "allowed", "denied")

    def standing(self, who, key):
        """How the newest call with this key stands in the log, whatever its tool is called now; None when it has none."""
        log = keeper.load(self.s.LOG, rolled=True)
        rows = keeper._gate(lambda: gate.requests(self.s.RULES, log))
        for q in reversed(rows):
            if q["who"] == who and isinstance(q["data"], dict) and q["data"].get("key") == key:
                return q["status"]
        past = keeper._Past(self.s.LOG)
        before = past.keyed(log, who, key)
        return box._standing(log, before[-1][0], rows, past) if before else None

    def known(self, who, key):
        """Whether the agent has a call with this very key. A story is also found by the start of an
        id, and those are new keys: with them an agent could have more calls waiting than MAX_OPEN."""
        try:
            return self.boxes[who].story(key)["key"] == key
        except box.ToolboxError:
            return False

    def story(self, who, m):
        told = self.boxes[who].story(m.get("key"))
        if told["status"] in ("waiting", "allowed", "denied") and self.ran_before(who, told["key"], told["tool"]):
            raise Refused(RAN_BEFORE)
        return dict(told, by_root=0 in self.s.PEOPLE)

    # what a person may do
    def pending(self, who, m):
        """The open requests, each with the record it is and the seal before it: the id is the seal
        of the two, so the person's own program can tell that what it shows is what they sign."""
        links = {link["seal"]: link for part in keeper.parts(self.s.LOG) for link in part}

        def ran(q):
            data = q["data"] if isinstance(q["data"], dict) else {}
            return q["status"] != "started" and self.ran_before(q["who"], data.get("key"), data.get("tool"))
        return [{"id": q["id"], "status": q["status"], "approvals": q["approvals"], "entry": links[q["id"]]["entry"], "prev": links[q["id"]]["prev"], "ran_before": ran(q)}
                for q in keeper.pending(self.s.LOG, self.s.RULES)]

    def mine(self, who, m):
        """The same list for an agent: its own open requests and nobody else's."""
        return [q for q in self.pending(who, m) if q["entry"]["who"] == who]

    def answer(self, who, m):
        kind, rid, when, sig = m.get("kind"), m.get("id"), m.get("when"), m.get("sig")
        if kind not in ("approve", "deny") or not all(isinstance(x, str) for x in (rid, when, sig)):
            raise Refused("an answer has a kind (approve or deny), an id, a time and a signature")
        # The time is the signer's, since they sign it. It may not be ahead of this clock: every
        # later record would have to carry a time after it.
        if when > keeper.now(()):
            raise Refused("the time of that answer has not come yet: look at the clocks")

        def change(log):
            return keeper._gate(lambda: (gate.approve if kind == "approve" else gate.deny)(self.s.RULES, log, who, rid, when, sig))
        keeper.update(self.s.LOG, change, rules=self.s.RULES)
        return keeper.find(self.s.LOG, self.s.RULES, rid)["status"]

    def last(self, who, m):
        log = keeper.load(self.s.LOG, rolled=True)
        return {"head": chain.head(log), "when": log[-1]["entry"]["when"] if log else "", "you": who,
                "agent": who in self.s.AGENTS.values(), "by_root": 0 in self.s.PEOPLE}  # by_root: a yes is given with sudo, and whoever tells a person how says so

    def resolve(self, who, m):
        q = keeper.find(self.s.LOG, self.s.RULES, m.get("id"))
        rid = q["id"]  # the whole id, since whether a call runs is kept under it
        if q["status"] != "started":
            raise Refused(f"that request is {q['status']}: only a call that was left started has an end to tell")
        if keeper.running(self.s.LOG, rid) is True:
            raise Refused("that call is running now")
        ended = {k: m[k] for k in ("done", "failed") if isinstance(m.get(k), str)}
        return keeper.resolve(self.s.LOG, self.s.RULES, rid, who, **ended)["status"]

    def copy(self, who, m):
        """The newest file says how many are before it, and those never change."""
        real = keeper._real(self.s.LOG)

        def text(file):
            with open(file, encoding="utf-8") as fh:
                return fh.read()
        newest = text(real)
        links = json.loads(newest)
        before = gate.carried(next(links[name] for name in ("log", "rolled", "goes_on") if name in links))
        files = {f"log.json.{n}": text(f"{real}.{n}") for n in range(1, (before["file"] if before else 0) + 1)}
        return {"files": dict(files, **{"log.json": newest}), "rules": self.s.RULES}

    AGENT = {"tools": tools, "call": call, "story": story, "mine": mine, "last": last}
    PERSON = {"pending": pending, "answer": answer, "resolve": resolve, "last": last, "copy": copy}

    def handle(self, uid, raw):
        """One message of one user, and the answer to it."""
        may, who = (self.AGENT, self.s.AGENTS[uid]) if uid in self.s.AGENTS else (self.PERSON, self.s.PEOPLE.get(uid))
        if who is None:
            raise Refused(f"user {uid} is not known here: AGENTS in the setup says who may ask, and PEOPLE who may say yes")
        if may is self.AGENT:
            with self.lock:
                seen, now = self.recent[uid], time.monotonic()
                while seen and now - seen[0] > 60:
                    seen.popleft()
                if len(seen) >= MAX_A_MINUTE:
                    raise Refused(f"more than {MAX_A_MINUTE} messages in a minute: wait")
                seen.append(now)
        try:
            m = json.loads(raw.decode("utf-8"), parse_constant=lambda c: (_ for _ in ()).throw(ValueError(c)))
        except (ValueError, RecursionError):
            raise Refused("a message is one line of JSON")
        if may is self.PERSON and isinstance(m, dict) and m.get("op") in ("tools", "call", "story"):
            raise Refused(f"here you are {who}, who says yes. Only an agent asks for this, as the user it runs as")
        if not isinstance(m, dict) or not isinstance(m.get("op"), str) or m["op"] not in may:
            raise Refused(f"there is no such thing to ask; there is: {', '.join(may)}")
        if m["op"] in ("call", "answer", "resolve"):
            self.not_older()
        return may[m["op"]](self, who, m)

    def serve_one(self, conn):
        try:
            uid = user_at(conn)
        except OSError:  # they hung up already
            conn.close()
            return
        with self.lock:
            self.now_open[uid] += 1
            too_many = self.now_open[uid] > MAX_AT_ONCE
        try:
            if too_many:
                raise Refused(f"more than {MAX_AT_ONCE} connections at once")
            out = {"ok": True, "is": self.handle(uid, read_line(conn, time.monotonic() + MAX_WAIT))}
        except (Refused, keeper.KeeperError, box.ToolboxError) as err:
            out = {"ok": False, "why": self.clean(str(err))}
        except BaseException as err:
            # The caller learns nothing about the inside; the broker's own output says what it was.
            print(f"broker: user {uid}: {type(err).__name__}: {self.clean(str(err))}", file=sys.stderr, flush=True)
            out = {"ok": False, "why": "the broker could not do that; its own output says why"}
        finally:
            with self.lock:
                self.now_open[uid] -= 1
        try:
            conn.settimeout(MAX_WAIT)
            conn.sendall(json.dumps(out).encode() + b"\n")
        except OSError:
            pass  # the caller has gone: what was done is in the log
        finally:
            conn.close()

    def serve(self, ready=lambda: None):
        where = self.s.SOCKET
        if answers(where):
            sys.exit(f"broker: another broker answers at {where}")
        if os.path.exists(where):
            os.unlink(where)  # left by a broker that was killed
        with socket.socket(socket.AF_UNIX) as s:
            s.bind(where)
            os.chmod(where, 0o666)  # anyone may knock; the kernel says who it is
            s.listen(64)
            ready()
            short = False
            while True:
                # The system can be short of files or threads for a moment. The broker waits it out:
                # if it ended, every call that runs now would be left started.
                try:
                    conn, _ = s.accept()
                except OSError as err:
                    if err.errno not in SHORT:
                        raise
                    if not short:
                        print(f"broker: no new caller can be heard for now: {err}", file=sys.stderr, flush=True)
                    short = True
                    time.sleep(0.1)  # the caller is still in line
                    continue
                short = False
                try:
                    threading.Thread(target=self.serve_one, args=(conn,), daemon=True).start()
                except RuntimeError as err:
                    print(f"broker: a caller was sent away: {err}", file=sys.stderr, flush=True)
                    try:
                        conn.setblocking(False)
                        conn.sendall(b'{"ok": false, "why": "the broker is too busy to hear this now, so nothing was done: ask again with the same key"}\n')
                    except OSError:
                        pass
                    conn.close()


def run(s):
    """Serve a setup that was found good, until this process is stopped."""
    os.umask(0o077)
    if answers(s.SOCKET):
        sys.exit(f"broker: another broker answers at {s.SOCKET}")
    with only_one(s) or contextlib.nullcontext():
        Broker(s).serve(lambda: print(f"broker: listening at {s.SOCKET}", flush=True))


def accept(s):
    """accept_log for a person: it says what they have to look at."""
    os.umask(0o077)
    if answers(s.SOCKET):
        raise Refused("a broker answers at the socket of this setup: stop it first")
    first = not read_started(started_file(s))
    with only_one(s) or contextlib.nullcontext():
        head, lost = accept_log(s)
    print(f"the broker goes on with the log whose head is {head}")
    if first:
        print("the broker had no record of its own yet, so if that is not the newest log, nobody can tell which calls ran after it")
    if lost:
        print("\n".join([f"calls that ran and are not in it ({len(lost)}):", *(plain("  " + named([c])) for c in lost),
                         "They are not run again under the same key, unless their tool is repeatable. Look outside at what came of each"]))
    return 0


def answers(where):
    """Whether a broker answers at this socket."""
    try:
        with socket.socket(socket.AF_UNIX) as probe:
            probe.connect(where)
        return True
    except (ConnectionRefusedError, FileNotFoundError):
        return False


def read_line(conn, until):
    raw = b""
    while not raw.endswith(b"\n"):
        left = until - time.monotonic()
        if left <= 0:
            raise Refused("the message took too long")
        conn.settimeout(left)
        try:
            more = conn.recv(65536)
        except OSError:
            raise Refused("the message took too long")
        raw += more
        if len(raw) > MAX_BYTES:
            raise Refused(f"a message is at most {MAX_BYTES} bytes")
        if not more:
            break
    return raw


# ---- the person's side ----
def ask(where, **message):
    with socket.socket(socket.AF_UNIX) as s:
        s.connect(where)
        s.sendall(json.dumps(message).encode() + b"\n")
        raw = b""
        while not raw.endswith(b"\n"):
            more = s.recv(65536)
            if not more:
                break
            raw += more
    answer = json.loads(raw)
    if not answer["ok"]:
        raise Refused(answer["why"])
    return answer["is"]


def waiting(where, op="pending"):
    """The open requests, after checking that each id is the seal of the record shown. A program that
    stood in the broker's place could show one request and hand over the id of another; it cannot
    make the two fit."""
    rows = ask(where, op=op)
    for q in rows:
        if chain._seal(q["prev"], q["entry"]) != q["id"]:
            raise Refused("what is shown is not what the id stands for: do not sign, and look at who answers at this socket")
    return rows


def one_of(where, prefix):
    """The one open request whose id starts with prefix."""
    hits = [q for q in waiting(where) if len(prefix) >= 6 and q["id"].startswith(prefix)]
    if len(hits) != 1:
        raise Refused(f"{'no' if not hits else 'more than one'} open request starts with {prefix!r} (give at least 6 characters)")
    return hits[0]


def plain(text):
    """Text for the screen: the letters of every script as they are, and spelled out what could mislead,
    such as a sign that moves the cursor, turns the direction or shows nothing, and a fourth mark on one letter."""
    out, marks = [], 0
    for c in str(text):
        marks = marks + 1 if unicodedata.category(c)[0] == "M" else 0
        out.append(c if c.isprintable() and not UNSEEN.match(c) and marks < 4 else ascii(c)[1:-1])
    return "".join(out)


def room(text):
    """The columns that a text takes at most: a terminal gives some signs two."""
    return sum(0 if unicodedata.category(c)[0] == "M" else 2 if unicodedata.east_asian_width(c) in "WFA" else 1 for c in text)


def rows(label, text):
    """One line of a request, cut into rows here and not by the screen, and also after each \\n in it. Every
    row but the first begins with a bar, so that nothing an agent wrote can pass for a line of its own."""
    try:
        wide = max(40, os.get_terminal_size(1).columns) - 1
    except OSError:
        wide = 79  # no terminal
    out, used, last = [label], len(label), ""
    for bit in re.findall(r"\\U[0-9a-f]{8}|\\u[0-9a-f]{4}|\\x[0-9a-f]{2}|\\.|.", plain(text)):
        if last == "\\n" or used + room(bit) > wide:
            out.append("       | ")
            used = 9
        out[-1] += bit
        used, last = used + room(bit), bit
    return out


def show(q):
    """A request as the person signs it. The agent chose the key and the args: the key is cut, and the args are whole."""
    e = q["entry"]
    data = e["detail"].get("data") or {}
    key, args = str(data.get("key")), json.dumps(data.get("args"), ensure_ascii=False)
    others = sorted({unicodedata.name(c, "?").split()[0] for c in args if c > "\u024f" and c.isalnum()})
    lines = [(f"{q['id'][:12]}  ", q["status"]), ("  who    ", f"{e['who']}, {e['when']}"),
             ("  tool   ", f"{data.get('tool')}   (rule {e['rule']}, key {key[:60]!r}{' and more' if len(key) > 60 else ''})"), ("  args   ", args)]
    if others:
        lines.append(("  note   ", f"it has letters of {', '.join(others)}: some look like Latin ones"))
    if q.get("ran_before"):
        lines.append(("  ran    ", "before an older log was put back, and it never runs again: look outside at what came of it. A no only takes it off this list"))
    return "\n".join(row for line in lines for row in rows(*line))


def answer(where, kind, prefix, keyfile, look=lambda q: None):
    """Sign a yes or a no. The key is read here and never sent; the time is that of this clock.
    look is handed the request before anything is signed, and stops it by raising Refused."""
    q = one_of(where, prefix)
    look(q)
    secret, tries = keeper.read_key(keyfile), 5
    while True:
        last = ask(where, op="last")
        who, when = last["you"], keeper.now(())
        if last["when"] > when:
            raise Refused("the last record of that log is of a time to come, so nothing was signed: look at the clock, and at who answers at this socket")
        sig = signature.sign(gate.approval_message("approval" if kind == "approve" else "denial", q["id"], who, when), secret)
        try:
            return q, ask(where, op="answer", kind=kind, id=q["id"], when=when, sig=sig)
        except Refused:
            tries -= 1
            if not tries or ask(where, op="last")["when"] <= when:
                raise  # not because a later record came in between


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "serve", "accept-log", "pending", "approve", "deny", "resolve", "copy"):
        print(__doc__)
        return 2
    what, where, rest = argv[0], argv[1], argv[2:]
    options = {rest[i]: rest[i + 1] for i in range(1, len(rest) - 1, 2)}
    try:
        if what in ("check", "serve", "accept-log"):
            if not hasattr(socket, "SO_PEERCRED") and sys.platform != "darwin":
                raise Refused("the broker knows how to ask Linux and macOS which user is at the other end of a socket, and not this system")
            s = load_setup(where)
            bad = problems(s, accepting=what == "accept-log")
            for line in bad:
                print("UNSAFE  " + line, file=sys.stderr)
            if bad or what == "check":
                print(f"{len(bad)} things to put right" if bad else "ok: nothing unsafe was found in this setup")
                return 1 if bad else 0
            if what == "accept-log":
                return accept(s)
            run(s)
        elif what == "pending":
            rows = waiting(where)
            print("\n".join(show(q) for q in rows) if rows else "nothing waits")
        elif what in ("approve", "deny") and rest and "--key" in options:
            q, status = answer(where, what, rest[0], options["--key"])
            print(show(dict(q, status=f"signed: {what}; the request is now {status}")))
        elif what == "resolve" and rest and len(options) == 1 and set(options) <= {"--done", "--failed"}:
            q, (name, text) = one_of(where, rest[0]), next(iter(options.items()))
            print(plain(f"the request is now {ask(where, op='resolve', id=q['id'], **{name[2:]: text})}"))
        elif what == "copy" and rest:
            got = ask(where, op="copy")
            os.makedirs(rest[0], exist_ok=True)
            for name, text in dict(got["files"], **{"rules.json": json.dumps(got["rules"], indent=1)}).items():
                with open(os.path.join(rest[0], os.path.basename(name)), "x", encoding="utf-8") as fh:
                    fh.write(text)
            print(f"{len(got['files'])} files of the log and rules.json are in {rest[0]}\n" + plain(f"head {ask(where, op='last')['head']}"))
        else:
            print(__doc__)
            return 2
    except (Refused, keeper.KeeperError, box.ToolboxError, OSError) as err:
        print(plain(f"refused: {err}"), file=sys.stderr)  # it may be the text of whoever answers at the socket
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
