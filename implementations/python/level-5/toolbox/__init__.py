"""toolbox: an agent's tools, reachable only through the gate (specs/level-5/toolbox/SPEC.md).

A toolbox holds a set of tools for one asker (an agent) on one keeper log. Every use of a tool is
a request in that log; the tool runs only inside the keeper's `act`, so only when the gate allows
it and, unless the tool asks for more tries or is declared repeatable, once. On top of the keeper it adds what every caller otherwise writes by hand:

  ask(tool, args, key)    one request per key: asking again gives the same request, adds nothing
  call(tool, args, key)   ask, then run if allowed; safe to repeat after a restart
  run_allowed(limit)      run everything that is allowed, at most `limit` at a time
  history()               the whole story of each call: who decided, what came back, who resolved it
                          (also `history(path, rules, who?)`, for a reader who does not hold the tools)
  stuck()                 calls left started by a process that died: a person has to look

    box = toolbox("log.json", rules, "agent:a", {
        "write_file": {"fn": write_file, "rule": "free"},
        "read_rate": {"fn": read_rate, "rule": "free", "attempts": 3, "wait_ms": 100},   # reading again harms nothing
        "send_money": {"fn": send_money, "rule": "money"},   # one try: a payment that failed may still have gone out
    })
    box.call("write_file", {"path": "a.txt", "text": "hi"}, key="step-1")   # {'status': 'done', ...}
    box.call("send_money", {"to": "bob", "amount": 10}, key="step-2")       # {'status': 'waiting', ...}

A tool is a function of one argument, the `args` given to `ask`, which must be plain data.
"""
import importlib.util
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Optional

__all__ = ["timeline", "ToolboxError", "Toolbox", "toolbox", "history", "keeper"]

_spec = importlib.util.spec_from_file_location(
    "toolbox_keeper",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "level-4", "keeper", "__init__.py"))
keeper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(keeper)
_gate, _chain = keeper.gate, keeper._chain


class ToolboxError(Exception):
    """A use of the toolbox that is refused, with the reason."""


def _whole(n: Any) -> int:
    """A whole number of at least 1; anything else is 1."""
    try:
        if isinstance(n, bool) or n != n or n < 1 or n == float("inf"):
            return 1
        return int(n)
    except (TypeError, ValueError, OverflowError):
        return 1


LEFT_STARTED = "left started with no outcome; the tool is repeatable, so the call was asked again"
# Requests this process is running right now. A started request in here is alive, not left behind,
# so it is never asked again from this process, whichever toolbox or thread looks at it.
_RUNNING: set = set()
_RUNNING_LOCK = threading.Lock()

# ---- a log in several files (7 Dec 2026; SPEC.md, "A log in several files") ----
# A keeper's log may go on in a new file. The newest file starts with a carry record that holds
# every open request in full; of a finished one its id, its rule and how it ended; and, under who
# asked and the key, every finished request that was asked with a key, with the number of the
# file it ended in. So, from the newest file alone:
#   the requests of a key   are those the carry record names under it, those it carries open,
#                           and those asked in the newest file;
#   where a request stands  is in the newest file, which the carry record makes enough.
# What the carry record does not hold of a finished call (its args, when it started and ended,
# its result) is read from the one older file the carry record names, and from the files before
# that one only when the call was started in one file and ended in a later one.
_ASKED: Dict[str, Any] = {}  # the id of a finished request -> the data it was asked with (an id is a stamp: it names one request)
_ASKED_LOCK = threading.Lock()


class _Seen:
    """What one call of the toolbox has in hand of the log (7 Dec 2026, evening), so that within
    the call no file is read from disk and checked a second time when nothing was written to it
    in between. Until then one call read and checked the newest file 4 to 6 times.
      log     the newest file: as this call loaded it, or as the last locked operation of this
              call (the keeper's update) saw or left it. Dropped when anything went wrong, and
              before code of the caller runs (a tool, an only_if): what comes after reads again.
      rows    the gate's requests of that very file, worked out once.
      older   the older files this call has read, by number. A file with a number is not written
              again; where the stamp it must end at is known, it is compared again at each use.
    It lives as long as the one call and is handed down by it; nothing of it is kept after."""
    __slots__ = ("log", "_rows", "older")

    def __init__(self):
        self.log: Any = None
        self._rows: Optional[list] = None
        self.older: Dict[int, tuple] = {}

    def put(self, log, rows: Optional[list] = None) -> None:
        if log is not self.log:
            self.log, self._rows = log, None
        if rows is not None:
            self._rows = rows

    def drop(self) -> None:
        self.log, self._rows = None, None
        self.older.clear()

    def rows(self, rules) -> list:
        if self._rows is None:
            self._rows = _gate.requests(rules, self.log)
        return self._rows


