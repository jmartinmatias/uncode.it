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


class KeptMachine:
    def __init__(self, path: str, rules: Dict[str, Any], who: str, name: str, initial: str, states: Dict[str, Any],
                 context: Optional[dict] = None, rule: str = "free"):
        if not isinstance(who, str) or not who or not isinstance(name, str) or not name:
            raise KeptMachineError("kept-machine: who is the owner's name and name is the machine's")
        if rule not in rules:
            raise KeptMachineError(f"kept-machine: the rules do not have the rule {rule!r}")
        if rules[rule].get("approval") or rules[rule].get("check"):
            raise KeptMachineError(f"kept-machine: the rule {rule!r} waits for a person; a machine's own steps cannot")
        self._path, self._rules, self._who, self._name, self._rule = path, rules, who, name, rule
        self._initial, self._states, self._context = initial, states, copy.deepcopy(context if context is not None else {})
        try:
            _sm.state_machine(initial, states, copy.deepcopy(self._context))  # refuse a bad table now, not at the first event
        except Exception as err:
            raise KeptMachineError(f"kept-machine: {err}")

    # ---- reading ----
    def _records(self, log) -> List[dict]:
        """This machine's recorded events, oldest first, from the log's requests."""
        out = []
        for q in _gate.requests(self._rules, log):
            d = q.get("data")
            if q["who"] == self._who and isinstance(d, dict) and d.get("machine") == self._name and q["status"] == "done":
                out.append({"id": q["id"], "n": d.get("n"), "event": d.get("event"), "payload": d.get("payload"),
                            "key": d.get("key"), "when": q["when"]})
        results = {}
        for link in log:
            detail = link["entry"].get("detail") if isinstance(link["entry"], dict) else None
            if isinstance(detail, dict) and detail.get("kind") == "done":
                results[detail.get("ref")] = detail.get("result")
        for r in out:
            snap = results.get(r["id"]) or {}
            r["state"], r["context"] = snap.get("state"), snap.get("context")
        return out

    def _machine(self, records: List[dict]):
        """The machine as the log says it is: at the last recorded event, or at the start."""
        saved = {"state": records[-1]["state"], "context": records[-1]["context"]} if records else None
        try:
            return _sm.state_machine(self._initial, self._states, copy.deepcopy(self._context), saved)
        except Exception as err:
            raise KeptMachineError(f"kept-machine: the log holds a state this table does not have: {err}")

    def _now(self):
        return self._machine(self._records(self._guard(lambda: keeper.load(self._path))))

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
        return self._records(self._guard(lambda: keeper.load(self._path)))

    # ---- sending ----
    def send(self, event: str, payload: Any = None, key: Optional[str] = None, at: Optional[str] = None):
        """Send an event. Ok(new state) when accepted, and then it is recorded in the log before
        this returns; Err(reason) when refused, and then nothing is written. With a key, an event
        already recorded under that key is not sent again: Ok(the state the machine is in)."""
        if key is not None and (not isinstance(key, str) or not key):
            raise KeptMachineError("kept-machine: a key is a text that is not empty")
        out: List[Any] = []

        def change(log):
            records = self._records(log)
            machine = self._machine(records)
            if key is not None:
                for r in records:
                    if r["key"] == key:
                        if r["event"] != event or r["payload"] != payload:
                            raise KeptMachineError(f"kept-machine: the key {key!r} was already used for a different event")
                        out.append(_ok(machine.state()))
                        return log
            result = machine.send(event, payload)
            if not result:
                out.append(result)
                return log
            data = {"machine": self._name, "n": len(records), "event": event, "payload": payload, "key": key}
            snapshot = {"state": machine.state(), "context": machine.context()}
            try:
                when = keeper.now(log, at)
                log = _gate.request(self._rules, log, self._who, "event", self._rule, when, data)
                rid = _chain.head(log)
                log = _gate.start(self._rules, log, rid, when)
                log = _gate.done(self._rules, log, rid, when, snapshot)
            except TypeError:
                raise KeptMachineError("kept-machine: the payload and the context must be plain data")
            out.append(result)
            return log

        self._guard(lambda: keeper.update(self._path, change))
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
                 context: Optional[dict] = None, rule: str = "free") -> KeptMachine:
    """A state machine named `name`, owned by `who`, kept in the keeper log at `path`.
    `rule` names a rule that needs no approval; each accepted event is recorded under it."""
    return KeptMachine(path, rules, who, name, initial, states, context, rule)
