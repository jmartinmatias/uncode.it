#!/usr/bin/env python3
"""The broker: a program that holds an agent's tools, their passwords and the log, so that the agent
can only ask. Step 8 of LEAN-FOR-AGENTS.md; read broker/README.md first.

  broker.py check   SETUP                              say what is unsafe about a setup, and run nothing
  broker.py serve   SETUP                              hold the tools and answer, as a user of its own
  broker.py accept-log SETUP                           go on with a log that is older than what the broker has started

For a person, from their own user:
  broker.py pending SOCKET                             what waits for an answer
  broker.py approve SOCKET ID --key FILE               show it, ask, and sign a yes that is good for a day (--for 2h: shorter; --yes: do not ask)
  broker.py deny    SOCKET ID --key FILE               sign a no; it also takes back a yes, until the call starts
  broker.py resolve SOCKET ID --done TEXT | --failed TEXT   say how a call ended that was left started
  broker.py status  SOCKET                             what waits, what was left started, how long the log is (the broker's user may ask too)
  broker.py copy    SOCKET FOLDER                      the log and the rules, for verify/verify.sh

Who is calling is never read from a message: the kernel says which user is at the other end of the
socket. Tried on Linux and macOS.
"""
import ast
import collections
import contextlib
import datetime
import errno
import fcntl
import hashlib
import importlib.util
import json
import os
import pwd
import signal
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
MAC = sys.platform == "darwin"
SOCKET = "/var/lib/uncode-socket/broker.sock" if MAC else "/run/uncode/broker.sock"  # unless the setup names another; a Mac has no /run
BRICKS = os.path.join(ROOT, "implementations", "python")
MAX_BYTES = 64 * 1024     # the longest message taken
MAX_WAIT = 10.0           # seconds for a message to arrive
MAX_AT_ONCE = 8           # connections of one user at a time
MAX_A_MINUTE = 120        # messages of one agent in a minute
MAX_OPEN = 50             # requests of one agent that wait for a person
SHORT = (errno.EMFILE, errno.ENFILE, errno.ENOBUFS, errno.ENOMEM, errno.ECONNABORTED)  # accept fails with these and may work again
LOG_LIMIT = 1000          # records in one file of the log
GOOD_FOR = "24h"          # how long a yes is good when --for does not say
NOTICE_GAP = 300.0        # seconds from one notice to the next
NOTICE_TIME = 30.0        # seconds a notice may take
NOT_BEGUN = "the broker could not write down that it starts this, so the tool did not run"
RULE_FIELDS = {"approval", "approvers", "keys", "needs", "stamped", "log"}  # broker/README.md says what each is for
TOOL_FIELDS = {"fn", "fits", "rule", "about", "args", "attempts", "wait_ms", "repeatable", "only_if"}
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
def load_setup(path):
    """The setup is a Python file of the broker's own user: it holds the tools, and so their
    passwords. Reading it runs it, so whether others could have written it is asked first."""
    why = open_to_others(path) or closed(path, os.R_OK)
    if why:
        raise Refused(f"the setup is not safe to read: {why}")
    spec = importlib.util.spec_from_file_location("broker_setup", path)
    s = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    # Python shows the line that an error or a warning is about, and here that may be the line of a
    # password. Until 27 Dec 2026 a quote left out there put the password in what the broker says.
    warnings.formatwarning = lambda text, kind, file, line, *_: f"{file}, line {line}: {kind.__name__}\n"
    try:
        with open(path, "rb") as fh:
            tables = [t for t in ast.walk(ast.parse(fh.read(), spec.origin)) if isinstance(t, ast.Dict)]
        for table in tables:  # Python takes the last of two and says nothing: a rule "money" that asks nobody, below one that asks two people
            seen = set()
            for name in filter(None, table.keys):  # None stands for a table taken in whole, **other
                if ast.dump(name) in seen:
                    raise Refused(f"the setup gives a name twice in one table, the second time in line {name.lineno}: only that one would count, so take one of them away")
                seen.add(ast.dump(name))
        spec.loader.exec_module(s)
    except Refused:
        raise
    except (Exception, SystemExit) as err:
        lines = [n for frame, n in traceback.walk_tb(err.__traceback__) if frame.f_code.co_filename == spec.origin]
        if isinstance(err, SyntaxError) and err.filename == spec.origin:
            lines = [err.lineno]
        raise Refused(f"the setup cannot be loaded: {type(err).__name__} in {path}" + (f", line {lines[-1]}" if lines else "")) from None
    s.FILE = os.path.realpath(path)
    s.SOCKET = getattr(s, "SOCKET", SOCKET)
    missing = [n for n in ("LOG", "AGENTS", "PEOPLE", "RULES", "TOOLS") if not hasattr(s, n)]
    if missing:
        raise Refused(f"the setup does not say {', '.join(missing)}")
    hide = getattr(s, "HIDE", [])
    s.HIDE = sorted((t for t in hide if t), key=lambda t: len(str(t)), reverse=True) if isinstance(hide, (list, tuple, set)) else hide
    for name in ("AGENTS", "PEOPLE"):
        setattr(s, name, {uid_of(u): who for u, who in getattr(s, name).items()})
    return s