def _keyed(links) -> Dict[tuple, list]:
    """The requests asked with a key in these records: {(who, key): [(id, data), ...]}, oldest first."""
    out: Dict[tuple, list] = {}
    for link in links:
        entry = link.get("entry") if isinstance(link, dict) else None
        detail = entry.get("detail") if isinstance(entry, dict) else None
        if not isinstance(detail, dict) or detail.get("kind") != "request":
            continue
        data = detail.get("data")
        if isinstance(data, dict) and isinstance(data.get("key"), str):
            out.setdefault((entry.get("who"), data["key"]), []).append((link["seal"], data))
    return out


def _older_file(real: str, number: int, stamp: Optional[str], older: Optional[Dict[int, tuple]] = None) -> tuple:
    """The older file with this number. When the stamp it must end at is known (the file after it
    names it), it is checked. While a roll-over is under way (inside the keeper's update, or
    after a kill half way through one) the file before the new one still stands at the name of
    the log, and `<log>.<number>` is not there yet or holds an earlier length: then the file at
    the name of the log is the one. `older` holds the files one call has read already (see
    _Seen): one of them is given again when it ends at the stamp, and what is read is put in."""
    if older is not None and number in older and (stamp is None or _chain.head(older[number]) == stamp):
        return older[number]
    part = _read_older(real, number, stamp)
    if older is not None:
        older[number] = part
    return part


def _read_older(real: str, number: int, stamp: Optional[str]) -> tuple:
    held = keeper._rolling(real, number)  # inside a roll-over: the full file the keeper has just read and checked
    if held is not None and stamp is not None and _chain.head(held) == stamp:
        return held
    name = f"{real}.{number}"
    for file in ((name, real) if stamp is not None else (name,)):
        if not os.path.lexists(file):
            continue
        try:
            part = keeper.load(file, rolled=True)
        except keeper.KeeperError:
            if file == name and stamp is not None:
                continue
            raise
        if stamp is None or _chain.head(part) == stamp:
            earlier = _gate.carried(part)
            if (earlier["file"] if earlier else 0) != number - 1:
                raise keeper.KeeperError(f"keeper: {file} is not file {number} of the log")
            return part
    if not os.path.lexists(name):
        raise keeper.KeeperError(f"keeper: {name} is missing: the log goes on from it")
    raise keeper.KeeperError(f"keeper: {name} does not end at the stamp the file after it names: it was changed, cut or replaced")


def _file(path: str, log, number: int, older: Optional[Dict[int, tuple]] = None) -> tuple:
    """The older file with this number, of the log whose newest file is `log`. The file just
    before the newest must end at the stamp the carry record names; an older one is read as the
    keeper's `find` reads it, by its name and its own head."""
    before = _gate.carried(log)
    return _older_file(keeper._real(path), number, before["from"] if before["file"] == number else None, older)


def _held(part, rid: str) -> Optional[dict]:
    """The request with this id as one file holds it: {data}, from its request record or from
    the carry record that carried it in; None when the file does not hold it."""
    for link in part:
        if link["seal"] == rid and isinstance(link["entry"].get("detail"), dict) and link["entry"]["detail"].get("kind") == "request":
            return {"data": link["entry"]["detail"].get("data")}
    before = _gate.carried(part)
    for row in (before["open"] if before else ()):
        if row["id"] == rid:
            return {"data": row["data"]}
    return None


def _asked(path: str, log, rid: str, number: int, older: Optional[Dict[int, tuple]] = None) -> Any:
    """The data a finished request was asked with, read from the file the carry record says it
    ended in. Read once for each process: a finished request does not change."""
    with _ASKED_LOCK:
        if rid in _ASKED:
            return _ASKED[rid]
    held = _held(_file(path, log, number, older), rid)
    if held is None:
        raise keeper.KeeperError(f"keeper: {keeper._real(path)}.{number} does not hold the request {rid[:12]} the carry record names under a key")
    with _ASKED_LOCK:
        _ASKED[rid] = held["data"]
    return held["data"]


