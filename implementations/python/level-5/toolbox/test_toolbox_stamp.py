"""Tests for a toolbox under stamped rules (specs/level-3/gate/SPEC.md, "A request names its rule (24 Dec 2026)")."""
import copy
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("toolbox_stamp_module", os.path.join(HERE, "__init__.py"))
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)
k = t.keeper
g, sig = k.gate, k.gate._signature

SA = "11" * 32  # a test key, used nowhere else
BOT = "agent:a"
RULES = {"signed": {"approval": False, "askers": {BOT: sig.public_key(SA)}, "stamped": True}, "plain": {"approval": False, "stamped": True}}


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def test_every_request_of_the_toolbox_carries_the_stamp_and_a_signed_one_signs_it(path):
    ran = []
    note = lambda args: ran.append(args) or {"did": args}
    b = t.toolbox(path, RULES, BOT, {"a": {"fn": note, "rule": "signed"}, "b": {"fn": note, "rule": "plain"}}, SA)
    assert b.call("a", {"n": 1}, key="x")["status"] == "done" and b.call("b", {"n": 2}, key="y")["status"] == "done"
    asks = [link["entry"] for link in k.load(path) if link["entry"]["detail"]["kind"] == "request"]
    assert [e["detail"]["stamp"] for e in asks] == [g.rule_stamp(RULES[e["rule"]]) for e in asks] and len(asks) == 2
    assert k.audit(path, RULES)["ok"] and ran == [{"n": 1}, {"n": 2}]
    other = copy.deepcopy(RULES)
    other["plain"]["approval"] = True
    assert k.audit(path, other)["reason"] == "rule does not match its stamp"
    # a toolbox handed the changed rules reads a log it must not trust: it runs nothing
    with pytest.raises(t.ToolboxError):
        t.toolbox(path, other, BOT, {"a": {"fn": note, "rule": "signed"}, "b": {"fn": note, "rule": "plain"}}, SA).call("a", {"n": 3}, key="z")
    assert ran == [{"n": 1}, {"n": 2}]
