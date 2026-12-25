"""Tests for the `kept-machine` level 5 brick."""
import importlib.util
import os
import subprocess
import sys
import threading

import pytest



def _read(path):
    """The text of a file, closed at once (until 29 Nov 2026 the tests left it to the collector)."""
    with open(path) as fh:
        return fh.read()


def _write(path, text):
    """Write a file and close it at once."""
    with open(path, "w") as fh:
        fh.write(text)

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("kept_machine_module", os.path.join(HERE, "__init__.py"))
km = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(km)
k = km.keeper

RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}
STATES = {
    "planning": {"on": {"PROPOSE": "acting", "FINISH": "done"}},
    "acting": {"on": {
        "OK": {"target": "acting", "action": lambda c, p: c.update(fails=0)},
        "FAIL": {"target": "acting", "guard": lambda c, p: c["fails"] < 2, "action": lambda c, p: c.update(fails=c["fails"] + 1)},
        "NEXT": {"target": "planning", "action": lambda c, p: c.update(step=c["step"] + 1, last=p)},
    }},
    "done": {},
}


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def machine(path, who="agent:a", name="run"):
    return km.kept_machine(path, RULES, who, name, "planning", STATES, context={"step": 0, "fails": 0}, rule="free")


# ---- kept_last_record_is_where_the_machine_is, kept_stopped_and_resumed_is_the_same_log ----
def test_rule_a_new_process_finds_the_machine_where_it_was(path):
    m = machine(path)
    assert m.state() == "planning" and m.context() == {"step": 0, "fails": 0}
    assert m.send("PROPOSE") and m.send("FAIL") and m.send("NEXT", {"note": "x"})
    again = machine(path)  # nothing is carried over but the log
    assert again.state() == "planning" and again.context() == {"step": 1, "fails": 1, "last": {"note": "x"}}
    assert again.send("PROPOSE") and machine(path).state() == "acting"


def test_an_event_sent_again_with_a_tuple_in_its_payload_is_the_same_event(path):
    # 24 Dec 2026: the log gives a tuple back as a list, and the two were compared with ==. The same
    # event sent again under its key was refused as "already used for a different event".
    m = machine(path)
    assert m.send("PROPOSE", {"size": (3, 4)}, key="a")
    size = len(k.load(path))
    for again in ({"size": (3, 4)}, {"size": [3, 4]}):
        assert m.send("PROPOSE", again, key="a").value == "acting" and len(k.load(path)) == size
    with pytest.raises(km.KeptMachineError, match="already used for a different event"):
        m.send("PROPOSE", {"size": [3, 4.5]}, key="a")


def test_rule_stopping_anywhere_gives_the_same_log_as_not_stopping(tmp_path):
    events = [("PROPOSE", None), ("FAIL", None), ("nope", None), ("FAIL", None), ("FAIL", None), ("OK", None), ("NEXT", 7), ("FINISH", None)]
    logs = []
    for stops in ([], [3], [1, 2, 5], list(range(len(events)))):
        p = str(tmp_path / ("log-%d.json" % len(logs)))
        k.init(p)
        m = machine(p)
        for i, (event, payload) in enumerate(events):
            if i in stops:
                m = machine(p)  # a restart
            m.send(event, payload, at="2026-11-25T10:00:%02dZ" % i)
        logs.append(k.load(p))
    assert all(log == logs[0] for log in logs) and machine(str(tmp_path / "log-0.json")).state() == "done"


# ---- kept_refused_event_records_nothing, kept_at_most_one_record_per_event ----
def test_rule_a_refused_event_writes_nothing(path):
    m = machine(path)
    before = k.load(path)
    for event in ("NEXT", "nope", "OK"):
        r = m.send(event)
        assert not r and k.load(path) == before
    m.send("PROPOSE")
    m.send("FAIL")
    m.send("FAIL")
    size = len(k.load(path))
    assert not m.send("FAIL") and len(k.load(path)) == size  # the guard says no the third time
    assert [e["event"] for e in m.events()] == ["PROPOSE", "FAIL", "FAIL"] and [e["n"] for e in m.events()] == [0, 1, 2]
    assert m.events()[-1]["state"] == "acting" and m.events()[-1]["context"]["fails"] == 2


# ---- kept_key_twice_is_once ----
def test_rule_an_event_sent_again_with_its_key_is_not_sent_twice(path):
    m = machine(path)
    m.send("PROPOSE")
    assert m.send("FAIL", key="call-7")
    size = len(k.load(path))
    again = machine(path).send("FAIL", key="call-7")  # after a restart, the same outcome is reported again
    assert again and len(k.load(path)) == size and m.context()["fails"] == 1
    with pytest.raises(km.KeptMachineError, match="different event"):
        m.send("OK", key="call-7")


