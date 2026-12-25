"""Tests for a kept machine under a rule that names its log (specs/level-3/gate/SPEC.md, "A rule names its log (25 Dec 2026)")."""
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("kept_machine_log_module", os.path.join(HERE, "__init__.py"))
km = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(km)
k = km.keeper
g, sig = k.gate, k.gate._signature

SA = "11" * 32  # a test key, used nowhere else
BOT = "agent:a"
STATES = {"planning": {"on": {"PROPOSE": "acting"}}, "acting": {"on": {"NEXT": "planning"}}}


def named(name):
    return {"steps": {"approval": False, "askers": {BOT: sig.public_key(SA)}, "stamped": True, "log": name}}


OURS, THEIRS = named("run-1"), named("run-2")  # the rules of two logs


def machine(path, rules):
    return km.kept_machine(path, rules, BOT, "run", "planning", STATES, context={}, rule="steps", secret=SA)


def test_a_machine_does_not_stand_where_events_copied_from_a_log_of_another_name_put_it(tmp_path):
    ours, theirs = str(tmp_path / "1.json"), str(tmp_path / "2.json")
    k.init(ours)
    k.init(theirs)
    here, there = machine(ours, OURS), machine(theirs, THEIRS)
    assert here.send("PROPOSE") and here.state() == "acting" and there.state() == "planning"
    assert k.load(ours)[0]["entry"]["detail"]["stamp"] == g.rule_stamp(OURS["steps"]) and k.audit(ours, OURS)["ok"]
    k.save(theirs, k.load(ours))  # whoever can write the other file puts the event there, every seal right
    for use in (there.state, lambda: there.send("NEXT")):
        with pytest.raises(km.KeptMachineError):
            use()
    assert len(k.load(theirs)) == 3 and k.audit(theirs, THEIRS) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}
