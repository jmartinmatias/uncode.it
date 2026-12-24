"""Tests for a kept machine under a stamped rule (specs/level-3/gate/SPEC.md, "A request names its rule (24 Dec 2026)")."""
import copy
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("kept_machine_stamp_module", os.path.join(HERE, "__init__.py"))
km = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(km)
k = km.keeper
g, sig = k.gate, k.gate._signature

SA = "11" * 32  # a test key, used nowhere else
BOT = "agent:a"
RULES = {"steps": {"approval": False, "askers": {BOT: sig.public_key(SA)}, "stamped": True}}
STATES = {"planning": {"on": {"PROPOSE": "acting"}}, "acting": {"on": {"NEXT": "planning"}}}


def machine(path, rules=RULES):
    return km.kept_machine(path, rules, BOT, "run", "planning", STATES, context={}, rule="steps", secret=SA)


def test_each_event_carries_the_stamp_and_the_machine_does_not_move_under_a_changed_rule(tmp_path):
    path = str(tmp_path / "log.json")
    k.init(path)
    m = machine(path)
    assert m.send("PROPOSE") and m.send("NEXT")
    asks = [link["entry"]["detail"] for link in k.load(path) if link["entry"]["detail"]["kind"] == "request"]
    assert [a["stamp"] for a in asks] == [g.rule_stamp(RULES["steps"])] * 2 and k.audit(path, RULES)["ok"]
    other = copy.deepcopy(RULES)
    other["steps"]["approval"] = True
    before = k.load(path)
    with pytest.raises(km.KeptMachineError):
        machine(path, other).send("PROPOSE")
    assert k.load(path) == before