def _ended_in(log, who: str, key: str) -> List[list]:
    """What the carry record of the newest file names under this asker and key: [[id, file], ...]."""
    before = _gate.carried(log)
    return list(before["keys"].get(who, {}).get(key, ())) if before else []


def _with_key(path: str, log, who: str, key: str, older: Optional[Dict[int, tuple]] = None) -> List[tuple]:
    """Every request `who` asked with this key in the whole log: (id, data, the number of the
    older file it ended in, or None when it is in the newest file). `log` is the newest file.
    First those that ended in older files, in the order they ended; then those carried open;
    then those asked in the newest file. That is the order they were asked in whenever a later
    request of a key did not end in an earlier file than an earlier one, which the toolbox never
    writes: it asks again under a key only when the request before it has ended."""
    out = [(rid, _asked(path, log, rid, number, older), number) for rid, number in _ended_in(log, who, key)]
    before = _gate.carried(log)
    for row in (before["open"] if before else ()):
        if row["who"] == who and isinstance(row["data"], dict) and isinstance(row["data"].get("key"), str) and row["data"]["key"] == key:
            out.append((row["id"], row["data"], None))
    out.extend((rid, data, None) for rid, data in _keyed(log).get((who, key), ()))
    return out


def _standing(rules, log, rid: str, rows: Optional[list] = None) -> Optional[str]:
    """Where a request stands, read from the newest file alone: the status of one that is in it,
    how one that finished in an older file ended (the carry record says), or None. `rows` are
    the gate's requests of `log`, when the caller has them already."""
    for q in (rows if rows is not None else _gate.requests(rules, log)):
        if q["id"] == rid:
            return q["status"]
    before = _gate.carried(log)
    for by in (before["finished"].values() if before else ()):
        for how, ids in by.items():
            if rid in ids:
                return how
    return None


