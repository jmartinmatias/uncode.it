"""Tests for the stamp of a rule on a request (specs/level-3/gate/SPEC.md, "A request names its rule (24 Dec 2026)")."""
import copy
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("gate_stamp_module", os.path.join(HERE, "__init__.py"))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)
sig = g._signature

SA, SB = "11" * 32, "22" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA = "agent:a", "person:ana"
T0, T1, T2 = "2026-12-24T00:00:00Z", "2026-12-24T00:00:01Z", "2026-12-24T00:00:02Z"
MONEY = {"approval": True, "approvers": [ANA], "stamped": True}
RULES = {"money": MONEY, "free": {"approval": False}}
# the same stamp in Python, TypeScript, Go, Rust and lunna
FIXED = {"approval": True, "approvers": ["person:ana", "person:bo"], "needs": 2, "check": True, "checkers": ["person:cy"],
         "keys": {"person:ana": "aa", "person:bo": "bb"}, "askers": {"agent:a": "cc"}, "stamped": True}
FIXED_STAMP = "76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae"


def why(fn):
    with pytest.raises(ValueError) as e:
        fn()
    return str(e.value)


def stamped(rules, entries):
    """A log made of these records with every seal right: only the rules can object."""
    return g._chain.build(entries)


def test_the_stamp_of_a_fixed_rule_is_the_same_in_every_language():
    assert g.rule_stamp(FIXED) == FIXED_STAMP


def test_the_stamp_is_of_what_the_gate_reads_not_of_how_it_is_written():
    plain = {"approval": True, "approvers": [ANA], "stamped": True}
    same = {"stamped": True, "approvers": (ANA,), "approval": True, "needs": 1, "check": False, "checkers": [], "keys": {}, "askers": None, "note": "ignored"}
    assert g.rule_stamp(plain) == g.rule_stamp(same)
    for other in ({**plain, "needs": 2}, {**plain, "approvers": [ANA, "person:bo"]}, {**plain, "approval": False}, {**plain, "check": True},
                  {**plain, "checkers": [ANA]}, {**plain, "keys": {ANA: PA}}, {**plain, "askers": {BOT: PA}}, {**plain, "stamped": False}):
        assert g.rule_stamp(other) != g.rule_stamp(plain)


def test_a_request_under_a_stamped_rule_carries_the_stamp_and_the_log_checks_out():
    log = g.request(RULES, (), BOT, "pay", "money", T0, {"n": 1})
    rid = g._chain.head(log)
    assert log[0]["entry"]["detail"]["stamp"] == g.rule_stamp(MONEY) == g.stamp_for(RULES, "money")
    log = g.approve(RULES, log, ANA, rid, T1)
    assert g.status(RULES, log, rid) == "allowed" and g.audit(RULES, log)["ok"]


def test_a_request_under_a_rule_without_the_flag_carries_none():
    log = g.request(RULES, (), BOT, "look", "free", T0)
    assert "stamp" not in log[0]["entry"]["detail"] and g.stamp_for(RULES, "free") is None and g.audit(RULES, log)["ok"]


@pytest.mark.parametrize("change", [
    lambda r: r.update(approval=False),
    lambda r: r.update(approvers=[ANA, BOT]),
    lambda r: r.update(needs=2, approvers=[ANA, "person:bo"]),
    lambda r: r.update(check=True),
    lambda r: r.update(keys={ANA: PA}),
    lambda r: r.pop("stamped"),
    lambda r: r.update(stamped=False),
])
def test_the_same_log_is_refused_under_a_changed_rule(change):
    log = g.request(RULES, (), BOT, "pay", "money", T0, {"n": 1})
    other = copy.deepcopy(RULES)
    change(other["money"])
    assert g.audit(other, log) == {"ok": False, "at": 0, "reason": "rule does not match its stamp"}


def test_a_change_to_another_rule_or_to_what_the_gate_does_not_read_leaves_the_log_good():
    log = g.request(RULES, (), BOT, "pay", "money", T0, {"n": 1})
    other = copy.deepcopy(RULES)
    other["free"]["approval"], other["new"], other["money"]["note"] = True, {"approval": False}, "a remark"
    assert g.audit(other, log)["ok"]


