"""Tests for a toolbox under rules that name their log (specs/level-3/gate/SPEC.md, "A rule names its log (25 Dec 2026)")."""
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("toolbox_log_module", os.path.join(HERE, "__init__.py"))
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)
k = t.keeper
g, sig = k.gate, k.gate._signature

SA, SB = "11" * 32, "22" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA = "agent:a", "person:ana"


def named(name):
    return {"money": {"approval": True, "approvers": [ANA], "keys": {ANA: PB}, "askers": {BOT: PA}, "stamped": True, "log": name}}


OURS, THEIRS = named("payments-2026"), named("payments-2027")  # the rules of two logs


def test_a_call_allowed_in_one_log_and_copied_into_a_log_of_another_name_is_not_run_there(tmp_path):
    ours, theirs = str(tmp_path / "2026.json"), str(tmp_path / "2027.json")
    k.init(ours)
    k.init(theirs)
    ran = []
    pay = {"pay": {"fn": lambda args: ran.append(args) or "paid", "rule": "money"}}
    here, there = t.toolbox(ours, OURS, BOT, pay, SA), t.toolbox(theirs, THEIRS, BOT, pay, SA)
    story = here.call("pay", {"n": 1}, key="x")
    assert story["status"] == "waiting" and k.load(ours)[0]["entry"]["detail"]["stamp"] == g.rule_stamp(OURS["money"])
    k.answer(ours, OURS, "approve", story["id"], ANA, secret=SB)
    k.save(theirs, k.load(ours))  # whoever can write the other file puts the two records there, every seal right
    assert here.call("pay", {"n": 1}, key="x")["status"] == "done" and ran == [{"n": 1}] and k.audit(ours, OURS)["ok"]
    for use in (lambda: there.call("pay", {"n": 1}, key="x"), lambda: there.run(story["id"]), there.run_allowed):
        with pytest.raises(t.ToolboxError):
            use()
    assert ran == [{"n": 1}] and len(k.load(theirs)) == 2
    assert k.audit(theirs, THEIRS) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}