class Toolbox:
    def __init__(self, path: str, rules: Dict[str, Any], who: str, tools: Dict[str, Dict[str, Any]], secret: Optional[str] = None):
        if not isinstance(who, str) or not who:
            raise ToolboxError("toolbox: who is the asker's name")
        if secret is not None:
            try:
                keeper._signature.public_key(secret)
            except ValueError:
                raise ToolboxError("toolbox: that is not a signing key")
        kept: Dict[str, Dict[str, Any]] = {}
        for name, tool in (tools or {}).items():
            if not isinstance(tool, dict) or not callable(tool.get("fn")):
                raise ToolboxError(f"toolbox: tool {name!r} needs a function: {{'fn': ..., 'rule': ...}}")
            unknown = sorted(set(tool) - {"fn", "rule", "attempts", "wait_ms", "repeatable", "only_if"})
            if unknown:
                # Until 25 Nov 2026 an option it did not know was dropped without a word: "wait" for "wait_ms" gave no wait.
                raise ToolboxError(f"toolbox: tool {name!r} has the unknown option {unknown[0]!r}; the options are fn, rule, attempts, wait_ms, repeatable, only_if")
            if tool.get("rule") not in rules:
                raise ToolboxError(f"toolbox: tool {name!r} names the rule {tool.get('rule')!r}, which the rules do not have")
            kept[name] = {"fn": tool["fn"], "rule": tool["rule"], "attempts": _whole(tool.get("attempts", 1)),
                          "wait_ms": tool.get("wait_ms", 0), "repeatable": tool.get("repeatable") is True, "only_if": tool.get("only_if")}
            if kept[name]["only_if"] is not None and not callable(kept[name]["only_if"]):
                raise ToolboxError(f"toolbox: tool {name!r}: only_if is a function that says whether the tool may be used now")
        self._path, self._rules, self._who, self._tools, self._secret = path, rules, who, kept, secret

    def _request(self, log, tool: str, when: str, data: Any):
        """One request of this toolbox added to the log, signed by its asker when the toolbox
        holds a key: for this place, the head of the log as it is now, inside the lock."""
        rule = self._tools[tool]["rule"]
        return _gate.request(self._rules, log, self._who, tool, rule, when, data,
                             keeper.sign_request(log, self._who, tool, rule, when, data, self._secret, self._rules))

    # ---- asking ----
    def _refuse_unless_now(self, tool: str) -> None:
        """The tool's only_if is asked before the tool is run. It gives nothing or True for yes; a
        text (the reason) or False for no. Asking is not its business: the gate's rules govern that."""
        check = self._tools[tool]["only_if"]
        if check is None:
            return
        answer = check()
        if answer is None or answer is True:
            return
        reason = answer if isinstance(answer, str) and answer else "its only_if says no"
        raise ToolboxError(f"toolbox: tool {tool!r} is refused now: {reason}")

    def _mine(self, q: dict) -> bool:
        return q["who"] == self._who and isinstance(q.get("data"), dict) and q["data"].get("tool") in self._tools

    def ask(self, tool: str, args: Any = None, key: Optional[str] = None, at: Optional[str] = None) -> str:
        """Record a request to use a tool and return its id. With a key, asking again with the same
        key gives the request that is already there and writes nothing. A key used for a different
        tool or different args is refused."""
        return self._ask(tool, args, key, at, _Seen())

    def _ask(self, tool: str, args: Any, key: Optional[str], at: Optional[str], seen: _Seen) -> str:
        """ask. The file its one locked operation saw or wrote is left in `seen`."""
        if tool not in self._tools:
            raise ToolboxError(f"toolbox: no tool {tool!r}")
        if key is not None and (not isinstance(key, str) or not key):
            raise ToolboxError("toolbox: a key is a text that is not empty")
        data = {"tool": tool, "args": args, "key": key}
        found: List[str] = []
        checked: List[Any] = []

        def change(log):
            if key is not None:  # asked again inside the lock: another process may have asked meanwhile
                rows = _gate.requests(self._rules, log)  # the file must check out before anything is read from it
                checked[:] = [log, rows]
                for rid, was, _ in _with_key(self._path, log, self._who, key, seen.older):
                    if was.get("tool") != tool or was.get("args") != args:
                        raise ToolboxError(f"toolbox: the key {key!r} was already used for a different call")
                    found[:] = [rid]  # the newest request with this key: a repeatable call may have been asked again
                if found:
                    return log
            try:
                new = self._request(log, tool, keeper.now(log, at), data)
            except TypeError:
                raise ToolboxError("toolbox: the args of a call must be plain data")
            found.append(_chain.head(new))
            return new

        log = self._locked(change, seen)
        if checked and checked[0] is log:  # nothing was written: the requests of the file are worked out already
            seen.put(log, checked[1])
        return found[0]

    def _locked(self, change, seen: _Seen):
        """One locked operation of the keeper. The file it saw or wrote is left in `seen`;
        nothing is left there when it failed."""
        seen.log = seen._rows = None
        try:
            log = self._guard(lambda: keeper.update(self._path, change, rules=self._rules))
        except BaseException:
            seen.drop()
            raise
        seen.put(log)
        return log

    # ---- running ----
    def run(self, rid: str, at: Optional[str] = None) -> dict:
        """Run one allowed request of this toolbox, through the keeper's act. Raises ToolboxError
        when the request is not this toolbox's or is not allowed."""
        return self._run(rid, at, _Seen())

    def _run(self, rid: str, at: Optional[str], seen: _Seen, q: Optional[dict] = None) -> dict:
        """run. `q` is the request, when the caller has just read it. The file the save of the
        outcome left is put in `seen`; when the run is refused or fails, `seen` holds nothing."""
        seen.drop()  # code of the caller runs from here (only_if, the tool), and the log is written
        if q is None:
            q = self._guard(lambda: keeper.find(self._path, self._rules, rid))
        if not self._mine(q):
            raise ToolboxError("toolbox: that request is not one of this toolbox's")
        tool = self._tools[q["data"]["tool"]]
        if q["status"] == "allowed":
            self._refuse_unless_now(q["data"]["tool"])  # before it starts: the request stays allowed, an approval is not used up
        mark = (os.path.abspath(self._path), q["id"])
        with _RUNNING_LOCK:
            _RUNNING.add(mark)
        try:
            outcome, log = self._guard(lambda: keeper._act(self._path, self._rules, q["id"], lambda r: tool["fn"](r["data"]["args"]),
                                                           at, tool["attempts"], tool["wait_ms"]))
            seen.put(log)
            return outcome
        finally:
            with _RUNNING_LOCK:
                _RUNNING.discard(mark)

    def call(self, tool: str, args: Any = None, key: Optional[str] = None, at: Optional[str] = None) -> dict:
        """Ask, then run if the gate allows it now. Gives the call's story (see history). Safe to
        repeat with the same key: a call that is done, failed, denied or left started is not run again.
        The one exception is a tool declared repeatable: a call of it that was left started (the
        process died while it ran) is closed as failed and asked once more under the same key."""
        seen = _Seen()  # what this call has read: each file is read from disk once for each locked operation, not more
        rid = self._ask(tool, args, key, at, seen)
        if key is not None and self._tools[tool]["repeatable"] and self._status(rid, seen) == "started":
            rid = self._ask_again(rid, tool, args, key, at, seen)
        if self._status(rid, seen) == "allowed":
            q = next((row for row in self._rows(seen) if row["id"] == rid), None)
            self._run_if_still_allowed(rid, at, seen=seen, q=q)
        return self._story(rid, key, seen)  # with its key, the file a finished call ended in is known from the carry record

    def retry(self, key: str, at: Optional[str] = None) -> dict:
        """Ask once more after a real failure: when the newest call with this key failed and its tool
        is repeatable, file one new request under the same key, with the same tool and args, and
        give its story; the next call with the key runs it (through the gate, like any new request).
        Refused when there is no such call, the tool is not repeatable (a failure is final), or the
        newest call did not fail. Added 29 Nov 2026: until then a failed call was final for its key
        even for a repeatable tool, and a workflow waiting on it stayed where it was for ever."""
        seen = _Seen()
        mine = self._keyed_calls(self._newest(seen), key, seen) if isinstance(key, str) and key else []
        if not mine:
            raise ToolboxError(f"toolbox: no call of this toolbox has the key {key!r}")
        tool = mine[-1][1]["tool"]
        if not self._tools[tool]["repeatable"]:
            raise ToolboxError(f"toolbox: tool {tool!r} is not repeatable: its failure is final")
        found: List[str] = []

        def change(log):
            rid, data, _ = _with_key(self._path, log, self._who, key, seen.older)[-1]
            status = _standing(self._rules, log, rid)
            if status != "failed":
                raise ToolboxError(f"toolbox: the newest call with the key {key!r} is {status}, not failed")
            new = self._request(log, tool, keeper.now(log, at), data)
            found.append(_chain.head(new))
            return new

        self._locked(change, seen)
        return self._story(found[0], None, seen)

    def run_allowed(self, limit: int = 2, at: Optional[str] = None) -> List[dict]:
        """Run every allowed request of this toolbox, in the order they were asked, at most `limit`
        at a time. Gives their stories."""
        allowed = [q for q in self._open(_Seen()) if q["status"] == "allowed"]
        ids = [q["id"] for q in allowed]

        def one(q):
            # The request as the one look above found it: whether it is still allowed is asked
            # again under the lock, by the keeper's act, as it always was.
            self._run_if_still_allowed(q["id"], at, skip_refused=True, seen=_Seen(), q=q)  # a tool whose only_if says no is left allowed, for later
            return q["id"]

        with ThreadPoolExecutor(max_workers=_whole(limit)) as pool:
            list(pool.map(one, allowed))
        seen = _Seen()  # the stories are told from one read of the files, after everything has run
        return [self._story(i, None, seen) for i in ids]

    # ---- reading ----
    def history(self) -> List[dict]:
        """Every call of this toolbox, oldest first: {id, who, key, tool, rule, args, status, asked_at,
        approved_by, denied_by, started_at, ended_at, result, reason, resolved_by}."""
        return [c for c in history(self._path, self._rules, self._who) if c["tool"] in self._tools]

    def story(self, key_or_id: str) -> dict:
        """One call's story, without asking or running anything: by its key (the newest request
        with that key), else by its request id or the start of one. Refused when there is none."""
        seen = _Seen()
        keyed = self._keyed_calls(self._newest(seen), key_or_id, seen) if isinstance(key_or_id, str) and key_or_id else []
        if keyed:
            return self._story(keyed[-1][0], key_or_id, seen)
        found = [s for s in self.history() if key_or_id and s["id"].startswith(key_or_id)]
        if len(found) != 1:
            raise ToolboxError(f"toolbox: {'no' if not found else 'more than one'} call of this toolbox has the key or id {key_or_id!r}")
        return found[0]

    def stuck(self) -> List[dict]:
        """Calls left started with no outcome: the process died while the tool ran. They are not
        run again; a person finds out what happened and calls the keeper's resolve. (A call of a
        repeatable tool with a key is asked again by the next call with that key instead.)
        A call that a live process on this machine is running right now is not listed: it is
        busy, not stuck (keeper.running). Until 29 Nov 2026 it was, and two programs on one log
        raised false "a person has to look" alarms about each other's calls."""
        seen = _Seen()
        return [self._story(q["id"], None, seen) for q in self._open(seen)
                if q["status"] == "started" and keeper.running(self._path, q["id"]) is not True]

    # ---- inside ----
    def _ask_again(self, rid: str, tool: str, args: Any, key: str, at: Optional[str], seen: Optional[_Seen] = None) -> str:
        """A call of a repeatable tool was left started: close it as failed and ask once more under
        the same key, in one write. If someone else got there first, nothing is written."""
        def change(log):
            q = next((r for r in _gate.requests(self._rules, log) if r["id"] == rid), None)
            with _RUNNING_LOCK:
                alive = (os.path.abspath(self._path), rid) in _RUNNING
            alive = alive or keeper.running(self._path, rid) is True  # another live program is running it
            if q is None or q["status"] != "started" or alive:  # (None: it has ended, and an older file holds it)
                return log
            self._refuse_unless_now(tool)
            when = keeper.now(log, at)
            log = _gate.fail(self._rules, log, rid, when, LEFT_STARTED)
            return self._request(log, tool, when, q["data"])

        seen = seen if seen is not None else _Seen()
        self._locked(change, seen)
        return self._ask(tool, args, key, at, seen)

    def _run_if_still_allowed(self, rid: str, at: Optional[str], skip_refused: bool = False, seen: Optional[_Seen] = None,
                              q: Optional[dict] = None) -> None:
        """Run it, unless another process took it between the look and the run: then the keeper
        refuses, which is right, and the story says what happened. Any other refusal is passed on."""
        try:
            self._run(rid, at, seen if seen is not None else _Seen(), q)
        except ToolboxError as err:
            if "not allowed" not in str(err) and "will not be run again" not in str(err) and not (skip_refused and "is refused now" in str(err)):
                raise

    def _newest(self, seen: Optional[_Seen] = None):
        """The newest file of the log (the whole log, when it is in one file): the one this call
        has in hand, or else read from disk now, once."""
        seen = seen if seen is not None else _Seen()
        if seen.log is None:
            seen.put(self._guard(lambda: keeper.load(self._path, rolled=True)))
        return seen.log

    def _rows(self, seen: _Seen) -> List[dict]:
        """The gate's requests of the newest file, worked out once for each file a call has in hand."""
        self._newest(seen)
        return self._guard(lambda: keeper._gate(lambda: seen.rows(self._rules)))

    def _open(self, seen: Optional[_Seen] = None) -> List[dict]:
        """This toolbox's requests that are waiting, allowed or started, oldest first: every one
        of them is in the newest file."""
        return [q for q in self._rows(seen if seen is not None else _Seen()) if q["status"] in keeper.OPEN and self._mine(q)]

    def _keyed_calls(self, log, key: str, seen: Optional[_Seen] = None) -> List[tuple]:
        """This toolbox's calls with the key in the whole log, oldest first: (id, data, file number or None)."""
        return [c for c in self._guard(lambda: _with_key(self._path, log, self._who, key, seen.older if seen is not None else None)) if isinstance(c[1].get("tool"), str) and c[1]["tool"] in self._tools]

    def _status(self, rid: str, seen: Optional[_Seen] = None) -> str:
        seen = seen if seen is not None else _Seen()
        log, rows = self._newest(seen), self._rows(seen)
        status = self._guard(lambda: _standing(self._rules, log, rid, rows))
        if status is None:
            raise ToolboxError(f"toolbox: no request {rid[:12]} in {self._path}")
        return status

    def _story(self, rid: str, key: Optional[str] = None, seen: Optional[_Seen] = None) -> dict:
        """The story of one request of this toolbox. It is read from the files that hold it. One
        that is in the newest file and was not started is read from that file alone. One that
        ended in an older file is read from that file, which the carry record names under its
        key; without a key, by going back from the newest file. Either way the files before are
        read only as far back as its start, or its request when it never started."""
        seen = seen if seen is not None else _Seen()

        def read():
            log = self._newest(seen)
            before = _gate.carried(log)
            top = (before["file"] if before else 0) + 1
            if top == 1:
                return [log]
            real = keeper._real(self._path)

            def told(part):
                """Whether this file says how the request began: its request, its start or its denial."""
                for link in part:
                    detail = link["entry"].get("detail") if isinstance(link["entry"], dict) else None
                    if not isinstance(detail, dict):
                        continue
                    if (detail.get("kind") == "request" and link["seal"] == rid) or (detail.get("kind") in ("start", "denial") and detail.get("ref") == rid):
                        return True
                return False

            rows = {q["id"]: q["status"] for q in seen.rows(self._rules)}
            if rows.get(rid) in ("waiting", "allowed"):
                return [log]  # nothing was done to it yet, and who approved it is carried with it
            files, number = [log], top
            if rid not in rows and key is not None:
                ended = [n for found, n in _ended_in(log, self._who, key) if found == rid]
                if ended:  # it ended in an older file, and the carry record says which
                    files, number = [_file(self._path, log, ended[0], seen.older)], ended[0]
            while number > 1 and not told(files[0]):
                number -= 1
                files.insert(0, _older_file(real, number, _gate.carried(files[0])["from"], seen.older))
            return files

        files = self._guard(read)
        stories = _stories(self._rules, files, self._who, (seen.log, seen.rows(self._rules)))
        if rid not in stories:
            raise ToolboxError(f"toolbox: no request {rid[:12]} of this toolbox in {self._path}")
        return stories[rid]

    @staticmethod
    def _guard(call: Callable[[], Any]) -> Any:
        try:
            return call()
        except (keeper.KeeperError, ValueError) as err:
            raise ToolboxError(str(err))


