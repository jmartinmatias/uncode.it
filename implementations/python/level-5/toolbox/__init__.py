"""toolbox: an agent's tools, reachable only through the gate (specs/level-5/toolbox/SPEC.md).

A toolbox holds a set of tools for one asker (an agent) on one keeper log. Every use of a tool is
a request in that log; the tool runs only inside the keeper's `act`, so only when the gate allows
it and at most once. On top of the keeper it adds what every caller otherwise writes by hand:

  ask(tool, args, key)    one request per key: asking again gives the same request, adds nothing
  call(tool, args, key)   ask, then run if allowed; safe to repeat after a restart
  run_allowed(limit)      run everything that is allowed, at most `limit` at a time
  history()               the whole story of each call: who decided, what came back, who resolved it
                          (also `history(path, rules, who?)`, for a reader who does not hold the tools)
  stuck()                 calls left started by a process that died: a person has to look

    box = toolbox("log.json", rules, "agent:a", {
        "write_file": {"fn": write_file, "rule": "free"},
        "send_money": {"fn": send_money, "rule": "money", "attempts": 3, "wait_ms": 100},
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
# every open request in full and of a finished one its id, its rule and how it ended: not the key
# it was asked under, nor its result. So:
#   the requests of a key   are read from the request records of every file (the older files once
#                           for each process: they never change, and what was read of them is kept here);
#   where a request stands  is read from the newest file alone, which the carry record makes enough;
#   the story of one call   is read from the files between the one it was asked in and the one it ended in.
_OLD: Dict[tuple, dict] = {}  # (the log, the last stamp of an older file) -> what was read of that file
_OLD_LOCK = threading.Lock()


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


def _older_file(real: str, number: int, stamp: str) -> tuple:
    """The older file with this number, which must end at this stamp. While a roll-over is under
    way (inside the keeper's update, or after a kill half way through one) the file before the
    new one still stands at the name of the log, and `<log>.<number>` is not there yet or holds
    an earlier length: then the file at the name of the log is the one."""
    name = f"{real}.{number}"
    for file in (name, real):
        if not os.path.lexists(file):
            continue
        try:
            part = keeper.load(file, rolled=True)
        except keeper.KeeperError:
            if file == name:
                continue
            raise
        if _chain.head(part) == stamp:
            earlier = _gate.carried(part)
            if (earlier["file"] if earlier else 0) != number - 1:
                raise keeper.KeeperError(f"keeper: {file} is not file {number} of the log")
            return part
    if not os.path.lexists(name):
        raise keeper.KeeperError(f"keeper: {name} is missing: the log goes on from it")
    raise keeper.KeeperError(f"keeper: {name} does not end at the stamp the file after it names: it was changed, cut or replaced")


def _older(path: str, log) -> List[dict]:
    """What this process keeps of each older file of the log whose newest file is `log`, newest
    first: {number, stamp, keyed}. A file not read before is read now, once."""
    real = keeper._real(path)
    out, before = [], _gate.carried(log)
    while before is not None:
        mark = (real, before["from"])
        with _OLD_LOCK:
            old = _OLD.get(mark)
        if old is None:
            part = _older_file(real, before["file"], before["from"])
            earlier = _gate.carried(part)
            old = {"number": before["file"], "stamp": before["from"], "keyed": _keyed(part),
                   "before": {"file": earlier["file"], "from": earlier["from"]} if earlier else None}
            with _OLD_LOCK:
                _OLD[mark] = old
        out.append(old)
        before = old["before"]
    return out


def _with_key(path: str, log, who: str, key: str) -> List[tuple]:
    """Every request `who` asked with this key in the whole log, oldest first: (id, data, the
    number of the file it was asked in). `log` is the newest file."""
    olds = _older(path, log)
    out = []
    for old in reversed(olds):
        out.extend((rid, data, old["number"]) for rid, data in old["keyed"].get((who, key), ()))
    out.extend((rid, data, len(olds) + 1) for rid, data in _keyed(log).get((who, key), ()))
    return out


def _standing(rules, log, rid: str) -> Optional[str]:
    """Where a request stands, read from the newest file alone: the status of one that is in it,
    how one that finished in an older file ended (the carry record says), or None."""
    for q in _gate.requests(rules, log):
        if q["id"] == rid:
            return q["status"]
    before = _gate.carried(log)
    for by in (before["finished"].values() if before else ()):
        for how, ids in by.items():
            if rid in ids:
                return how
    return None


class Toolbox:
    def __init__(self, path: str, rules: Dict[str, Any], who: str, tools: Dict[str, Dict[str, Any]]):
        if not isinstance(who, str) or not who:
            raise ToolboxError("toolbox: who is the asker's name")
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
        self._path, self._rules, self._who, self._tools = path, rules, who, kept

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
        if tool not in self._tools:
            raise ToolboxError(f"toolbox: no tool {tool!r}")
        if key is not None and (not isinstance(key, str) or not key):
            raise ToolboxError("toolbox: a key is a text that is not empty")
        data = {"tool": tool, "args": args, "key": key}
        found: List[str] = []

        def change(log):
            if key is not None:  # asked again inside the lock: another process may have asked meanwhile
                _gate.requests(self._rules, log)  # the file must check out before anything is read from it
                for rid, was, _ in _with_key(self._path, log, self._who, key):
                    if was.get("tool") != tool or was.get("args") != args:
                        raise ToolboxError(f"toolbox: the key {key!r} was already used for a different call")
                    found[:] = [rid]  # the newest request with this key: a repeatable call may have been asked again
                if found:
                    return log
            try:
                new = _gate.request(self._rules, log, self._who, tool, self._tools[tool]["rule"], keeper.now(log, at), data)
            except TypeError:
                raise ToolboxError("toolbox: the args of a call must be plain data")
            found.append(_chain.head(new))
            return new

        self._guard(lambda: keeper.update(self._path, change, rules=self._rules))
        return found[0]

    # ---- running ----
    def run(self, rid: str, at: Optional[str] = None) -> dict:
        """Run one allowed request of this toolbox, through the keeper's act. Raises ToolboxError
        when the request is not this toolbox's or is not allowed."""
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
            return self._guard(lambda: keeper.act(self._path, self._rules, q["id"], lambda r: tool["fn"](r["data"]["args"]),
                                                  at, tool["attempts"], tool["wait_ms"]))
        finally:
            with _RUNNING_LOCK:
                _RUNNING.discard(mark)

    def call(self, tool: str, args: Any = None, key: Optional[str] = None, at: Optional[str] = None) -> dict:
        """Ask, then run if the gate allows it now. Gives the call's story (see history). Safe to
        repeat with the same key: a call that is done, failed, denied or left started is not run again.
        The one exception is a tool declared repeatable: a call of it that was left started (the
        process died while it ran) is closed as failed and asked once more under the same key."""
        rid = self.ask(tool, args, key, at)
        if key is not None and self._tools[tool]["repeatable"] and self._status(rid) == "started":
            rid = self._ask_again(rid, tool, args, key, at)
        if self._status(rid) == "allowed":
            self._run_if_still_allowed(rid, at)
        if key is not None:  # the file the call was asked in is known from its key: its story is read from there on
            asked = [number for found, _, number in _with_key(self._path, self._newest(), self._who, key) if found == rid]
            return self._story(rid, asked[0] if asked else None)
        return self._story(rid)

    def retry(self, key: str, at: Optional[str] = None) -> dict:
        """Ask once more after a real failure: when the newest call with this key failed and its tool
        is repeatable, file one new request under the same key, with the same tool and args, and
        give its story; the next call with the key runs it (through the gate, like any new request).
        Refused when there is no such call, the tool is not repeatable (a failure is final), or the
        newest call did not fail. Added 29 Nov 2026: until then a failed call was final for its key
        even for a repeatable tool, and a workflow waiting on it stayed where it was for ever."""
        mine = self._keyed_calls(self._newest(), key) if isinstance(key, str) and key else []
        if not mine:
            raise ToolboxError(f"toolbox: no call of this toolbox has the key {key!r}")
        tool = mine[-1][1]["tool"]
        if not self._tools[tool]["repeatable"]:
            raise ToolboxError(f"toolbox: tool {tool!r} is not repeatable: its failure is final")
        found: List[str] = []

        def change(log):
            rid, data, _ = _with_key(self._path, log, self._who, key)[-1]
            status = _standing(self._rules, log, rid)
            if status != "failed":
                raise ToolboxError(f"toolbox: the newest call with the key {key!r} is {status}, not failed")
            new = _gate.request(self._rules, log, self._who, tool, self._tools[tool]["rule"], keeper.now(log, at), data)
            found.append(_chain.head(new))
            return new

        self._guard(lambda: keeper.update(self._path, change, rules=self._rules))
        return self._story(found[0])

    def run_allowed(self, limit: int = 2, at: Optional[str] = None) -> List[dict]:
        """Run every allowed request of this toolbox, in the order they were asked, at most `limit`
        at a time. Gives their stories."""
        ids = [q["id"] for q in self._open() if q["status"] == "allowed"]

        def one(rid):
            self._run_if_still_allowed(rid, at, skip_refused=True)  # a tool whose only_if says no is left allowed, for later
            return rid

        with ThreadPoolExecutor(max_workers=_whole(limit)) as pool:
            list(pool.map(one, ids))
        return [self._story(i) for i in ids]

    # ---- reading ----
    def history(self) -> List[dict]:
        """Every call of this toolbox, oldest first: {id, who, key, tool, rule, args, status, asked_at,
        approved_by, denied_by, started_at, ended_at, result, reason, resolved_by}."""
        return [c for c in history(self._path, self._rules, self._who) if c["tool"] in self._tools]

    def story(self, key_or_id: str) -> dict:
        """One call's story, without asking or running anything: by its key (the newest request
        with that key), else by its request id or the start of one. Refused when there is none."""
        keyed = self._keyed_calls(self._newest(), key_or_id) if isinstance(key_or_id, str) and key_or_id else []
        if keyed:
            return self._story(keyed[-1][0], keyed[-1][2])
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
        return [self._story(q["id"]) for q in self._open()
                if q["status"] == "started" and keeper.running(self._path, q["id"]) is not True]

    # ---- inside ----
    def _ask_again(self, rid: str, tool: str, args: Any, key: str, at: Optional[str]) -> str:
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
            return _gate.request(self._rules, log, self._who, tool, self._tools[tool]["rule"], when, q["data"])

        self._guard(lambda: keeper.update(self._path, change, rules=self._rules))
        return self.ask(tool, args, key, at)

    def _run_if_still_allowed(self, rid: str, at: Optional[str], skip_refused: bool = False) -> None:
        """Run it, unless another process took it between the look and the run: then the keeper
        refuses, which is right, and the story says what happened. Any other refusal is passed on."""
        try:
            self.run(rid, at)
        except ToolboxError as err:
            if "not allowed" not in str(err) and "will not be run again" not in str(err) and not (skip_refused and "is refused now" in str(err)):
                raise

    def _newest(self):
        """The newest file of the log (the whole log, when it is in one file)."""
        return self._guard(lambda: keeper.load(self._path, rolled=True))

    def _open(self) -> List[dict]:
        """This toolbox's requests that are waiting, allowed or started, oldest first: every one
        of them is in the newest file."""
        return [q for q in self._guard(lambda: keeper.pending(self._path, self._rules)) if self._mine(q)]

    def _keyed_calls(self, log, key: str) -> List[tuple]:
        """This toolbox's calls with the key in the whole log, oldest first: (id, data, file number)."""
        return [c for c in self._guard(lambda: _with_key(self._path, log, self._who, key)) if isinstance(c[1].get("tool"), str) and c[1]["tool"] in self._tools]

    def _status(self, rid: str) -> str:
        log = self._newest()
        status = self._guard(lambda: _standing(self._rules, log, rid))
        if status is None:
            raise ToolboxError(f"toolbox: no request {rid[:12]} in {self._path}")
        return status

    def _story(self, rid: str, asked: Optional[int] = None) -> dict:
        """The story of one request of this toolbox. It is read from the files that hold it: from
        the newest back to the one it was asked in, or, when that file is known (`asked`, its
        number), from that one on to the one it ended in."""
        def read():
            log = keeper.load(self._path, rolled=True)
            before = _gate.carried(log)
            top = (before["file"] if before else 0) + 1
            if top == 1:
                return [log]
            stamps = {old["number"]: old["stamp"] for old in _older(self._path, log)}
            real = keeper._real(self._path)

            def has(part, kinds):
                for link in part:
                    detail = link["entry"].get("detail") if isinstance(link["entry"], dict) else None
                    if isinstance(detail, dict) and detail.get("kind") in kinds and (link["seal"] if "request" in kinds else detail.get("ref")) == rid:
                        return True
                return False

            rows = {q["id"]: q["status"] for q in _gate.requests(self._rules, log)}
            if rows.get(rid) in ("waiting", "allowed"):
                return [log]  # nothing was done to it yet, and who approved it is carried with it
            if rid not in rows and asked is not None and asked < top:
                files, number = [], asked  # it ended in an older file: from the file it was asked in to the one it ended in
                while number < top:
                    files.append(_older_file(real, number, stamps[number]))
                    if has(files[-1], ("done", "failure", "denial")):
                        return files
                    number += 1
                return files + [log]
            files, number = [log], top  # back to its start, or to the file it was asked in
            while number > 1 and number != asked and not has(files[0], ("request", "start") if rows.get(rid) == "started" else ("request",)):
                number -= 1
                files.insert(0, _older_file(real, number, stamps[number]))
            return files

        files = self._guard(read)
        stories = _stories(self._rules, files, self._who)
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


def _stories(rules: Dict[str, Any], files, who: Optional[str] = None) -> Dict[str, dict]:
    """The stories of the tool calls in these files of one log, oldest first, by request id.
    A request carried from one file to the next is told once, as it stands in the last of them."""
    out: Dict[str, dict] = {}
    for log in files:
        for q in _gate.requests(rules, log):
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


def toolbox(path: str, rules: Dict[str, Any], who: str, tools: Dict[str, Dict[str, Any]]) -> Toolbox:
    """A toolbox for `who` on the keeper log at `path` (made with the keeper's init).
    tools: {name: {"fn": function of args, "rule": rule name, "attempts": 1, "wait_ms": 0, "repeatable": False}}.
    repeatable: True says the tool may safely run more than once for one call, even at the same moment.
    only_if: a function of nothing, asked before the tool is run (not before it is asked for); it gives
    nothing or True for yes, a text (the reason) or False for no. A kept machine's only_in(...) is one."""
    return Toolbox(path, rules, who, tools)
