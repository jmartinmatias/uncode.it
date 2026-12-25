"""Tests for signed requests (SPEC.md, "Signed requests (13 Dec 2026)").

The rules these follow are proved in Lean on a model (`gate_no_self_approval_by_key`,
`gate_a_request_is_signed_for_one_place`, `gate_done_was_asked_and_approved_under_different_keys`
in proofs/lean/Uncode/Level3.lean); the code is tested against them here.
"""
import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location("gate_askers_module", os.path.join(os.path.dirname(__file__), "__init__.py"))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)
record, chain, sig = g._record, g._chain, g._signature

SA, SB, SC = "11" * 32, "22" * 32, "33" * 32  # test keys, used nowhere else
PA, PB, PC = sig.public_key(SA), sig.public_key(SB), sig.public_key(SC)
BOT, ANA, BO = "agent:a", "person:ana", "person:bo"
RULES = {
    "money": {"approval": True, "approvers": [ANA, BO], "keys": {ANA: PB, BO: PA}, "askers": {BOT: PA}},
    "looked": {"approval": False, "check": True, "keys": {ANA: PB, BO: PA}, "askers": {BOT: PA}},
    "free": {"approval": False},
}
T0, T1, T2 = "2026-12-13T10:00:00Z", "2026-12-13T10:00:01Z", "2026-12-13T10:00:02Z"
OK = {"ok": True, "at": -1, "reason": ""}


def why(fn):
    with pytest.raises(ValueError) as e:
        fn()
    return str(e.value)


def ask(log, who=BOT, secret=SA, rule="money", when=T0, data=None, what="pay"):
    data = {"n": 1} if data is None else data
    s = sig.sign(g.request_message(chain.head(log), who, what, rule, when, data), secret) if secret else None
    return g.request(RULES, log, who, what, rule, when, data, s)


def test_the_message_is_the_shared_one():
    assert g.request_message("0" * 64, BOT, "pay", "money", T0, {"n": 1}) == ["uncode-gate", "request", "0" * 64, BOT, "pay", "money", T0, {"n": 1}]
    assert chain.head(()) == "0" * 64  # the place of the first record


def test_a_signed_request_is_taken_and_audits_clean():
    log = ask(())
    rid = chain.head(log)
    assert g.status(RULES, log, rid) == "waiting" and g.audit(RULES, log) == OK
    assert log[0]["entry"]["detail"]["sig"]


def test_a_request_without_a_signature_is_refused():
    assert why(lambda: ask((), secret=None)) == "gate: bad signature"


def test_a_request_signed_with_another_key_is_refused():
    assert why(lambda: ask((), secret=SC)) == "gate: bad signature"
    assert why(lambda: ask((), secret=SB)) == "gate: bad signature"  # a listed approver's key is not the asker's


def test_an_asker_the_rule_does_not_list_is_refused():
    assert why(lambda: ask((), who="agent:x")) == "gate: no key for asker"
    assert why(lambda: ask((), who=ANA, secret=SB)) == "gate: no key for asker"  # an approver may not ask under this rule


def test_a_signature_covers_every_part_of_the_request():
    good = sig.sign(g.request_message(chain.head(()), BOT, "pay", "money", T0, {"n": 1}), SA)
    assert g.request(RULES, (), BOT, "pay", "money", T0, {"n": 1}, good)
    for changed in (lambda: g.request(RULES, (), BOT, "pay more", "money", T0, {"n": 1}, good),
                    lambda: g.request(RULES, (), BOT, "pay", "money", T1, {"n": 1}, good),
                    lambda: g.request(RULES, (), BOT, "pay", "money", T0, {"n": 2}, good),
                    lambda: g.request(RULES, (), BOT, "pay", "looked", T0, {"n": 1}, good)):
        assert why(changed) == "gate: bad signature"


def test_a_signed_request_cannot_be_copied_to_another_place():
    log = ask(())
    first = log[0]["entry"]
    twice = record.add(log, first)  # the very same record, signature and all, a second time
    assert g.audit(RULES, twice) == {"ok": False, "at": 1, "reason": "bad signature"}
    elsewhere = record.add(g.request(RULES, (), "agent:z", "look", "free", T0), first)  # or in another log
    assert g.audit(RULES, elsewhere) == {"ok": False, "at": 1, "reason": "bad signature"}
    # the same thing asked again is a new request with a new signature
    again = ask(log, when=T1)
    assert g.audit(RULES, again) == OK and len(g.requests(RULES, again)) == 2