def history(path: str, rules: Dict[str, Any], who: Optional[str] = None) -> List[dict]:
    """The story of every tool call in the log, oldest first, or of one asker's calls. For
    whoever reads the log without holding the tools: a reviewer, a report, another program."""
    guard = Toolbox._guard
    files = guard(lambda: keeper.parts(path))  # every file: this is the whole history
    return list(guard(lambda: _stories(rules, files, who)).values())


def _stories(rules: Dict[str, Any], files, who: Optional[str] = None, known: Optional[tuple] = None) -> Dict[str, dict]:
    """The stories of the tool calls in these files of one log, oldest first, by request id.
    A request carried from one file to the next is told once, as it stands in the last of them.
    `known` is (a file, the gate's requests of it), when the caller has worked them out already."""
    out: Dict[str, dict] = {}
    for log in files:
        for q in (known[1] if known is not None and log is known[0] else _gate.requests(rules, log)):
            if isinstance(q.get("data"), dict) and isinstance(q["data"].get("tool"), str) and who in (None, q["who"]):
                kept = out.get(q["id"], {"denied_by": None, "started_at": None, "ended_at": None, "result": None,
                                         "reason": None, "resolved_by": None})
                out[q["id"]] = {"id": q["id"], "who": q["who"], "key": q["data"].get("key"), "tool": q["data"]["tool"], "rule": q["rule"],
                                "args": q["data"].get("args"), "status": q["status"], "asked_at": q["when"],
                                "approved_by": list(q["approvals"]), "denied_by": kept["denied_by"], "started_at": kept["started_at"],
                                "ended_at": kept["ended_at"], "result": kept["result"], "reason": kept["reason"],
                                "resolved_by": kept["resolved_by"]}
        _tell(out, log)
    return out