def test_can_agrees_with_send_and_two_machines_do_not_mix(path):
    a, b = machine(path, name="run-a"), machine(path, name="run-b")
    assert a.can("PROPOSE") and not a.can("NEXT")
    a.send("PROPOSE")
    assert a.state() == "acting" and b.state() == "planning"
    other = machine(path, who="agent:b", name="run-a")
    assert other.state() == "planning"
    assert k.audit(path, RULES)["ok"] and k.pending(path, RULES) == []


def test_a_restart_in_another_process(tmp_path):
    work = str(tmp_path)
    program = """
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("kmod", sys.argv[1]); kmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(kmod)
log = os.path.join(sys.argv[2], "log.json")
if not os.path.exists(log):
    kmod.keeper.init(log)
m = kmod.kept_machine(log, {"free": {"approval": False}}, "agent:a", "run", "a", {"a": {"on": {"GO": "b"}}, "b": {"on": {"GO": "c"}}, "c": {}}, rule="free")
m.send("GO")
print(m.state())
"""
    run = lambda: subprocess.run([sys.executable, "-B", "-c", program, os.path.join(HERE, "__init__.py"), work],
                                 capture_output=True, text=True).stdout.strip()
    assert [run(), run(), run()] == ["b", "c", "c"]


def test_two_processes_sending_at_once_lose_no_event(path):
    counter = {"count": {"on": {"TICK": {"target": "count", "action": lambda c, p: c.update(n=c["n"] + 1)}}}}
    make = lambda: km.kept_machine(path, RULES, "agent:a", "counter", "count", counter, context={"n": 0}, rule="free")
    threads = [threading.Thread(target=lambda: [make().send("TICK") for _ in range(5)]) for _ in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert make().context() == {"n": 20} and len(make().events()) == 20


def test_what_a_kept_machine_refuses(path, tmp_path):
    with pytest.raises(km.KeptMachineError, match="rules do not have"):
        km.kept_machine(path, RULES, "agent:a", "m", "planning", STATES, rule="nope")
    with pytest.raises(km.KeptMachineError, match="waits for a person"):
        km.kept_machine(path, RULES, "agent:a", "m", "planning", STATES, rule="money")
    with pytest.raises(km.KeptMachineError):
        km.kept_machine(path, RULES, "agent:a", "m", "no-such-state", STATES, rule="free")
    with pytest.raises(km.KeptMachineError, match="name"):
        km.kept_machine(path, RULES, "agent:a", "", "planning", STATES, rule="free")
    m = machine(path)
    with pytest.raises(km.KeptMachineError, match="plain data"):
        m.send("PROPOSE", {1, 2})
    with pytest.raises(km.KeptMachineError, match="key"):
        m.send("PROPOSE", key="")
    with pytest.raises(km.KeptMachineError, match="cannot read a log"):
        machine(str(tmp_path / "missing.json")).state()
    m.send("PROPOSE")
    smaller = km.kept_machine(path, RULES, "agent:a", "run", "planning", {"planning": {}}, rule="free")
    with pytest.raises(km.KeptMachineError, match="does not have"):
        smaller.state()


# ---- the log is the same in every language ----
def test_shared_head_the_same_events_give_the_same_log_in_every_language(path):
    t = ["2026-11-25T10:00:0%dZ" % i for i in range(6)]
    m = machine(path)
    assert m.send("PROPOSE", at=t[0]) and m.send("FAIL", key="c1", at=t[1]) and m.send("FAIL", key="c1", at=t[2])
    assert m.send("NEXT", {"note": "x"}, at=t[3]) and not m.send("nope", at=t[4])
    assert m.context() == {"step": 1, "fails": 1, "last": {"note": "x"}}
    fixture = os.path.join(HERE, "..", "..", "..", "..", "specs", "level-5", "kept-machine", "fixture-head.txt")
    assert k._chain.head(k.load(path)) == _read(fixture).strip()


def test_shared_head_without_a_payload_as_in_go(path):
    # Go's guards and actions see the context only, so this run sends no payload: the head all three languages share.
    t = ["2026-11-25T10:00:0%dZ" % i for i in range(6)]
    m = machine(path)
    assert m.send("PROPOSE", at=t[0]) and m.send("FAIL", key="c1", at=t[1]) and m.send("FAIL", key="c1", at=t[2])
    assert m.send("NEXT", at=t[3]) and not m.send("nope", at=t[4])
    assert m.context() == {"step": 1, "fails": 1, "last": None}
    fixture = os.path.join(HERE, "..", "..", "..", "..", "specs", "level-5", "kept-machine", "fixture-head-plain.txt")
    assert k._chain.head(k.load(path)) == _read(fixture).strip()


# ---- a tool bound to a stage of the workflow ----
def test_only_in_says_yes_in_its_states_and_the_reason_elsewhere(path):
    m = machine(path)
    acting = m.only_in("acting")
    assert acting() == "'run' is in 'planning', not in 'acting'" and m.only_in("planning", "done")() is None
    m.send("PROPOSE")
    assert acting() is None and m.only_in("planning", "done")() == "'run' is in 'acting', not in 'planning' or 'done'"


def test_a_tool_bound_to_a_stage_runs_only_there_and_a_restart_keeps_the_binding(path):
    spec = importlib.util.spec_from_file_location("toolbox_for_kept_machine", os.path.join(HERE, "..", "toolbox", "__init__.py"))
    tb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tb)
    ran = []

    def box():  # as after a restart: a new machine and a new toolbox, both read from the log
        m = machine(path)
        return m, tb.toolbox(path, RULES, "agent:a", {"act": {"fn": lambda a: ran.append(a) or "ok", "rule": "free", "only_if": m.only_in("acting")}})

    m, tools = box()
    size = len(k.load(path))
    with pytest.raises(tb.ToolboxError, match="'act' is refused now: 'run' is in 'planning', not in 'acting'"):
        tools.call("act", 1, key="a1")
    assert len(k.load(path)) == size + 1 and ran == [] and tools.story("a1")["status"] == "allowed"  # asked, not started
    m.send("PROPOSE")
    m, tools = box()
    assert tools.call("act", 1, key="a1")["status"] == "done" and ran == [1]
    m.send("NEXT")
    m, tools = box()
    assert tools.call("act", 1, key="a1")["status"] == "done" and ran == [1]  # a finished call is still read in a later stage
    with pytest.raises(tb.ToolboxError, match="is refused now"):
        tools.call("act", 2, key="a2")