def user_at(conn):
    """The user at the other end of the socket, as the kernel knew it when they connected. None, whom no
    setup names, if a later macOS describes a caller in another form."""
    if not MAC:
        return struct.unpack("3I", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
    form, uid = struct.unpack_from("2I", conn.getsockopt(0, 1, 76))  # SOL_LOCAL, LOCAL_PEERCRED, a struct xucred
    return uid if form == 0 else None


def login_of(conn):
    """On a Mac, the user who logged in where the caller runs, which sudo does not change. None where nobody did, as
    under launchd, and on Linux, where nothing hangs on it."""
    if not MAC:
        return None
    login = struct.unpack("8I", conn.getsockopt(0, 6, 32))[0]  # SOL_LOCAL, LOCAL_PEERTOKEN, an audit token
    return None if login == 2**32 - 1 else login


def uid_of(user):
    try:
        return user if type(user) is int else pwd.getpwnam(user).pw_uid
    except (KeyError, TypeError):
        raise Refused(f"the setup names the user {user!r}, whom this system does not have") from None


def is_key(text):
    """Whether text is a public key that a signature can be checked with: 64 small hex characters, as keygen prints them."""
    raw = signature._unhex(text, 32)
    return raw is not None and not signature.small_order(raw) and signature._decompress(raw) is not None


def name_of(uid):
    try:
        return pwd.getpwuid(uid).pw_name
    except KeyError:
        return str(uid)


def closed(path, how):
    """Why this user may not do that with what is at path, or ''."""
    if os.access(path, how):
        return ""
    return f"{name_of(os.getuid())} may not {'write to' if how & os.W_OK else 'read'} {path}, which belongs to {name_of(os.stat(path).st_uid)}"


def way(path):
    """Every folder, link and file passed on the way to path, as it is written: a link is one of
    them, and so is all that leads to where it points."""
    # A Mac does not say where one is in a folder that one may not read, so it is asked only when it matters.
    left, at, links = (path if path.startswith("/") else os.path.join(os.getcwd(), path)).split("/")[::-1], "/", 0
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
        try:
            st = os.lstat(p)
        except PermissionError:
            return closed(os.path.dirname(p), os.X_OK) or f"{p} may not be looked at"
        except OSError:
            return f"{p} is missing"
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


def rules_gone(s):
    """The rules that calls in the log were made under and that RULES does not have. Whoever tries the example tools
    and then writes rules of their own over the examples has this log (27 Dec 2026)."""
    try:
        return sorted({link["entry"]["rule"] for part in keeper.parts(s.LOG) for link in part if (link["entry"].get("detail") or {}).get("kind") == "request"} - set(s.RULES))
    except (keeper.KeeperError, OSError):  # a file is missing, and that is what is told
        return []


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
                       ("the folder of the socket", os.path.dirname(s.SOCKET) or "."),
                       ("the broker", os.path.realpath(__file__)), ("the folder of the bricks", BRICKS)):
        if not os.path.exists(path):
            if path not in (s.LOG, started_file(s)) or os.path.islink(path):  # these two are made when they are not there yet
                bad.append(f"{what} is missing: {path}")
            continue
        why = open_to_others(path) or path == BRICKS and next(filter(None, map(open_to_others, inside(path))), "")
        if why:
            bad.append(f"{what} is not safe: {why}")
    if os.path.realpath(started_file(s)) == os.path.realpath(s.LOG):
        bad.append("STARTED, the broker's own record, is the log itself: give it a file of its own")
    folders = {os.path.dirname(os.path.realpath(started_file(s))): "the folder of the broker's own record", os.path.dirname(os.path.realpath(s.LOG)): "the folder of the log"}
    for path, what in {**folders, os.path.dirname(os.path.realpath(s.SOCKET)): "the folder of the socket"}.items():
        why = os.path.exists(path) and closed(path, os.W_OK | os.X_OK)
        if why:
            bad.append(f"{what} is of no use to the broker: {why}" + (f". chown {name_of(me)}: {path}" if os.stat(path).st_uid != me else ""))
    for path, what in {s.FILE: "the setup", **folders}.items():
        if os.path.exists(path) and os.stat(path).st_mode & 0o077:
            bad.append(f"others may read {what}: chmod go= {path}")
    if not isinstance(s.HIDE, list) or any(not isinstance(t, str) for t in s.HIDE):
        bad.append("HIDE must be a list of texts, [PASSWORD] and not PASSWORD: a password that is not a text cannot be taken out of a result")
    notify = getattr(s, "NOTIFY", None)
    if notify is not None and (not isinstance(notify, list) or not all(isinstance(t, str) for t in notify) or not notify or not notify[0].startswith("/")):
        bad.append('NOTIFY must be a list, a command with its whole path and then its arguments, such as ["/usr/bin/mail", "-s", "a request waits", "ana"]')
    elif notify:
        if isinstance(s.HIDE, list) and any(str(hidden) in t for t in notify for hidden in s.HIDE):
            bad.append("NOTIFY holds a text of HIDE, and every user of this machine can read the arguments of a program that runs: put it in a file of the broker's user")
        why = next(filter(None, (open_to_others(t) for t in notify if t.startswith("/"))), "")
        if why or not os.access(notify[0], os.X_OK):
            bad.append(f"NOTIFY is not safe: {why}" if why else f"NOTIFY names {notify[0]}, which the broker cannot run")
    logs = sorted({r["log"] for r in s.RULES.values() if gate._log_name(r)})
    if len(logs) > 1:
        bad.append(f"the rules name more than one log, {', '.join(map(repr, logs))}: every call under them would be refused")
    for name, tool in s.TOOLS.items():
        odd = sorted(set(tool) - TOOL_FIELDS)
        if odd:
            bad.append(f"tool {name!r} has something the broker does not know: {odd}")
        for part in ("fn", "fits"):
            if (part == "fn" or part in tool) and not callable(tool.get(part)):
                bad.append(f"tool {name!r} has no function as its {part}")
        rule = s.RULES.get(tool.get("rule"))
        if rule is None:
            bad.append(f"tool {name!r} names the rule {tool.get('rule')!r}, which RULES does not have")
            continue
        if not isinstance(rule, dict) or set(rule) - RULE_FIELDS:
            odd = sorted(set(rule) - RULE_FIELDS) if isinstance(rule, dict) else rule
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
        return bad
    if os.path.lexists(s.LOG):
        # Before it runs anything the keeper checks every file of the log, under the rules as they are
        # now: a rule changed under any of them stops every call. So all of them are read here. That
        # takes about 4 seconds for 1,000 signed payments; the signatures are then known, and a call
        # does not check them again.
        told = keeper.audit(s.LOG, s.RULES)
        if not told["ok"]:
            gone = rules_gone(s)
            bad.append(f"the log and RULES do not fit (record {told['at']}: {told['reason']}), so every call would be refused. " + (
                f"RULES no longer has the rule {', '.join(map(repr, gone))}, which calls in this log were made under: put it back as it was, beside your own. "
                f"Or, when you need nothing of this log, begin an empty one: give LOG and STARTED new names in the setup" if gone else
                "If a file of the log is missing or was changed, put the right one back. If you changed a rule, put it back as it was and give the tool a new rule under another name"))
    bad += filter(None, [in_the_way(s), "" if accepting or bad else older(s)])
    return bad