def _tell(out: Dict[str, dict], log) -> None:
    """Add to the stories what the records of one file say of them."""
    for link in log:
        entry = link["entry"]
        detail = entry.get("detail") if isinstance(entry, dict) else None
        story = out.get(detail.get("ref")) if isinstance(detail, dict) else None
        if story is None:
            continue
        kind = detail.get("kind")
        if kind == "denial":
            story["denied_by"] = entry["who"]
        elif kind == "start":
            story["started_at"] = entry["when"]
        elif kind == "done":
            story["ended_at"], story["result"] = entry["when"], detail.get("result")
            if isinstance(story["result"], dict) and set(story["result"]) == {"resolved_by", "found"}:
                story["resolved_by"] = story["result"]["resolved_by"]
        elif kind == "failure":
            story["ended_at"], story["reason"] = entry["when"], detail.get("reason")
            reason = story["reason"] or ""
            if reason.startswith("resolved by ") and ": " in reason:
                story["resolved_by"] = reason[len("resolved by "):].split(": ", 1)[0]


def timeline(path: str, rules: Dict[str, Any]) -> List[dict]:
    """Everything that happened, in the order it was written: tool calls and the moves of kept
    machines on one list. Each item has `when`, `who` (who wrote it), `kind` and `id` (the request it
    is about), and, by kind:
      asked     a tool call was asked for: tool, key, rule
      approved, denied, checked (with passed)    a person answered it: tool, key
      started, done (with result), failed (with reason)    the call was carried out: tool, key
      resolved  a person said how a call left started ended: tool, key, done or failed
      moved     a kept machine accepted an event: machine, event, state
      request   a request that is neither (a slip taken in, a plain request): what, rule
    Added 29 Nov 2026: the second, third and fourth outside users each wrote this by hand."""
    log = [link for part in Toolbox._guard(lambda: keeper.parts(path)) for link in part]  # every file; a carry record tells nothing
    calls: Dict[str, dict] = {}
    moves: Dict[str, dict] = {}
    out: List[dict] = []
    for link in log:
        e = link["entry"]
        d = e.get("detail") if isinstance(e, dict) else None
        if not isinstance(d, dict):
            continue
        kind = d.get("kind")
        if kind == "request":
            data, rid = d.get("data"), link["seal"]
            if isinstance(data, dict) and isinstance(data.get("tool"), str):
                calls[rid] = {"tool": data["tool"], "key": data.get("key")}
                out.append({"when": e["when"], "who": e["who"], "kind": "asked", "id": rid, "tool": data["tool"],
                            "key": data.get("key"), "rule": e["rule"]})
            elif isinstance(data, dict) and isinstance(data.get("machine"), str):
                moves[rid] = {"machine": data["machine"], "event": data.get("event")}
            else:
                out.append({"when": e["when"], "who": e["who"], "kind": "request", "id": rid, "what": e["what"], "rule": e["rule"]})
            continue
        ref = d.get("ref")
        if ref in moves:
            if kind == "done":
                result = d.get("result") if isinstance(d.get("result"), dict) else {}
                out.append({"when": e["when"], "who": e["who"], "kind": "moved", "id": ref, "machine": moves[ref]["machine"],
                            "event": moves[ref]["event"], "state": result.get("state")})
            continue
        item = {"when": e["when"], "who": e["who"], "id": ref}
        if ref in calls:
            item.update(calls[ref])
        if kind in ("approval", "denial"):
            item["kind"] = "approved" if kind == "approval" else "denied"
        elif kind == "check":
            item["kind"], item["passed"] = "checked", d.get("passed")
        elif kind == "start":
            item["kind"] = "started"
        elif kind == "done":
            result = d.get("result")
            if isinstance(result, dict) and set(result) == {"resolved_by", "found"}:
                item["kind"], item["done"] = "resolved", result["found"]
            else:
                item["kind"], item["result"] = "done", result
        elif kind == "failure":
            reason = d.get("reason") or ""
            if reason.startswith("resolved by ") and ": " in reason:
                item["kind"], item["failed"] = "resolved", reason.split(": ", 1)[1]
            else:
                item["kind"], item["reason"] = "failed", reason
        else:
            continue
        out.append(item)
    return out


def toolbox(path: str, rules: Dict[str, Any], who: str, tools: Dict[str, Dict[str, Any]], secret: Optional[str] = None) -> Toolbox:
    """A toolbox for `who` on the keeper log at `path` (made with the keeper's init).
    tools: {name: {"fn": function of args, "rule": rule name, "attempts": 1, "wait_ms": 0, "repeatable": False}}.
    repeatable: True says the tool may safely run more than once for one call, even at the same moment.
    only_if: a function of nothing, asked before the tool is run (not before it is asked for); it gives
    nothing or True for yes, a text (the reason) or False for no. A kept machine's only_in(...) is one.
    secret: the asker's own signing key. Every request the toolbox files is then signed with it,
    which a rule that lists askers demands (13 Dec 2026)."""
    return Toolbox(path, rules, who, tools, secret)
