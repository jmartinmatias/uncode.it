"""kept-machine: a state machine that is where it was after a restart (specs/level-5/kept-machine/SPEC.md).

A state machine (level 3) whose every accepted event is recorded in a keeper log (level 4),
with the state and the context it led to. Nothing else holds the machine's state: a new process
that opens the same log finds the machine where the last one left it. A refused event writes
nothing. With a key, sending the same event again after a restart is not sending it twice.

    m = kept_machine("log.json", rules, "agent:a", "run-1", "planning", {
        "planning": {"on": {"PROPOSE": "acting", "FINISH": "done"}},
        "acting": {"on": {"NEXT": {"target": "planning", "action": lambda c, p: c.update(step=c["step"] + 1)}}},
        "done": {},
    }, context={"step": 0}, rule="free")
    m.send("PROPOSE")          # Ok("acting"), and it is on disk
    m.state(), m.context()     # read from the log: ("acting", {"step": 0})

The context must be plain data: it is written to the log after every accepted event.
"""
import copy
import importlib.util
import os
import threading
from typing import Any, Callable, Dict, List, Optional

__all__ = ["KeptMachineError", "KeptMachine", "kept_machine", "keeper"]


def _load(name: str, *parts: str):
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), *parts))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


keeper = _load("kept_machine_keeper", "..", "..", "level-4", "keeper", "__init__.py")
_sm = _load("kept_machine_state_machine", "..", "..", "level-3", "state-machine", "__init__.py")
_gate, _chain = keeper.gate, keeper._chain
_ok, _err = _sm.ok, _sm.err


class KeptMachineError(Exception):
    """A use of a kept machine that is refused, with the reason."""


# ---- a log in several files (7 Dec 2026; SPEC.md, "A log in several files") ----
# A keeper's log may go on in a new file. That file starts with a carry record, and a step of a
# machine is a finished request, of which the carry record holds no result. It holds instead, of
# each request that ended in the file before it, its id, who asked, the machine and the key (26 Dec
# 2026; in a log from before that day, for each machine its last step and how many there are, and
# under each key every request of any file before). So a machine is read from the newest file, from
# the carry records the older ones start with (the keeper's _Past), and whole from at most the one
# older file they name: for where it is, that of its last step; for an event under a key, that of
# the step recorded under the key.
# (the last stamp of the file it ended in, or the name of the file where no record tells it; the id of a finished
# request) -> the step it is ((who, machine), its record), or None for no step. (26 Dec 2026) By the id alone
# two logs in one process that begin alike were taken for one.
_SEEN: Dict[tuple, Any] = {}
_SEEN_LOCK = threading.Lock()


def _steps(links) -> dict:
    """What the records of one file say of kept machines, a machine being (who, name). A step
    counts in the file it was done in. The steps of a file are taken in the order the gate gives
    its requests: those carried into it first, then those asked in it.
      last    {machine: the record of its last step done here}
      count   {machine: how many steps were done here}
      keys    {(machine, key): (event, payload)}: the first step done here under each key
      done    {request id: (machine, its record)}: every step done here"""
    asked: Dict[str, tuple] = {}
    before = _gate.carried(links)
    carried = {}
    for row in (before["open"] if before else ()):
        if isinstance(row.get("data"), dict) and isinstance(row["data"].get("machine"), str) and isinstance(row.get("id"), str) and "who" in row and "when" in row:
            carried[row["id"]] = ((row["who"], row["data"]["machine"]), row["data"], row["when"])
    out: dict = {"last": {}, "count": {}, "keys": {}, "done": {}}
    done: Dict[str, Any] = {}
    for link in links:
        entry = link.get("entry") if isinstance(link, dict) else None
        detail = entry.get("detail") if isinstance(entry, dict) else None
        if not isinstance(detail, dict):
            continue
        if detail.get("kind") == "request":
            data = detail.get("data")
            if isinstance(data, dict) and isinstance(data.get("machine"), str):
                asked[link["seal"]] = ((entry.get("who"), data["machine"]), data, entry.get("when"))
        elif detail.get("kind") == "done" and (detail.get("ref") in asked or detail.get("ref") in carried):
            done[detail["ref"]] = detail.get("result")
    for rid, (machine, data, when) in list(carried.items()) + list(asked.items()):
        if rid not in done:
            continue
        snap = done[rid] if isinstance(done[rid], dict) else {}
        record = {"id": rid, "n": data.get("n"), "event": data.get("event"), "payload": data.get("payload"),
                  "key": data.get("key"), "when": when, "state": snap.get("state"), "context": snap.get("context")}
        out["count"][machine] = out["count"].get(machine, 0) + 1
        if isinstance(data.get("key"), str):
            out["keys"].setdefault((machine, data["key"]), (data.get("event"), data.get("payload")))
        out["last"][machine] = record
        out["done"][rid] = (machine, record)
    return out