def must_fit(tool, args):
    """Ask the tool's `fits`, a function that gives True for args that fit. Anything else is a no, and it may raise to say why."""
    if "fits" in tool and tool["fits"](args) is not True:
        raise ValueError("these args do not fit the tool")


# ---- the broker ----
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
        tools = {name: dict({k: t[k] for k in fields if k in t}, fn=self.guarded(t)) for name, t in s.TOOLS.items()}
        self.boxes = {who: box.toolbox(s.LOG, s.RULES, who, tools) for who in s.AGENTS.values()}
        self.asked, self.told = threading.Event(), {}  # a call waits, and the ids NOTIFY has told of, with who has said yes since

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

    def guarded(self, tool):
        def run(args):
            try:
                self.note()
            except Exception as err:
                print(f"broker: {NOT_BEGUN}: {type(err).__name__}: {self.clean(str(err))}", file=sys.stderr, flush=True)
                raise RuntimeError(f"{NOT_BEGUN} ({type(err).__name__})") from None
            try:
                must_fit(tool, args)  # again: `fits` may have been changed since the call was asked
                result = tool["fn"](args)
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
                 "approvers": list(self.s.RULES[t["rule"]].get("approvers") or []),
                 "needs": gate._count(self.s.RULES, t["rule"]) if self.s.RULES[t["rule"]]["approval"] else 0} for n, t in self.s.TOOLS.items()]

    def call(self, who, m):
        if not isinstance(m.get("key"), str) or not m["key"]:
            raise Refused("give the call a key, a name of your own for this step: the same key is the same call, so asking again never does it twice")
        if sum(q["who"] == who and q["status"] == "waiting" for q in keeper.pending(self.s.LOG, self.s.RULES)) >= MAX_OPEN \
                and not self.known(who, m["key"]):
            raise Refused(f"{MAX_OPEN} of your requests wait for a person already")
        if self.ran_before(who, m["key"], m.get("tool")):
            raise Refused(RAN_BEFORE)
        try:
            must_fit(self.s.TOOLS.get(m["tool"], {}) if isinstance(m.get("tool"), str) else {}, m.get("args"))
        except Exception as err:  # before it is asked, so that no person signs what cannot run
            if not self.known(who, m["key"]):
                raise Refused(f"{err or type(err).__name__}. Nothing was asked, and the key is free") from None
        self.here.call, self.here.unwritten, self.here.stays = (who, m["key"], m.get("tool")), False, False
        try:
            told = self.boxes[who].call(m.get("tool"), m.get("args"), m["key"])
            if told["status"] == "waiting" and self.untold(told["id"], told["approved_by"]):
                self.asked.set()
            return told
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

    def untold(self, rid, yeses):
        """Whether NOTIFY has to tell of a waiting request: it never did, or a yes has run out since."""
        return rid not in self.told or not set(self.told[rid]) <= set(yeses)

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
        return told

    # what a person may do
    def pending(self, who, m):
        """The open requests, each with the record it is and the seal before it: the id is the seal
        of the two, so the person's own program can tell that what it shows is what they sign."""
        links = {link["seal"]: link for part in keeper.parts(self.s.LOG) for link in part}

        def ran(q):
            data = q["data"] if isinstance(q["data"], dict) else {}
            return q["status"] != "started" and self.ran_before(q["who"], data.get("key"), data.get("tool"))
        return [{"id": q["id"], "status": q["status"], "approvals": q["approvals"], "until": q.get("until"), "needs": gate._count(self.s.RULES, q["rule"]), "entry": links[q["id"]]["entry"], "prev": links[q["id"]]["prev"], "ran_before": ran(q)}
                for q in keeper.pending(self.s.LOG, self.s.RULES)]

    def answer(self, who, m):
        kind, rid, when, sig, until = (m.get(name) for name in ("kind", "id", "when", "sig", "until"))
        if kind not in ("approve", "deny") or not all(isinstance(x, str) for x in (rid, when, sig)):
            raise Refused("an answer has a kind (approve or deny), an id, a time and a signature")
        if kind == "approve" and not (gate._record.is_when(until) and until >= when):  # (27 Dec 2026) a yes was good for ever
            raise Refused("a yes says until when it is good, and this one does not, or that time is over: use the uncode of this broker")
        # The time is the signer's, since they sign it. It may not be ahead of this clock: every
        # later record would have to carry a time after it.
        if when > keeper.now(()):
            raise Refused("the time of that answer has not come yet: look at the clocks")

        def change(log):
            try:
                return keeper._gate(lambda: gate.approve(self.s.RULES, log, who, rid, when, sig, until) if kind == "approve" else gate.deny(self.s.RULES, log, who, rid, when, sig))
            except keeper.KeeperError as err:
                if str(err) != "gate: already decided":
                    raise
                stands = gate.status(self.s.RULES, log, rid)
                raise Refused(f"that request is {stands}: " + ("it began before your no, so a no stops nothing" if kind == "deny" and stands != "denied" else "it needs no answer")) from None
        keeper.update(self.s.LOG, change, rules=self.s.RULES)
        q = keeper.find(self.s.LOG, self.s.RULES, rid)
        if rid in self.told:
            self.told[rid] = q["approvals"]
        return q["status"]

    def last(self, who, m):
        log = keeper.load(self.s.LOG, rolled=True)
        return {"head": chain.head(log), "when": log[-1]["entry"]["when"] if log else "", "you": who}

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

    def writable(self):
        """Whether a call could be written down now: the lock of the log can be taken, and there is
        room to write its newest file again and a line in the record. A full disk makes every call fail."""
        real = keeper._real(self.s.LOG)
        keeper._release(real + ".lock", keeper._lock(real, real + ".lock", MAX_WAIT / 2))
        for path, size in ((real, os.path.getsize(real)), (os.path.realpath(started_file(self.s)), 0)):
            try:
                with tempfile.TemporaryFile(dir=os.path.dirname(path)) as fh:
                    fh.write(bytes(size + MAX_BYTES))
            except OSError as err:
                raise Refused(f"no call can be written down: {os.path.dirname(path)}: {err.strerror}") from None

    def status(self, who, m):
        """For whoever watches. A broker that would refuse every call says so here too."""
        self.not_older()
        self.writable()
        log, rows = keeper.load(self.s.LOG, rolled=True), keeper.pending(self.s.LOG, self.s.RULES)
        waits, started = ([q for q in rows if q["status"] == status] for status in ("waiting", "started"))
        idle = {q["id"] for q in started if keeper.running(self.s.LOG, q["id"]) is not True}
        again = keeper.pending(self.s.LOG, self.s.RULES) if idle else ()  # some may have ended since the first look
        left = sum(q["status"] == "started" and q["id"] in idle for q in again)
        real, before = keeper._real(self.s.LOG), gate.carried(log) or {"file": 0, "records": 0}
        files = [real, *(f"{real}.{n}" for n in range(1, before["file"] + 1))]
        return {"waiting": len(waits), "oldest": min((q["when"] for q in waits), default=""), "running": len(started) - len(idle), "left": left,
                "records": before["records"] + len(log), "files": len(files), "bytes": sum(map(os.path.getsize, files)),
                "head": chain.head(log), "when": log[-1]["entry"]["when"] if log else ""}

    def tell(self):
        """The thread of NOTIFY: it runs that command when a request starts to wait, and at most once in
        NOTICE_GAP seconds, so an agent cannot flood the person. The command is a program of its own with
        a time limit, so it cannot hold up a call. It reads names of the setup and ids, and no word that an
        agent wrote. What failed, and what waited when the broker started, is told after that time."""
        first = True
        while True:
            self.asked.clear()
            rest = True
            try:
                waits = [q for q in keeper.pending(self.s.LOG, self.s.RULES) if q["status"] == "waiting"]
                new = [q for q in waits if self.untold(q["id"], q["approvals"])]
                if new and not first:
                    notice(self.s.NOTIFY, self.clean("\n".join([
                        f"{len(waits)} requests wait for a yes or a no, {len(new)} of them new:", *(f"{q['id'][:12]}  {q['what']} for {q['who']}" for q in new[:10]),
                        *(["..."] if len(new) > 10 else []), "To read and answer them: uncode pending", ""])))
                    self.told = {q["id"]: q["approvals"] for q in waits}
                rest = bool(new)
            except Exception as err:
                print(f"broker: NOTIFY failed, and is tried again in {NOTICE_GAP:.0f} seconds: {self.clean(str(err))}", file=sys.stderr, flush=True)
            first = False
            time.sleep(NOTICE_GAP) if rest else self.asked.wait()

    AGENT = {"tools": tools, "call": call, "story": story, "last": last}
    PERSON = {"pending": pending, "answer": answer, "resolve": resolve, "last": last, "copy": copy, "status": status}

    def handle(self, uid, raw):
        """One message of one user, and the answer to it."""
        may, who = (self.AGENT, self.s.AGENTS[uid]) if uid in self.s.AGENTS else (self.PERSON, self.s.PEOPLE.get(uid))
        if who is None and uid == os.getuid():
            may, who = {"status": Broker.status}, "the broker's own user"
        if who is None:
            raise Refused(f"the user {name_of(uid)} is not known here" + (": type this as yourself, without sudo" if uid == 0 else ", and the setup says who is"))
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
        if not isinstance(m, dict) or not isinstance(m.get("op"), str) or m["op"] not in may:
            op, here = m.get("op") if isinstance(m, dict) else None, f"and {name_of(uid)} is {who} here"
            if isinstance(op, str) and op in self.PERSON:
                raise Refused(f"this is for a person, {here}: type it in a window of your own, as yourself")
            if isinstance(op, str) and op in self.AGENT:
                raise Refused(f"this is for an agent, {here}. A shell of the agent's user: {' or '.join(f'sudo uncode as {name_of(u)}' for u in self.s.AGENTS)}")
            raise Refused(f"there is no such thing to ask; there is: {', '.join(may)}")
        if m["op"] in ("call", "answer", "resolve"):
            self.not_older()
        return may[m["op"]](self, who, m)

    def serve_one(self, conn):
        uid = user_at(conn)
        with self.lock:
            self.now_open[uid] += 1
            too_many = self.now_open[uid] > MAX_AT_ONCE
        try:
            if too_many:
                raise Refused(f"more than {MAX_AT_ONCE} connections at once")
            if uid in self.s.AGENTS and login_of(conn) not in (None, uid):
                # macOS runs what is opened in a login as the user who logged in: there the agent can sign as a person.
                raise Refused(f"this agent was started in the login of {name_of(login_of(conn))}, and what it opens there runs as {name_of(login_of(conn))}. End it, and start it with: sudo uncode as {name_of(uid)}")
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
            if getattr(self.s, "NOTIFY", None):
                threading.Thread(target=self.tell, daemon=True).start()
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