def test_a_signature_made_for_an_older_head_is_refused():
    log = ask(())
    stale = sig.sign(g.request_message(chain.head(()), BOT, "pay", "money", T1, {"n": 1}), SA)
    assert why(lambda: g.request(RULES, log, BOT, "pay", "money", T1, {"n": 1}, stale)) == "gate: bad signature"


def test_whoever_holds_the_askers_key_cannot_approve_under_another_name():
    log = ask(())
    rid = chain.head(log)
    own = sig.sign(g.approval_message("approval", rid, BO, T1), SA)  # bo is listed with the asker's own key
    assert why(lambda: g.approve(RULES, log, BO, rid, T1, own)) == "gate: self approval"
    no = sig.sign(g.approval_message("denial", rid, BO, T1), SA)
    assert why(lambda: g.deny(RULES, log, BO, rid, T1, no)) == "gate: self approval"
    other = sig.sign(g.approval_message("approval", rid, ANA, T1), SB)
    done = g.done(RULES, g.approve(RULES, log, ANA, rid, T1, other), rid, T2)
    assert g.status(RULES, done, rid) == "done" and g.audit(RULES, done) == OK


def test_whoever_holds_the_askers_key_cannot_check_under_another_name():
    log = ask((), rule="looked")
    rid = chain.head(log)
    own = sig.sign(g.check_message(rid, BO, T1, True, None), SA)
    assert why(lambda: g.checked(RULES, log, BO, rid, T1, True, None, own)) == "gate: self check"
    other = sig.sign(g.check_message(rid, ANA, T1, True, None), SB)
    assert g.status(RULES, g.checked(RULES, log, ANA, rid, T1, True, None, other), rid) == "allowed"


def test_two_names_with_one_key_count_as_one_approver():
    """25 Dec 2026, `gate_keyed_approvers_hold_different_keys` in Level3.lean. ana and cy are listed
    with one key under a rule that wants two people: the second approval is refused, and a log that
    holds it fails the audit."""
    cy = "person:cy"
    rules = {"money": {"approval": True, "needs": 2, "approvers": [ANA, cy, BO], "keys": {ANA: PB, cy: PB, BO: PC}, "askers": {BOT: PA}}}
    log = ask(())
    rid = chain.head(log)
    say = lambda who, when, secret: sig.sign(g.approval_message("approval", rid, who, when), secret)
    once = g.approve(rules, log, ANA, rid, T1, say(ANA, T1, SB))
    assert why(lambda: g.approve(rules, once, cy, rid, T2, say(cy, T2, SB))) == "gate: already approved with this key"
    assert g.status(rules, once, rid) == "waiting" and g.approvals(rules, once, rid) == [ANA]
    forged = record.add(once, record.make(cy, "approve", "money", T2, {"kind": "approval", "ref": rid, "sig": say(cy, T2, SB)}))
    assert g.audit(rules, forged) == {"ok": False, "at": 2, "reason": "already approved with this key"}
    twice = g.approve(rules, once, BO, rid, T2, say(BO, T2, SC))  # a second key is a second person
    assert g.status(rules, twice, rid) == "allowed" and g.audit(rules, twice) == OK
    assert why(lambda: g.approve(rules, once, ANA, rid, T2, say(ANA, T2, SB))) == "gate: already approved by this person"


def test_a_forged_log_with_a_self_approval_by_key_fails_the_audit():
    log = ask(())
    rid = chain.head(log)
    own = sig.sign(g.approval_message("approval", rid, BO, T1), SA)
    forged = record.add(log, record.make(BO, "approve", "money", T1, {"kind": "approval", "ref": rid, "sig": own}))
    assert g.audit(RULES, forged) == {"ok": False, "at": 1, "reason": "self approval"}


def test_the_name_is_still_compared():
    rules = {"m": {"approval": True, "keys": {BOT: PB}, "askers": {BOT: PA}}}
    s = sig.sign(g.request_message(chain.head(()), BOT, "pay", "m", T0, None), SA)
    log = g.request(rules, (), BOT, "pay", "m", T0, None, s)
    rid = chain.head(log)
    assert why(lambda: g.approve(rules, log, BOT, rid, T1, sig.sign(g.approval_message("approval", rid, BOT, T1), SB))) == "gate: self approval"


