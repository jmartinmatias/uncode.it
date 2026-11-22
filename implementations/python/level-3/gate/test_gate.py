"""Tests for the `gate` Level-3 primitive."""

import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location("gate_module", os.path.join(os.path.dirname(__file__), "__init__.py"))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)
record, chain = g._record, g._chain

RULES = {"refunds-over-50": {"approval": True, "approvers": ["person:ana", "person:ben"]},
         "refunds-under-50": {"approval": False, "approvers": []},
         "delete-account": {"approval": True, "approvers": []}}
BOT = "agent:support-1"
A1 = g.request(RULES, (), BOT, "refund order 1042", "refunds-under-50", "2026-11-22T10:00:00Z", {"amount": 12.5})
SMALL = chain.head(A1)
A2 = g.done(RULES, A1, SMALL, "2026-11-22T10:00:01Z")
A3 = g.request(RULES, A2, BOT, "refund order 1043", "refunds-over-50", "2026-11-22T10:01:00Z", {"amount": 80})
BIG = chain.head(A3)
A4 = g.approve(RULES, A3, "person:ana", BIG, "2026-11-22T10:05:00Z")
A5 = g.done(RULES, A4, BIG, "2026-11-22T10:05:01Z")
T = "2026-11-22T10:06:00Z"
OK = {"ok": True, "at": -1, "reason": ""}


def why(fn):
    with pytest.raises(ValueError) as e:
        fn()
    return str(e.value)


def test_shared_vectors():
    assert chain.head(A5) == "4e139733498607a455f33d558511f1a1ba323b8a644c81357a4c01a017d3864f" and BIG == "38e7b62611f954362340a647867974ff795a649109b0a707194483be7ac10898"


def test_the_whole_log_passes_the_audit():
    assert g.audit(RULES, A5) == OK and g.audit(RULES, ()) == OK


def test_statuses_along_the_way():
    assert g.status(RULES, A1, SMALL) == "allowed" and g.status(RULES, A2, SMALL) == "done"
    assert [g.status(RULES, l, BIG) for l in (A3, A4, A5)] == ["waiting", "allowed", "done"]
    assert g.status(RULES, A3, "nope") == "unknown"


def test_waiting_means_it_cannot_run():
    assert why(lambda: g.done(RULES, A3, BIG, "2026-11-22T10:02:00Z")) == "gate: not allowed"


def test_nobody_approves_their_own_request():
    assert why(lambda: g.approve(RULES, A3, BOT, BIG, "2026-11-22T10:02:00Z")) == "gate: self approval"


def test_only_a_listed_approver_counts():
    assert why(lambda: g.approve(RULES, A3, "person:eve", BIG, "2026-11-22T10:02:00Z")) == "gate: not an approver"


def test_an_empty_approver_list_means_anyone_else():
    l = g.request(RULES, (), BOT, "delete account 7", "delete-account", "2026-11-22T10:00:00Z")
    assert g.status(RULES, g.approve(RULES, l, "person:eve", chain.head(l), "2026-11-22T10:00:05Z"), chain.head(l)) == "allowed"
    assert why(lambda: g.approve(RULES, l, BOT, chain.head(l), "2026-11-22T10:00:05Z")) == "gate: self approval"


def test_a_denial_is_final():
    l = g.deny(RULES, A3, "person:ben", BIG, "2026-11-22T10:02:00Z")
    assert g.status(RULES, l, BIG) == "denied"
    assert why(lambda: g.done(RULES, l, BIG, "2026-11-22T10:03:00Z")) == "gate: not allowed"
    assert why(lambda: g.approve(RULES, l, "person:ana", BIG, "2026-11-22T10:03:00Z")) == "gate: already decided"


def test_an_action_runs_once_and_is_approved_once():
    assert why(lambda: g.done(RULES, A5, BIG, T)) == "gate: not allowed"
    assert why(lambda: g.done(RULES, A2, SMALL, T)) == "gate: not allowed"
    assert why(lambda: g.approve(RULES, A4, "person:ben", BIG, T)) == "gate: already decided"


def test_unknown_rule_or_request_and_needless_approval():
    assert why(lambda: g.request(RULES, (), BOT, "x", "made-up-rule", "2026-11-22T10:00:00Z")) == "gate: unknown rule"
    assert why(lambda: g.approve(RULES, A3, "person:ana", SMALL + "x", "2026-11-22T10:02:00Z")) == "gate: no such request"
    assert why(lambda: g.approve(RULES, A1, "person:ana", SMALL, "2026-11-22T10:00:01Z")) == "gate: no approval needed"


def slip(log, who, what, when, detail, rule="refunds-over-50"):
    return record.add(log, record.make(who, what, rule, when, detail))


def test_audit_finds_what_went_around_the_gate():
    t = "2026-11-22T10:02:00Z"
    assert g.audit(RULES, slip(A3, BOT, "done", t, {"kind": "done", "ref": BIG})) == {"ok": False, "at": 3, "reason": "not allowed"}
    assert g.audit(RULES, slip(A3, BOT, "approve", t, {"kind": "approval", "ref": BIG})) == {"ok": False, "at": 3, "reason": "self approval"}
    assert g.audit(RULES, slip(A4, "person:eve", "done", T, {"kind": "done", "ref": BIG})) == {"ok": False, "at": 4, "reason": "wrong actor"}
    assert g.audit(RULES, slip(A5, BOT, "note", T, None, "none")) == {"ok": False, "at": 5, "reason": "not a gate record"}
    assert g.audit(RULES, slip(A5, BOT, "done", T, {"kind": "done", "ref": 7})) == {"ok": False, "at": 5, "reason": "no such request"}


def test_audit_finds_an_edited_approver():
    forged = tuple({**l, "entry": {**l["entry"], "who": "person:ben"}} if i == 3 else l for i, l in enumerate(A5))
    assert g.audit(RULES, forged) == {"ok": False, "at": 3, "reason": "broken link"}


def test_audit_against_stricter_rules():
    strict = {**RULES, "refunds-over-50": {"approval": True, "approvers": ["person:ben"]}}
    assert g.audit(strict, A5) == {"ok": False, "at": 3, "reason": "not an approver"}


def test_the_gate_will_not_build_on_a_bad_log():
    bad = chain.append(A5, "free text")
    assert why(lambda: g.request(RULES, bad, BOT, "x", "refunds-under-50", "2026-11-22T10:07:00Z")) == "gate: the log does not check out"
    assert why(lambda: g.status(RULES, bad, BIG)) == "gate: the log does not check out"


def test_the_gate_does_not_change_the_log_it_was_given():
    before = chain.head(A3)
    g.approve(RULES, A3, "person:ana", BIG, "2026-11-22T10:05:00Z")
    assert len(A3) == 3 and chain.head(A3) == before and g.status(RULES, A3, BIG) == "waiting"
