"""Tests for the name of the log in a rule (specs/level-3/gate/SPEC.md, "A rule names its log (25 Dec 2026)")."""
import copy
import importlib.util
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("gate_log_module", os.path.join(HERE, "__init__.py"))
g = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(g)
sig, build, head = g._signature, g._chain.build, g._chain.head

SA, SB = "11" * 32, "22" * 32  # test keys, used nowhere else
PA, PB = sig.public_key(SA), sig.public_key(SB)
BOT, ANA = "agent:a", "person:ana"
T0, T1, T2 = "2026-12-25T00:00:00Z", "2026-12-25T00:00:01Z", "2026-12-25T00:00:02Z"
OURS, THEIRS = "payments-2026", "payments-2027"
NOT_ITS_STAMP, TWO_LOGS = "rule does not match its stamp", "rules name more than one log"
OK = {"ok": True, "at": -1, "reason": ""}
# the same stamps in Python, TypeScript, Go, Rust and lunna
FIXED = {"approval": True, "approvers": ["person:ana", "person:bo"], "needs": 2, "check": True, "checkers": ["person:cy"],
         "keys": {"person:ana": "aa", "person:bo": "bb"}, "askers": {"agent:a": "cc"}, "stamped": True}
FIXED_STAMP = "76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae"
FIXED_NAMED_STAMP = "a28fcbff59169693a67b09ee112693392621195eaff5c3f1cfb6d03a679c83ae"


def named(name, **more):
    """Rules whose money rule names a log, beside a rule that names none. A part given as None is left out."""
    money = {"approval": True, "approvers": [ANA], "keys": {ANA: PB}, "askers": {BOT: PA}, "stamped": True, "log": name, **more}
    return {"money": {k: v for k, v in money.items() if v is not None}, "free": {"approval": False}}


A, B = named(OURS), named(THEIRS)  # the rules of two logs
PLAIN = named(None)                # the same rules, naming none


def no(at, reason):
    return {"ok": False, "at": at, "reason": reason}


def why(fn):
    with pytest.raises(ValueError) as e:
        fn()
    return str(e.value)


def ask(rules, log=(), when=T0):
    """The request to pay added to a log, signed where the rule lists askers."""
    signed = None
    if rules["money"].get("askers"):
        signed = sig.sign(g.request_message(head(log), BOT, "pay", "money", when, {"n": 1}, g.stamp_for(rules, "money")), SA)
    return g.request(rules, log, BOT, "pay", "money", when, {"n": 1}, signed)


def approve(rules, log, rid, when=T1):
    return g.approve(rules, log, ANA, rid, when, sig.sign(g.approval_message("approval", rid, ANA, when), SB))


def paid(rules):
    """A log with the request to pay and its approval, and the id of the request."""
    log = ask(rules)
    return approve(rules, log, head(log)), head(log)


def entries(log):
    return [copy.deepcopy(link["entry"]) for link in log]


# ---- the name in the stamp ----
def test_the_stamp_of_a_fixed_rule_with_a_name_and_without_is_the_same_in_every_language():
    assert g.rule_stamp({**FIXED, "log": OURS}) == FIXED_NAMED_STAMP
    assert g.rule_stamp(FIXED) == g.rule_stamp({**FIXED, "log": None}) == FIXED_STAMP


def test_the_worked_example():
    assert g.stamp_for(A, "money") == "c7a45ef433b0c0fbbd6186c464563c0746b470cffb9ecd9bafaca1740a50b8e8"
    assert g.stamp_for(B, "money") == "593262f80026c4f1a8ad58cf8f8e4c7b8eccc4f3c31d94708e116c2c9aba28ba"
    assert g.stamp_for(PLAIN, "money") == "af9ed3a35358a400819b09b476d64cdc56b995902f570d4f72b99b79e6518f3f"
    log, rid = paid(A)
    assert log[0]["entry"]["detail"]["sig"] == ("5d2e20f280d2db86aa300d2571149e14e1d8cecb8b62f8c67b36b42d204224fc"
                                                "3b18f9e05dcc35bd3be9459060c7c9fd8c906f97b00575250f135c45bc80c401")
    assert log[1]["entry"]["detail"]["sig"] == ("f7fa48eaaebe446406ea20ab63a82855154cea9ca37edf3a41120fc3f217c300"
                                                "124ab98654ea7f2a8d206494b77ad9cbdfd2fa39c0db1e61c63980776c3ded0b")
    assert rid == "7d99112fd98a4e3a03291681ab88b05be7ffc2db6f5665217344c2bc8d6a8b64"
    assert head(log) == "5a92c96d686a0d7dad00b369029980ffbab297d57f5d3bd936029ea080d5b1de"
    assert g.audit(A, log) == OK and g.status(A, log, rid) == "allowed"
    assert g.audit(B, log) == no(0, NOT_ITS_STAMP)


def test_a_name_is_compared_character_for_character():
    log, _ = paid(A)
    for other in ("Payments-2026", OURS + " ", " " + OURS, OURS + "\n"):  # each of them is a name, and another one
        assert g.audit(named(other), paid(named(other))[0]) == OK and g.audit(named(other), log) == no(0, NOT_ITS_STAMP)