# ---- a tool's outcome moves the workflow (kept_key_twice_is_once put to use) ----
def test_send_outcome_sends_the_matching_event_once(path):
    m = machine(path)
    on = {"done": "PROPOSE", "failed": "FINISH"}
    story = {"id": "abc123", "status": "done"}
    assert m.send_outcome({"id": "abc123", "status": "started"}, on) is None and m.events() == []  # nothing to say yet
    assert m.send_outcome(story, on).value == "acting"
    size = len(k.load(path))
    assert m.send_outcome(story, on).value == "acting" and machine(path).send_outcome(story, on)  # again, and after a restart
    assert len(k.load(path)) == size and [e["event"] for e in m.events()] == ["PROPOSE"]
    assert m.events()[0]["key"] == "outcome:abc123:done"
    refused = m.send_outcome({"id": "other", "status": "done"}, on)  # PROPOSE is not accepted in 'acting'
    assert not refused and len(k.load(path)) == size
    with pytest.raises(km.KeptMachineError, match="an id and a status"):
        m.send_outcome({"status": "done"}, on)
    m.send("NEXT", {"note": "x"})
    assert m.send_outcome({"id": "p2", "status": "failed"}, on, "the tool said: no route").value == "done"
    assert m.events()[-1]["payload"] == "the tool said: no route"  # the payload goes with the event, as in send


def test_a_tool_and_its_outcome_survive_a_death_between_the_two(path):
    spec = importlib.util.spec_from_file_location("toolbox_for_outcomes", os.path.join(HERE, "..", "toolbox", "__init__.py"))
    tb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tb)
    ran = []

    def step():  # one run of a program: call the tool, then tell the workflow how it went
        m = machine(path)
        box = tb.toolbox(path, RULES, "agent:a", {"plan": {"fn": lambda a: ran.append(a) or "ok", "rule": "free"}})
        story = box.call("plan", 1, key="plan-1")
        return m, story

    m, story = step()           # the tool ran; the program dies here, before the event
    assert story["status"] == "done" and m.state() == "planning"
    m, story = step()           # the restart: the tool is not run again, the event is sent
    assert m.send_outcome(story, {"done": "PROPOSE"}).value == "acting" and ran == [1]
    m, story = step()           # and a third run changes nothing
    size = len(k.load(path))
    assert m.send_outcome(story, {"done": "PROPOSE"}).value == "acting" and len(k.load(path)) == size and ran == [1]