def notice(command, text):
    """Run the command with the text as its input. Its own output is dropped, since a password could be in it."""
    p = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd="/", env={"PATH": os.defpath}, start_new_session=True)
    try:
        p.communicate(text.encode(), NOTICE_TIME)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)  # and whatever it started
        p.wait()
        raise OSError(f"it took longer than {NOTICE_TIME:.0f} seconds and was stopped") from None
    if p.returncode:
        raise OSError(f"the command ended with exit code {p.returncode}")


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
def ask(where, wait=None, **message):
    with socket.socket(socket.AF_UNIX) as s:
        s.settimeout(wait)
        try:
            s.connect(where)
        except OSError as err:
            raise Refused(f"no broker answers at {where}: {err.strerror or err}") from None
        s.sendall(json.dumps(message).encode() + b"\n")
        raw = b""
        while not raw.endswith(b"\n"):
            more = s.recv(65536)
            if not more:
                break
            raw += more
    if not raw.endswith(b"\n"):
        raise Refused("the broker went away before it had answered")
    answer = json.loads(raw)
    if not answer["ok"]:
        raise Refused(answer["why"])
    return answer["is"]


def status(where):
    """What a person reads, and the exit code a monitor goes by: 0 nothing to do, 1 a person has to answer or to look."""
    s = ask(where, wait=MAX_WAIT, op="status")
    age = ""
    if s["waiting"]:
        minutes = int((datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(s["oldest"].replace("Z", "+00:00"))).total_seconds()) // 60
        age = f", the oldest for {minutes // 60} h {minutes % 60} min"
    print("\n".join(map(plain, [f"answers       at {where}", f"waiting       {s['waiting']}{age}",
                                f"left started  {s['left']}" + (f", and {s['running']} running now" if s["running"] else ""),
                                f"log           records {s['records']}, files {s['files']}, bytes {s['bytes']}",
                                f"last stamp    {s['head']} {s['when']}"])))
    return 1 if s["waiting"] or s["left"] else 0