# ---- a copy of the start of a log, in a log of another name ----
def test_the_first_request_copied_into_a_new_log_of_another_name_is_refused():
    log, _ = paid(A)
    assert g.audit(B, build(entries(log)[:1])) == no(0, NOT_ITS_STAMP)


def test_the_first_request_and_its_approval_copied_into_a_new_log_of_another_name_are_refused():
    log, rid = paid(A)
    copied = build(entries(log))
    assert g.audit(B, copied) == no(0, NOT_ITS_STAMP)
    assert why(lambda: g.status(B, copied, rid)) == why(lambda: g.start(B, copied, rid, T2)) == "gate: the log does not check out"


def test_the_start_of_a_log_that_begins_with_an_unsigned_record_is_refused_at_the_request():
    log = ask(A, g.request(A, (), "agent:z", "look", "free", T0))
    log = approve(A, log, head(log))
    assert g.audit(A, log) == OK
    assert g.audit(B, build(entries(log))) == no(1, NOT_ITS_STAMP)


def test_a_whole_log_judged_by_the_rules_of_another_is_refused_at_its_first_named_request():
    log, rid = paid(A)
    log = g.done(A, g.start(A, log, rid, T2), rid, T2, "paid")
    log = ask(A, log, T2)
    assert g.audit(A, log) == OK and g.audit(B, log) == no(0, NOT_ITS_STAMP)


def test_the_copied_request_with_the_other_stamp_written_in_is_refused_by_the_askers_signature():
    moved = entries(ask(A))
    moved[0]["detail"]["stamp"] = g.stamp_for(B, "money")
    assert g.audit(B, build(moved)) == no(0, "bad signature")


def test_without_askers_the_other_stamp_written_in_is_refused_at_the_approval():
    ours, theirs = named(OURS, askers=None), named(THEIRS, askers=None)
    log, _ = paid(ours)
    moved = entries(log)
    moved[0]["detail"]["stamp"] = g.stamp_for(theirs, "money")
    assert g.audit(theirs, build(moved[:1])) == OK  # nobody signed the request
    assert g.audit(theirs, build(moved)) == no(1, "no such request")
    moved[1]["detail"]["ref"] = head(build(moved[:1]))
    assert g.audit(theirs, build(moved)) == no(1, "bad signature")


def test_a_log_asked_under_a_name_and_the_same_rule_without_one_refuse_each_other():
    log, plain = paid(A)[0], paid(PLAIN)[0]
    assert g.audit(PLAIN, plain) == OK
    assert g.audit(PLAIN, log) == no(0, NOT_ITS_STAMP) and g.audit(A, plain) == no(0, NOT_ITS_STAMP)
    assert g.audit(named(None, stamped=None), log) == no(0, NOT_ITS_STAMP)  # a stamp is held to under any rule
    bare = paid(named(None, stamped=None))[0]
    assert "stamp" not in bare[0]["entry"]["detail"] and g.audit(A, bare) == no(0, "no rule stamp")


# ---- one table of rules, one log ----
def test_one_table_whose_rules_name_two_logs_is_refused():
    log, _ = paid(A)
    both = {**A, "other": B["money"]}
    assert g.audit(both, log) == no(0, TWO_LOGS)
    assert why(lambda: ask(both)) == "gate: " + TWO_LOGS
    assert why(lambda: g.request(both, (), BOT, "pay", "other", T0)) == "gate: " + TWO_LOGS


def test_rules_that_name_one_log_or_none_stand_beside_each_other():
    log, _ = paid(A)
    for beside in ({"approval": True}, {"approval": False, "stamped": True}, {"approval": False, "log": None},
                   {"approval": False, "stamped": True, "log": OURS}):
        assert g.audit({**A, "other": beside}, log) == OK
        assert g.audit({**A, "other": beside}, g.request({**A, "other": beside}, log, BOT, "look", "other", T2)) == OK
    # a log that is not a name is not counted: that rule is refused when it is used
    for bad in ({"stamped": True, "log": ""}, {"stamped": True, "log": 5}, "no rule at all", None):
        assert g.audit({**A, "other": bad}, log) == OK
        assert why(lambda: g.request({**A, "other": bad}, log, BOT, "look", "other", T2)) == "gate: rule is not well formed"


def test_a_request_under_a_rule_that_names_no_log_is_not_touched_by_the_names_of_the_others():
    both = {**A, "other": B["money"]}
    log = g.request(both, (), BOT, "look", "free", T0)
    assert g.audit(both, log) == OK and g.audit(both, ask(A, log)) == no(1, TWO_LOGS)


# ---- a rule that cannot be read ----
@pytest.mark.parametrize("bad", ["", 0, 5, 1.5, True, False, [], [OURS], {}, {"name": OURS}])
def test_a_log_that_is_not_a_name_is_refused(bad):
    rules = named(OURS)
    rules["money"]["log"] = bad
    assert g.stamp_for(rules, "money") is None
    assert why(lambda: ask(rules)) == "gate: rule is not well formed"
    assert g.audit(rules, paid(A)[0]) == no(0, "rule is not well formed")