def _seen(path: str, log, rid: str, number: int, past, older: Optional[Dict[int, tuple]] = None) -> Optional[tuple]:
    """The step a finished request is, ((who, machine), its record), or None when it is no step
    of a machine: read from the older file the carry record of `log` says it ended in. Read once
    for each process: a finished request does not change."""
    at = (past.stamp(log, number) or f"{keeper._real(path)}.{number}", rid)
    with _SEEN_LOCK:
        if at in _SEEN:
            return copy.deepcopy(_SEEN[at])
    step = _steps(past.older_file(log, number, older))["done"].get(rid)
    with _SEEN_LOCK:
        _SEEN[at] = step
    return copy.deepcopy(step)


class KeptMachine:
    def __init__(self, path: str, rules: Dict[str, Any], who: str, name: str, initial: str, states: Dict[str, Any],
                 context: Optional[dict] = None, rule: str = "free", secret: Optional[str] = None):
        if not isinstance(who, str) or not who or not isinstance(name, str) or not name:
            raise KeptMachineError("kept-machine: who is the owner's name and name is the machine's")
        if rule not in rules:
            raise KeptMachineError(f"kept-machine: the rules do not have the rule {rule!r}")
        if rules[rule].get("approval") or rules[rule].get("check"):
            raise KeptMachineError(f"kept-machine: the rule {rule!r} waits for a person; a machine's own steps cannot")
        if secret is not None:
            try:
                keeper._signature.public_key(secret)
            except ValueError:
                raise KeptMachineError("kept-machine: that is not a signing key")
        self._path, self._rules, self._who, self._name, self._rule, self._secret = path, rules, who, name, rule, secret
        self._initial, self._states, self._context = initial, states, copy.deepcopy(context if context is not None else {})
        try:
            _sm.state_machine(initial, states, copy.deepcopy(self._context))  # refuse a bad table now, not at the first event
        except Exception as err:
            raise KeptMachineError(f"kept-machine: {err}")

    # ---- reading ----
    def _records(self, files) -> List[dict]:
        """This machine's recorded events, oldest first, from the requests of every file of the log."""
        rows: Dict[str, dict] = {}
        results = {}
        for log in files:
            for q in _gate.requests(self._rules, log):
                rows[q["id"]] = q  # a request carried on is told again by each file, as it stood at that file's end
            for link in log:
                detail = link["entry"].get("detail") if isinstance(link["entry"], dict) else None
                if isinstance(detail, dict) and detail.get("kind") == "done":
                    results[detail.get("ref")] = detail.get("result")
        out = []
        for q in rows.values():
            d = q.get("data")
            if q["who"] == self._who and isinstance(d, dict) and d.get("machine") == self._name and q["status"] == "done":
                snap = results.get(q["id"]) or {}
                out.append({"id": q["id"], "n": d.get("n"), "event": d.get("event"), "payload": d.get("payload"),
                            "key": d.get("key"), "when": q["when"], "state": snap.get("state"), "context": snap.get("context")})
        return out

    def _last(self, log, past, steps: Optional[dict] = None, older: Optional[Dict[int, tuple]] = None) -> Optional[dict]:
        """The last recorded event of this machine, or None: the last step done in the newest
        file `log`, or else the last one a carry record names, read from the one older file it is in."""
        _gate.requests(self._rules, log)  # the file must check out before anything is read from it
        me = (self._who, self._name)
        steps = steps if steps is not None else _steps(log)
        if me in steps["last"]:
            return steps["last"][me]
        held = past.last_step(log, self._who, self._name)
        if held is None:
            return None
        rid, number = held
        step = _seen(self._path, log, rid, number, past, older)
        if step is None or step[0] != me:
            raise keeper.KeeperError(f"keeper: {keeper._real(self._path)}.{number} does not hold the step {rid[:12]} "
                                     f"the carry record names as the last of a machine")
        return step[1]

    def _under(self, log, steps: dict, key: str, past, older: Optional[Dict[int, tuple]] = None) -> Optional[tuple]:
        """The first event of this machine recorded under the key, (event, payload), or None: from
        the older files the carry records name under the key, one for each request they name, and
        then from the newest file."""
        me = (self._who, self._name)
        for rid, number in past.keyed(log, self._who, key):
            step = _seen(self._path, log, rid, number, past, older)
            if step is not None and step[0] == me:
                return (step[1]["event"], step[1]["payload"])
        return steps["keys"].get((me, key))

    def _machine(self, last: Optional[dict]):
        """The machine as the log says it is: at the last recorded event, or at the start."""
        saved = {"state": last["state"], "context": last["context"]} if last else None
        try:
            return _sm.state_machine(self._initial, self._states, copy.deepcopy(self._context), saved)
        except Exception as err:
            raise KeptMachineError(f"kept-machine: the log holds a state this table does not have: {err}")

    def _now(self):
        return self._machine(self._guard(lambda: self._last(keeper.load(self._path, rolled=True), keeper._Past(self._path))))

    def state(self) -> str:
        return self._now().state()

    def context(self) -> dict:
        return copy.deepcopy(self._now().context())

    def can(self, event: str, payload: Any = None) -> bool:
        return self._now().can(event, payload)

    def only_in(self, *states: str) -> Callable[[], Optional[str]]:
        """A check for a toolbox tool's only_if: yes while the machine is in one of these states,
        otherwise the reason. Read from the log each time it is asked."""
        def check() -> Optional[str]:
            now = self.state()
            return None if now in states else f"{self._name!r} is in {now!r}, not in {' or '.join(repr(s) for s in states)}"
        return check

    def events(self) -> List[dict]:
        """Every accepted event, oldest first: {id, n, event, payload, key, when, state, context}."""
        return self._guard(lambda: self._records(keeper.parts(self._path)))  # every file: this is the whole history

    # ---- sending ----
    def send(self, event: str, payload: Any = None, key: Optional[str] = None, at: Optional[str] = None):
        """Send an event. Ok(new state) when accepted, and then it is recorded in the log before
        this returns; Err(reason) when refused, and then nothing is written. With a key, an event
        already recorded under that key is not sent again: Ok(the state the machine is in)."""
        if key is not None and (not isinstance(key, str) or not key):
            raise KeptMachineError("kept-machine: a key is a text that is not empty")
        out: List[Any] = []
        older: Dict[int, tuple] = {}  # the older files this one call has read: none is read twice
        past = keeper._Past(self._path)

        def change(log):
            steps = _steps(log)
            machine = self._machine(self._last(log, past, steps, older))
            me = (self._who, self._name)
            if key is not None:
                was = self._under(log, steps, key, past, older)
                if was is not None:
                    # compared as the seals see them, as the TypeScript and Go ones do (24 Dec 2026: a
                    # tuple comes back from the log as a list, so the same call made again was refused)
                    if was[0] != event or not keeper._same(was[1], payload):
                        raise KeptMachineError(f"kept-machine: the key {key!r} was already used for a different event")
                    out.append(_ok(machine.state()))
                    return log
            result = machine.send(event, payload)
            if not result:
                out.append(result)
                return log
            data = {"machine": self._name, "n": past.steps(log, self._who, self._name) + steps["count"].get(me, 0), "event": event, "payload": payload, "key": key}
            snapshot = {"state": machine.state(), "context": machine.context()}
            try:
                when = keeper.now(log, at)
                log = _gate.request(self._rules, log, self._who, "event", self._rule, when, data,
                                    keeper.sign_request(log, self._who, "event", self._rule, when, data, self._secret, self._rules))
                rid = _chain.head(log)
                log = _gate.start(self._rules, log, rid, when)
                log = _gate.done(self._rules, log, rid, when, snapshot)
            except TypeError:
                raise KeptMachineError("kept-machine: the payload and the context must be plain data")
            out.append(result)
            return log

        self._guard(lambda: keeper.update(self._path, change, rules=self._rules))
        return out[0]

    def send_outcome(self, story: dict, events: Dict[str, str], payload: Any = None, at: Optional[str] = None):
        """Send the event that matches how a tool call stands: events maps a status of the call
        (done, failed, denied, waiting, allowed, started) to an event of this machine. A status
        with no event sends nothing and gives None. The payload, if any, goes with the event as in
        send (the reason of a failure, say). The event is keyed by the call and its status,
        so the same outcome is sent once however often this is called, also after a restart.
        Otherwise as send: Ok(state) when accepted or already sent, Err(reason) when refused."""
        try:
            rid, status = story["id"], story["status"]
        except (TypeError, KeyError):
            raise KeptMachineError("kept-machine: an outcome is a call's story: it has an id and a status")
        event = events.get(status)
        if event is None:
            return None
        return self.send(event, payload, f"outcome:{rid}:{status}", at)

    @staticmethod
    def _guard(call):
        try:
            return call()
        except (keeper.KeeperError, ValueError) as err:
            raise KeptMachineError(str(err))


def kept_machine(path: str, rules: Dict[str, Any], who: str, name: str, initial: str, states: Dict[str, Any],
                 context: Optional[dict] = None, rule: str = "free", secret: Optional[str] = None) -> KeptMachine:
    """A state machine named `name`, owned by `who`, kept in the keeper log at `path`.
    `rule` names a rule that needs no approval; each accepted event is recorded under it.
    secret: the owner's signing key; each event's request is then signed, which a rule that
    lists askers demands (13 Dec 2026)."""
    return KeptMachine(path, rules, who, name, initial, states, context, rule, secret)