def test_a_request_without_its_stamp_or_with_another_is_refused():
    make = lambda detail: stamped(RULES, [g._record.make(BOT, "pay", "money", T0, detail)])
    assert g.audit(RULES, make({"kind": "request", "data": None})) == {"ok": False, "at": 0, "reason": "no rule stamp"}
    assert g.audit(RULES, make({"kind": "request", "data": None, "stamp": "0" * 64}))["reason"] == "rule does not match its stamp"
    assert g.audit(RULES, make({"kind": "request", "data": None, "stamp": 7}))["reason"] == "rule does not match its stamp"


def test_a_stamp_is_held_to_even_under_a_rule_that_asks_for_none():
    free = {"free": {"approval": False}}
    good = stamped(free, [g._record.make(BOT, "look", "free", T0, {"kind": "request", "data": None, "stamp": g.rule_stamp(free["free"])})])
    assert g.audit(free, good)["ok"]
    assert g.audit({"free": {"approval": True}}, good)["reason"] == "rule does not match its stamp"


def test_a_stamped_rule_is_read_strictly():
    for bad in ({"stamped": 1}, {"stamped": "yes"}, {"stamped": True, "approvers": "person:ana"}, {"stamped": True, "approvers": [1]},
                {"stamped": True, "checkers": {"a": 1}}, {"stamped": True, "keys": [PA]}, {"stamped": True, "keys": {ANA: None}}):
        assert why(lambda: g.request({"r": bad}, (), BOT, "pay", "r", T0)) == "gate: rule is not well formed"


def test_with_askers_the_asker_signs_the_stamp_too():
    rules = {"money": {**MONEY, "askers": {BOT: PA}, "keys": {ANA: PB}}}
    stamp = g.stamp_for(rules, "money")
    good = sig.sign(g.request_message(g._chain.GENESIS, BOT, "pay", "money", T0, {"n": 1}, stamp), SA)
    without = sig.sign(g.request_message(g._chain.GENESIS, BOT, "pay", "money", T0, {"n": 1}), SA)
    assert why(lambda: g.request(rules, (), BOT, "pay", "money", T0, {"n": 1}, without)) == "gate: bad signature"
    log = g.request(rules, (), BOT, "pay", "money", T0, {"n": 1}, good)
    assert g.audit(rules, log)["ok"]
    # whoever holds the log cannot move it to a changed rule by writing the new stamp in: the asker signed the old one
    other = copy.deepcopy(rules)
    other["money"]["approvers"] = [ANA, "person:eve"]
    entry = copy.deepcopy(log[0]["entry"])
    entry["detail"]["stamp"] = g.rule_stamp(other["money"])
    assert g.audit(other, log)["reason"] == "rule does not match its stamp"
    assert g.audit(other, stamped(other, [entry])) == {"ok": False, "at": 0, "reason": "bad signature"}


def test_without_askers_the_holder_of_the_log_can_restamp_and_only_a_pinned_head_tells():
    # the limit, stated in the SPEC: an unsigned request's stamp is as good as the log's head
    log = g.request(RULES, (), BOT, "pay", "money", T0, {"n": 1})
    other = copy.deepcopy(RULES)
    other["money"]["approvers"] = [ANA, "person:eve"]
    entry = copy.deepcopy(log[0]["entry"])
    entry["detail"]["stamp"] = g.rule_stamp(other["money"])
    forged = stamped(other, [entry])
    assert g.audit(other, forged)["ok"] and g._chain.head(forged) != g._chain.head(log)


# ---- a count no language reads alike (24 Dec 2026, found by comparing the stamps of 400 odd rules in Python and TypeScript) ----
def test_a_count_above_the_largest_safe_whole_number_is_refused():
    for needs in (2 ** 53, 2 ** 53 + 1, 1e20, 10 ** 30):
        for stamped in (True, False):
            rules = {"r": {"approval": True, "needs": needs, "stamped": stamped}}
            with pytest.raises(ValueError, match="rule is not well formed"):
                g.request(rules, (), "agent:a", "pay", "r", "2026-12-24T00:00:00Z", None)
    top = {"r": {"approval": True, "needs": 2 ** 53 - 1}}
    assert g.audit(top, g.request(top, (), "agent:a", "pay", "r", "2026-12-24T00:00:00Z", None))["ok"]
    # what is not a whole number still means one, as before
    assert g.rule_stamp({"needs": 2.5}) == g.rule_stamp({"needs": "2"}) == g.rule_stamp({}) != g.rule_stamp({"needs": 2.0})
    assert g.rule_stamp({"needs": 2.0}) == g.rule_stamp({"needs": 2})