@pytest.mark.parametrize("bad", ["a\ud800", "a\udfff", "\ude00\ud83d", "\ud83d\ude00", "a\ufffd"])
def test_a_text_that_go_or_the_hash_would_read_as_another_is_not_a_name(bad):
    # the hash gives "a\ud800", "a\ud801" and "a\ufffd" one stamp, and Go's JSON reader makes them one text
    log, _ = paid(A)
    assert g.stamp_for(named(bad), "money") is None
    assert why(lambda: ask(named(bad))) == "gate: rule is not well formed"
    assert g.audit(named(bad), log) == no(0, "rule is not well formed")
    assert g.audit({**A, "other": named(bad)["money"]}, log) == OK  # not a name, so not a second one
    for good in ("\U0001f600", "\ufffc", "\ue000", "a\x00"):  # valid text, and a name
        assert g.audit(named(good), paid(named(good))[0]) == OK


def test_the_field_in_other_letters_is_refused_as_the_other_names_of_the_gate_are():
    for more in ({"Log": THEIRS}, {"LOG": 5}, {"loG": None}):
        for rules in ({**A, "money": {**A["money"], **more}}, {"money": {**PLAIN["money"], **more}}):
            assert g.stamp_for(rules, "money") is None
            assert g.audit(rules, paid(A)[0]) == no(0, "rule is not well formed")


@pytest.mark.parametrize("stamped", [None, False])
def test_a_name_on_a_rule_that_is_not_stamped_is_refused(stamped):
    rules = {"r": {"approval": False, "log": OURS}}
    if stamped is not None:
        rules["r"]["stamped"] = stamped
    assert g.stamp_for(rules, "r") is None
    assert why(lambda: g.request(rules, (), BOT, "look", "r", T0)) == "gate: rule is not well formed"
    rules["r"]["log"] = None  # a name that is null is no name
    assert g.audit(rules, g.request(rules, (), BOT, "look", "r", T0)) == OK


def test_the_order_of_the_reasons():
    stampless = build([g._record.make(BOT, "pay", "money", T0, {"kind": "request", "data": None})])
    both = {**A, "other": B["money"]}
    short = {**both, "money": {**A["money"], "needs": 2}}
    unread = {**short, "money": {**short["money"], "approval": 1}}
    assert g.audit({"other": B["money"]}, stampless) == no(0, "unknown rule")
    assert g.audit(unread, stampless) == no(0, "rule is not well formed")
    assert g.audit(short, stampless) == no(0, "rule asks for more approvers than it lists")
    assert g.audit(both, stampless) == no(0, TWO_LOGS)
    assert g.audit(A, stampless) == no(0, "no rule stamp")


# ---- what stays open ----
def test_the_same_copy_under_the_same_name_passes_and_only_a_head_that_moved_on_tells():
    # The known limit, stated in the SPEC. The copy is, value for value, the log as it once was, and the
    # gate sees only the rules and the log. Only the head kept elsewhere tells the two apart, and only
    # once the first log has gone on: until then the copy has the same head.
    log, rid = paid(A)
    whole = g.done(A, g.start(A, log, rid, T2), rid, T2, "paid")
    copied = build(entries(whole)[:2])
    assert copied == log and g.audit(A, copied) == OK and g.status(A, copied, rid) == "allowed"
    assert head(copied) == head(log) and head(copied) != head(whole)


def test_a_signed_check_holds_the_name_as_a_signed_approval_does():
    only_checked = {"askers": None, "approval": None, "approvers": None, "check": True, "checkers": [ANA]}
    ours, theirs = named(OURS, **only_checked), named(THEIRS, **only_checked)
    log = ask(ours)
    rid = head(log)
    log = g.checked(ours, log, ANA, rid, T1, True, "seen", sig.sign(g.check_message(rid, ANA, T1, True, "seen"), SB))
    assert g.status(ours, log, rid) == "allowed"
    moved = entries(log)
    moved[0]["detail"]["stamp"] = g.stamp_for(theirs, "money")
    moved[1]["detail"]["ref"] = head(build(moved[:1]))
    assert g.audit(theirs, build(moved)) == no(1, "bad signature")


def test_where_nobody_signs_the_name_stops_nothing():
    # The known limit, stated in the SPEC: whoever holds the log writes the other stamp in. Keys on a rule
    # that asks for no approval and no check sign nothing, so they do not help.
    for more in ({"askers": None, "keys": None}, {"askers": None, "approval": None, "approvers": None}):
        ours, theirs = named(OURS, **more), named(THEIRS, **more)
        copied = entries(ask(ours))
        assert g.audit(theirs, build(copied)) == no(0, NOT_ITS_STAMP)
        copied[0]["detail"]["stamp"] = g.stamp_for(theirs, "money")
        assert g.audit(theirs, build(copied)) == OK