def waiting(where):
    """The open requests, after checking that each id is the seal of the record shown. A program that
    stood in the broker's place could show one request and hand over the id of another; it cannot
    make the two fit."""
    rows = ask(where, op="pending")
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
    """Text for the screen, with anything that could move the cursor or write over another line spelled out."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(text))


def show(q):
    e, yes = q["entry"], q.get("approvals") or []
    data, ends = e["detail"].get("data") or {}, q.get("until") or [None] * len(yes)
    return "\n".join(map(plain, [f"{q['id'][:12]}  {q['status']}", f"  who    {e['who']}, {e['when']}", f"  tool   {data.get('tool')}   (rule {e['rule']}, key {data.get('key')!r})",
                                 f"  args   {json.dumps(data.get('args'), ensure_ascii=True)}",
                                 *([f"  yes    {len(yes)} of {q.get('needs')}: " + ", ".join(f"{who} " + (f"until {end}" if end else "without an end") for who, end in zip(yes, ends))] if yes else []),
                                 *(["  ran    before an older log was put back, and it never runs again: look outside at what came of it. A no only takes it off this list"]
                                   if q.get("ran_before") else [])]))


def end_of(text):
    """The time that is so far from now: 90m, 2h or 3d."""
    size = {"m": 60, "h": 3600, "d": 86400}.get(text[-1:])
    if not size or not (text[:-1].isascii() and text[:-1].isdigit()) or not 0 < int(text[:-1]) * size <= 366 * 86400:
        raise Refused(f"--for takes a time such as 90m, 2h or 3d, at most 366d, not {text}")
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=int(text[:-1]) * size)).strftime("%Y-%m-%dT%H:%M:%SZ")


def agreed(q, until, sure):
    """Show the person what they are about to sign, and ask. (Until 27 Dec 2026 it was shown after it was signed.)"""
    print(show(q) + f"\n  good   until {until}, when it has not started by then it waits again", flush=True)
    if sure:
        return
    if not sys.stdin.isatty():
        raise Refused("nothing was signed: there is no terminal to ask you at. Give --yes when you have read it")
    try:
        said = input("Sign a yes to this? Type yes: ")
    except EOFError:
        said = ""
    if said.strip().lower() != "yes":
        raise Refused("nothing was signed")


def answer(where, kind, prefix, keyfile, good_for=GOOD_FOR, sure=False):
    """Sign a yes or a no. The key is read here and never sent; the time is that of this clock."""
    q = one_of(where, prefix)
    secret, tries = keeper.read_key(keyfile), 5
    end = (end_of(good_for),) if kind == "approve" else ()
    if end:
        agreed(q, *end, sure)
    while True:
        last = ask(where, op="last")
        who, when = last["you"], keeper.now(())
        if last["when"] > when:
            raise Refused("the last record of that log is of a time to come, so nothing was signed: look at the clock, and at who answers at this socket")
        sig = signature.sign(gate.approval_message("approval" if kind == "approve" else "denial", q["id"], who, when, *end), secret)
        try:
            return q, ask(where, op="answer", kind=kind, id=q["id"], when=when, sig=sig, **({"until": end[0]} if end else {}))
        except Refused:
            tries -= 1
            if not tries or ask(where, op="last")["when"] <= when:
                raise  # not because a later record came in between


def main(argv):
    if len(argv) < 2 or argv[0] not in ("check", "serve", "accept-log", "pending", "approve", "deny", "resolve", "copy", "status"):
        print(__doc__)
        return 2
    what, where, rest = argv[0], argv[1], argv[2:]
    sure = what == "approve" and "--yes" in rest
    if sure:
        rest.remove("--yes")
    options = {rest[i]: rest[i + 1] for i in range(1, len(rest) - 1, 2)}
    try:
        if what in ("check", "serve", "accept-log"):
            if not hasattr(socket, "SO_PEERCRED") and not MAC:
                raise Refused("this system does not say which user is at the other end of a socket the way Linux and macOS do")
            s = load_setup(where)
            bad = problems(s, accepting=what == "accept-log")
            for line in bad:
                print("UNSAFE  " + line, file=sys.stderr)
            if what == "check":
                for uid, who in sorted(s.AGENTS.items()):
                    print(f"asks    user {uid}, " + plain(f"in the log {who}"))
            if bad or what == "check":
                print(f"{len(bad)} things to put right" if bad else "ok: nothing unsafe was found in this setup")
                return 1 if bad else 0
            os.umask(0o077)
            if what == "accept-log":
                if answers(s.SOCKET):
                    raise Refused("a broker answers at the socket of this setup: stop it first")
                first = not read_started(started_file(s))
                head, lost = accept_log(s)
                print(f"the broker goes on with the log whose head is {head}")
                if first:
                    print("the broker had no record of its own yet, so if that is not the newest log, nobody can tell which calls ran after it")
                if lost:
                    print("\n".join([f"calls that ran and are not in it ({len(lost)}):", *(plain("  " + named([c])) for c in lost),
                                     "They are not run again under the same key, unless their tool is repeatable. Look outside at what came of each"]))
                return 0
            Broker(s).serve(lambda: print(f"broker: listening at {s.SOCKET}", flush=True))
        elif what == "pending":
            rows = waiting(where)
            print("\n".join(show(q) for q in rows) if rows else "nothing waits")
        elif what in ("approve", "deny") and rest and "--key" in options and set(options) <= {"--key", "--for"} and not (what == "deny" and "--for" in options):
            q, now = answer(where, what, rest[0], options["--key"], options.get("--for", GOOD_FOR), sure)
            told = f"signed: {what}; the request is now {now}"
            print(f"{q['id'][:12]}  {told}" if what == "approve" else show(dict(q, status=told, approvals=[])))
        elif what == "resolve" and rest and len(options) == 1 and set(options) <= {"--done", "--failed"}:
            q, (name, text) = one_of(where, rest[0]), next(iter(options.items()))
            print(plain(f"the request is now {ask(where, op='resolve', id=q['id'], **{name[2:]: text})}"))
        elif what == "status" and not rest:
            return status(where)
        elif what == "copy" and rest:
            got = ask(where, op="copy")
            os.umask(0o077)  # the home of a person may be open to the agent
            os.makedirs(rest[0], exist_ok=True)
            for name, text in dict(got["files"], **{"rules.json": json.dumps(got["rules"], indent=1)}).items():
                with open(os.path.join(rest[0], os.path.basename(name)), "x", encoding="utf-8") as fh:
                    fh.write(text)
            print(f"rules.json and the log, files: {len(got['files'])}, are in {rest[0]}\n" + plain(f"head {ask(where, op='last')['head']}"))
        else:
            print(__doc__)
            return 2
    except (Refused, keeper.KeeperError, box.ToolboxError, OSError) as err:
        print(plain(f"refused: {err}"), file=sys.stderr)  # it may be the text of whoever answers at the socket
        return 2 if what == "status" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