@pytest.mark.parametrize("askers", [[], [BOT], "x", 3, True, {BOT: 3}, {BOT: None}, {BOT: [PA]}])
def test_askers_that_is_not_a_table_of_texts_is_refused(askers):
    rules = {"m": {"approval": False, "askers": askers}}
    assert why(lambda: g.request(rules, (), BOT, "pay", "m", T0)) == "gate: rule is not well formed"  # a list is not a table, even an empty one


def test_an_empty_table_is_no_table():
    rules = {"m": {"approval": False, "askers": {}}, "n": {"approval": False, "askers": None}}
    assert g.audit(rules, g.request(rules, g.request(rules, (), "anyone", "x", "m", T0), "anyone", "y", "n", T0)) == OK


def test_a_rule_without_askers_is_as_before_and_keeps_a_signature_unread():
    plain = g.request(RULES, (), "agent:z", "look", "free", T0, {"n": 1})
    assert plain[0]["entry"]["detail"] == {"kind": "request", "data": {"n": 1}}  # no sig key appears by itself
    kept = g.request(RULES, (), "agent:z", "look", "free", T0, {"n": 1}, "not even hex")
    assert kept[0]["entry"]["detail"]["sig"] == "not even hex" and g.audit(RULES, kept) == OK


def test_a_bad_key_in_the_table_refuses_every_request():
    rules = {"m": {"approval": False, "askers": {BOT: "zz"}}}
    s = sig.sign(g.request_message(chain.head(()), BOT, "pay", "m", T0, None), SA)
    assert why(lambda: g.request(rules, (), BOT, "pay", "m", T0, None, s)) == "gate: bad signature"


def test_signed_requests_after_other_records_use_the_head_before_them():
    log = g.request(RULES, (), "agent:z", "look", "free", T0)
    log = ask(log, when=T1)
    log = ask(log, when=T1, data={"n": 2})
    assert g.audit(RULES, log) == OK
    swapped = record.add(record.add(log[:1], log[2]["entry"]), log[1]["entry"])  # the two signed requests in the other order
    assert g.audit(RULES, swapped)["reason"] == "bad signature"


def test_a_table_that_is_not_one_is_refused_when_a_carried_request_is_decided():
    """Until 14 Dec 2026 an approval of a request seeded from a carry record, under a rule whose
    `askers` was a list, raised an AttributeError; found when the TypeScript port asked what Python
    does there. Then the list was read as an empty table. Since 25 Dec 2026 it is refused, as it is
    when the request itself stands in the file."""
    good = {"m": {"approval": True}}
    log = g.request(good, (), BOT, "pay", "m", T0)
    carry = record.make("keeper", "carry", "carry", T1, {"kind": "carry", **g.carry_state(good, log)})
    bad = {"m": {"approval": True, "askers": [BOT], "keys": {ANA: PB}}}
    rid = chain.head(log)
    after = record.add((), carry)
    assert g.audit(bad, after) == {"ok": False, "at": 0, "reason": "rule is not well formed"}
    assert why(lambda: g.approve(bad, after, ANA, rid, T2, "x")) == "gate: the log does not check out"  # refused, not a crash


def test_the_first_records_of_a_log_hold_in_a_second_log_too():
    # A stated limit (SPEC.md, "A signed request cannot be copied"): a place is the records before it.
    log = ask(())
    rid = chain.head(log)
    log = g.approve(RULES, log, ANA, rid, T1, sig.sign(g.approval_message("approval", rid, ANA, T1), SB))
    first, second = g.start(RULES, log, rid, T2), g.start(RULES, chain.build([link["entry"] for link in log]), rid, "2026-12-14T10:00:00Z")
    assert g.audit(RULES, first) == g.audit(RULES, second) == OK and chain.head(first) != chain.head(second)
    # after a record of its own, the same request belongs to the one log
    named = g.request(RULES, (), "person:bo", "log B", "free", T0)
    moved = chain.build([named[0]["entry"], log[0]["entry"]])
    assert g.audit(RULES, moved) == {"ok": False, "at": 1, "reason": "bad signature"}
