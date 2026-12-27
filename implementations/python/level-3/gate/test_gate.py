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


def test_a_record_whose_words_say_something_else_than_its_detail_is_refused():
    # 25 Dec 2026: a signed approval sealed again as "deny" under another rule passed the audit
    t, not_one = "2026-11-22T10:02:00Z", {"ok": False, "at": 3, "reason": "not a gate record"}
    yes = {"kind": "approval", "ref": BIG}
    assert g.audit(RULES, slip(A3, "person:ana", "approve", t, yes))["ok"]
    assert g.audit(RULES, slip(A3, "person:ana", "deny", t, yes)) == not_one
    assert g.audit(RULES, slip(A3, "person:ana", "approve", t, yes, "refunds-under-50")) == not_one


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


# ---- signed approvals. The key pair is the public test key of RFC 8032, test 1, not a secret.
SK, PK = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
PK2 = "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c"
SIGNED = {"wire-transfer": {"approval": True, "approvers": ["person:ana", "person:ben"], "keys": {"person:ana": PK}}}
W1 = g.request(SIGNED, (), "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T10:00:00Z", {"amount": 9000})
WIRE, T5 = chain.head(W1), "2026-11-22T10:05:00Z"
YES = g._signature.sign(g.approval_message("approval", WIRE, "person:ana", T5), SK)
NO = g._signature.sign(g.approval_message("denial", WIRE, "person:ana", T5), SK)
W2 = g.approve(SIGNED, W1, "person:ana", WIRE, T5, YES)
W3 = g.done(SIGNED, W2, WIRE, "2026-11-22T10:05:01Z")


def test_signed_shared_vectors():
    assert WIRE == "6f21277d2e49547860a93afb92c53e1643a8c980620893855db4f2e28381a059"
    assert YES == "a6836100ff1a95f867dda3c40023fb2415d1d7926c1201444394b23d51fe55b6a9259d6a77af7a227536110ff4243891089a3eeb1f60e0c0bf0647d5be2e130c"
    assert NO == "5cc91a699c5a08cd6b4e1d65a367ad5034ac9e76915b1db6862eb975c2b605be895845344e368a006187f2a9273baf346126adaec893ee75bd77986c712c8807"
    assert chain.head(W3) == "cc8baa5187f197c76e4027343830fb1250d3c7c5c203d9c7f24a539bc6dc7e38"


def test_signed_approval_is_accepted_and_audited():
    assert g.status(SIGNED, W2, WIRE) == "allowed" and g.audit(SIGNED, W3) == OK


def test_no_signature_no_approval():
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5)) == "gate: bad signature"
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5, "")) == "gate: bad signature"
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5, 7)) == "gate: bad signature"


def test_a_signature_for_no_is_not_a_yes():
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5, NO)) == "gate: bad signature"
    assert g.status(SIGNED, g.deny(SIGNED, W1, "person:ana", WIRE, T5, NO), WIRE) == "denied"


def test_a_signature_does_not_move_to_another_time_person_or_request():
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, "2026-11-22T10:05:01Z", YES)) == "gate: bad signature"
    assert why(lambda: g.approve(SIGNED, W1, "person:ben", WIRE, T5, YES)) == "gate: no key for approver"
    other = g.request(SIGNED, W3, "agent:pay-1", "wire 9000 to ACME", "wire-transfer", "2026-11-22T11:00:00Z", {"amount": 9000})
    assert why(lambda: g.approve(SIGNED, other, "person:ana", chain.head(other), "2026-11-22T11:05:00Z", YES)) == "gate: bad signature"


def test_audit_finds_a_forged_or_swapped_signature():
    other_key = {"wire-transfer": {**SIGNED["wire-transfer"], "keys": {"person:ana": PK2}}}
    assert g.audit(other_key, W3) == {"ok": False, "at": 1, "reason": "bad signature"}
    slipped = record.add(W1, record.make("person:ana", "approve", "wire-transfer", T5, {"kind": "approval", "ref": WIRE}))
    assert g.audit(SIGNED, slipped) == {"ok": False, "at": 1, "reason": "bad signature"}


# ---- two approvers
TWO = {"wire-over-10000": {"approval": True, "approvers": ["person:ana", "person:ben", "person:cho"], "needs": 2}}
T1 = g.request(TWO, (), "agent:pay-1", "wire 25000 to ACME", "wire-over-10000", "2026-11-22T10:00:00Z", {"amount": 25000})
TWO_ID = chain.head(T1)
T2 = g.approve(TWO, T1, "person:ana", TWO_ID, "2026-11-22T10:05:00Z")
T3 = g.approve(TWO, T2, "person:ben", TWO_ID, "2026-11-22T10:06:00Z")
T4 = g.done(TWO, T3, TWO_ID, "2026-11-22T10:06:01Z")


def test_two_approvers_shared_vectors():
    assert TWO_ID == "364223e09513d6fdb68c5c23dfcff1db35308b5eac3960a3c9edad01985bac3d"
    assert chain.head(T4) == "b1c5ea8b3ec321a90c946c468ff7d2197a20c053a6166fc86454b4f926b03f1a"


def test_one_approval_is_not_enough():
    assert g.status(TWO, T2, TWO_ID) == "waiting" and g.approvals(TWO, T2, TWO_ID) == ["person:ana"]
    assert why(lambda: g.done(TWO, T2, TWO_ID, "2026-11-22T10:06:00Z")) == "gate: not allowed"


def test_the_same_person_twice_does_not_count():
    assert why(lambda: g.approve(TWO, T2, "person:ana", TWO_ID, "2026-11-22T10:06:00Z")) == "gate: already approved by this person"


def test_the_second_person_opens_the_gate_and_a_third_is_not_needed():
    assert g.status(TWO, T3, TWO_ID) == "allowed" and g.approvals(TWO, T3, TWO_ID) == ["person:ana", "person:ben"]
    assert g.audit(TWO, T4) == OK
    assert why(lambda: g.approve(TWO, T3, "person:cho", TWO_ID, "2026-11-22T10:07:00Z")) == "gate: already decided"


def test_one_no_outweighs_one_yes():
    l = g.deny(TWO, T2, "person:cho", TWO_ID, "2026-11-22T10:06:00Z")
    assert g.status(TWO, l, TWO_ID) == "denied"
    assert why(lambda: g.approve(TWO, l, "person:ben", TWO_ID, "2026-11-22T10:07:00Z")) == "gate: already decided"


def test_a_rule_that_cannot_be_met_is_refused_at_the_request():
    impossible = {"x": {"approval": True, "approvers": ["person:ana", "agent:pay-1"], "needs": 2}}
    assert why(lambda: g.request(impossible, (), "agent:pay-1", "w", "x", "2026-11-22T10:00:00Z")) == "gate: rule asks for more approvers than it lists"
    anyone = {"x": {"approval": True, "approvers": [], "needs": 2}}
    l = g.request(anyone, (), "agent:pay-1", "w", "x", "2026-11-22T10:00:00Z")
    l = g.approve(anyone, l, "person:p", chain.head(l), "2026-11-22T10:00:01Z")
    rid = chain.head(g.request(anyone, (), "agent:pay-1", "w", "x", "2026-11-22T10:00:00Z"))
    assert g.status(anyone, l, rid) == "waiting"
    assert g.status(anyone, g.approve(anyone, l, "person:q", rid, "2026-11-22T10:00:02Z"), rid) == "allowed"


def test_audit_against_a_rule_that_wants_three():
    three = {"wire-over-10000": {**TWO["wire-over-10000"], "needs": 3}}
    assert g.audit(three, T4) == {"ok": False, "at": 3, "reason": "not allowed"}


def test_needs_that_is_not_a_whole_number_above_one_means_one():
    for n in (0, 1, -3, "2", True, None, 1.5):
        r = {"x": {"approval": True, "approvers": [], "needs": n}}
        l = g.request(r, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")
        rid = chain.head(l)
        assert g.status(r, g.approve(r, l, "person:p", rid, "2026-11-22T10:00:01Z"), rid) == "allowed"


# ---- acting on the world: start before, done or failed after
FX = {"send-email": {"approval": False}, "wire": {"approval": True, "approvers": ["person:ana"]}}
E1 = g.request(FX, (), "agent:mail-1", "email customer 7", "send-email", "2026-11-22T10:00:00Z", {"to": "c7"})
MAIL = chain.head(E1)
E2 = g.start(FX, E1, MAIL, "2026-11-22T10:00:01Z")
E3 = g.done(FX, E2, MAIL, "2026-11-22T10:00:02Z", {"sent": True, "id": "m-1"})
F3 = g.fail(FX, E2, MAIL, "2026-11-22T10:00:05Z", "timed out: outcome unknown")


def test_effects_shared_vectors():
    assert MAIL == "84c77e46d73d3e4c19589d381b0cbff6ba90b90fb5185093cd8305841cbbd54b"
    assert chain.head(E3) == "4322ac71ed0cea19a113611a1c326d600fc8b9be3c2fc014e7a1a888c65f0bab"
    assert chain.head(F3) == "3c8716298cca775530210772a78ee1feb32c5a2416c9341c51afcb1349b8d4a7"


def test_started_then_done_or_failed():
    assert [g.status(FX, l, MAIL) for l in (E1, E2, E3, F3)] == ["allowed", "started", "done", "failed"]
    assert g.audit(FX, E3) == OK and g.audit(FX, F3) == OK
    assert E3[-1]["entry"]["detail"]["result"] == {"sent": True, "id": "m-1"} and "result" not in A2[-1]["entry"]["detail"]
    assert g.done(FX, E2, MAIL, "2026-11-22T10:00:02Z", None)[-1]["entry"]["detail"]["result"] is None


def test_an_action_starts_at_most_once():
    for log in (E2, E3, F3):
        assert why(lambda: g.start(FX, log, MAIL, "2026-11-22T10:00:06Z")) == "gate: not allowed"


def test_a_failure_is_final_and_needs_a_start():
    assert why(lambda: g.done(FX, F3, MAIL, "2026-11-22T10:00:06Z")) == "gate: not allowed"
    assert why(lambda: g.fail(FX, F3, MAIL, "2026-11-22T10:00:06Z", "again")) == "gate: not started"
    assert why(lambda: g.fail(FX, E1, MAIL, "2026-11-22T10:00:01Z", "x")) == "gate: not started"
    assert why(lambda: g.fail(FX, E3, MAIL, "2026-11-22T10:00:03Z", "x")) == "gate: not started"


def test_nothing_starts_while_it_waits_or_after_a_denial():
    w = g.request(FX, (), "agent:pay-1", "wire 1", "wire", "2026-11-22T10:00:00Z")
    assert why(lambda: g.start(FX, w, chain.head(w), "2026-11-22T10:00:01Z")) == "gate: not allowed"
    d = g.deny(FX, w, "person:ana", chain.head(w), "2026-11-22T10:00:01Z")
    assert why(lambda: g.start(FX, d, chain.head(w), "2026-11-22T10:00:02Z")) == "gate: not allowed"
    a = g.approve(FX, w, "person:ana", chain.head(w), "2026-11-22T10:00:01Z")
    assert g.status(FX, g.start(FX, a, chain.head(w), "2026-11-22T10:00:02Z"), chain.head(w)) == "started"


def test_audit_finds_a_second_start_or_a_start_by_someone_else():
    again = record.add(E3, record.make("agent:mail-1", "start", "send-email", "2026-11-22T10:00:03Z", {"kind": "start", "ref": MAIL}))
    assert g.audit(FX, again) == {"ok": False, "at": 3, "reason": "not allowed"}
    other = record.add(E1, record.make("agent:other", "start", "send-email", "2026-11-22T10:00:01Z", {"kind": "start", "ref": MAIL}))
    assert g.audit(FX, other) == {"ok": False, "at": 1, "reason": "wrong actor"}


# ---- listing requests
RQ = {"wire-over-10000": {"approval": True, "approvers": ["person:ana", "person:ben", "person:cho"], "needs": 2}, "lookups": {"approval": False}}
Q1 = g.request(RQ, (), "agent:pay-1", "wire 25000 to ACME", "wire-over-10000", "2026-11-22T10:00:00Z", {"amount": 25000})
Q2 = g.approve(RQ, Q1, "person:ana", chain.head(Q1), "2026-11-22T10:05:00Z")
Q3 = g.request(RQ, Q2, "agent:pay-1", "look up INV-7", "lookups", "2026-11-22T10:05:30Z", None)
Q4 = g.start(RQ, Q3, chain.head(Q3), "2026-11-22T10:05:31Z")


def test_requests_lists_each_one_with_where_it_stands():
    rs = g.requests(RQ, Q4)
    assert record._hash.hash_value(rs) == "44e88d951d3868d3d41518de23beecd8bc9e7e2cfb4212af62093ca5a1d50a75"
    assert [q["checked"] for q in rs] == [None, None]
    assert [(q["status"], q["approvals"], q["data"]) for q in rs] == [("waiting", ["person:ana"], {"amount": 25000}), ("started", [], None)]
    assert rs[0]["id"] == chain.head(Q1) and rs[1]["id"] == chain.head(Q3) and g.requests(RQ, ()) == []
    with pytest.raises(ValueError):
        g.requests(RQ, chain.append(Q4, "free text"))


# ---- checks: someone other than the requester runs the request's check, and signs what they saw
CK = {"close-checked": {"approval": True, "approvers": ["person:ana"], "check": True, "checkers": ["person:ana"], "keys": {"person:ana": PK}},
      "tidy": {"check": True}}
C1 = g.request(CK, (), "agent:wo-1", "close: push the commits", "close-checked", "2026-11-22T10:00:00Z", {"check": "git status"})
CID = chain.head(C1)
SAW_BAD, SAW_GOOD = {"exit": 1, "output": "13 lines"}, {"exit": 0, "output": "0 lines"}
SIG_FAIL = g._signature.sign(g.check_message(CID, "person:ana", "2026-11-22T10:01:00Z", False, SAW_BAD), SK)
SIG_PASS = g._signature.sign(g.check_message(CID, "person:ana", "2026-11-22T10:02:00Z", True, SAW_GOOD), SK)
SIG_YES = g._signature.sign(g.approval_message("approval", CID, "person:ana", "2026-11-22T10:03:00Z"), SK)
C2 = g.checked(CK, C1, "person:ana", CID, "2026-11-22T10:01:00Z", False, SAW_BAD, SIG_FAIL)
C3 = g.checked(CK, C2, "person:ana", CID, "2026-11-22T10:02:00Z", True, SAW_GOOD, SIG_PASS)
C4 = g.approve(CK, C3, "person:ana", CID, "2026-11-22T10:03:00Z", SIG_YES)


def test_checks_shared_vectors():
    assert CID == "d11045c8647814bd45d5105b50b74296c55b07c7054bcf1e482ee291f30f502f"
    assert (SIG_FAIL, SIG_PASS, SIG_YES) == ("25c4190e3b830e950495bf6be96f56c4149732467a6e69bf677f80e34f28792c5ddddafe85861a3d95a8c8568b08f939f5b2cd8cab0dac5336abae6b7799b40a", "4179b49060deaa0378dc456e3ede13a1a0ccf975b1b53d784ed368473b1b623ff95de12839f3cf87df147ef10ac47cb7aba1b62ff0acb282fcdc551ff1599909", "4bbd79542c25f68712c1616d7e507b65882887fa21bb22af1250b403ee88f9fc07621ffea6f282dfe38f6e9ff380d12f2e9ac230317ed7f9a2835fab8e7cb808")
    assert chain.head(C4) == "1a2eb407f6a26f55f2f070ae0dcc7ab0fdfc9fc98fc827176026360e2768bb5e"


def test_nothing_then_failed_then_passed_then_approved():
    assert [g.requests(CK, l)[0]["checked"] for l in (C1, C2, C3)] == [None, False, True]
    assert g.status(CK, C3, CID) == "waiting" and g.status(CK, C4, CID) == "allowed" and g.audit(CK, C4) == OK


def test_no_approval_before_a_passing_check():
    for log in (C1, C2):
        assert why(lambda: g.approve(CK, log, "person:ana", CID, "2026-11-22T10:03:00Z", SIG_YES)) == "gate: not checked"
    assert g.status(CK, g.deny(CK, C1, "person:ana", CID, "2026-11-22T10:03:00Z",
                               g._signature.sign(g.approval_message("denial", CID, "person:ana", "2026-11-22T10:03:00Z"), SK)), CID) == "denied"


def test_who_may_check():
    assert why(lambda: g.checked(CK, C1, "agent:wo-1", CID, "2026-11-22T10:01:00Z", True, SAW_GOOD)) == "gate: self check"
    assert why(lambda: g.checked(CK, C1, "person:eve", CID, "2026-11-22T10:01:00Z", True, SAW_GOOD)) == "gate: not a checker"
    assert why(lambda: g.checked(CK, C1, "person:ana", CID, "2026-11-22T10:02:00Z", True, SAW_GOOD)) == "gate: bad signature"
    assert why(lambda: g.checked(CK, C1, "person:ana", CID, "2026-11-22T10:02:00Z", "yes", SAW_GOOD, SIG_PASS)) == "gate: not a gate record"
    assert why(lambda: g.checked(CK, C1, "person:ana", CID + "x", "2026-11-22T10:02:00Z", True, SAW_GOOD, SIG_PASS)) == "gate: no such request"


def test_a_signed_check_cannot_be_flipped_or_its_evidence_swapped():
    assert why(lambda: g.checked(CK, C1, "person:ana", CID, "2026-11-22T10:01:00Z", True, SAW_BAD, SIG_FAIL)) == "gate: bad signature"
    assert why(lambda: g.checked(CK, C1, "person:ana", CID, "2026-11-22T10:02:00Z", True, SAW_BAD, SIG_PASS)) == "gate: bad signature"
    assert why(lambda: g.checked(CK, C1, "person:ana", CID, "2026-11-22T10:02:01Z", True, SAW_GOOD, SIG_PASS)) == "gate: bad signature"


def test_a_check_only_rule_opens_on_the_first_pass_by_someone_else():
    t1 = g.request(CK, (), "agent:wo-1", "tidy up", "tidy", "2026-11-22T10:00:00Z")
    tid = chain.head(t1)
    assert g.status(CK, t1, tid) == "waiting" and why(lambda: g.start(CK, t1, tid, "2026-11-22T10:00:01Z")) == "gate: not allowed"
    failed = g.checked(CK, t1, "person:bob", tid, "2026-11-22T10:00:30Z", False)
    assert g.status(CK, failed, tid) == "waiting"
    t2 = g.checked(CK, t1, "person:bob", tid, "2026-11-22T10:01:00Z", True)
    assert g.status(CK, t2, tid) == "allowed" and chain.head(t2) == "d769d983dcc469bb08cf6561f9507b2ed901cac3fad8e6012b794d49be82f5cb"
    assert why(lambda: g.checked(CK, t2, "person:bob", tid, "2026-11-22T10:02:00Z", False)) == "gate: already decided"
    assert why(lambda: g.approve(CK, t1, "person:bob", tid, "2026-11-22T10:01:00Z")) == "gate: no approval needed"


def test_a_rule_without_a_check_takes_none():
    assert why(lambda: g.checked(FX, E1, "person:ana", MAIL, "2026-11-22T10:00:01Z", True)) == "gate: no check needed"


def test_audit_finds_an_approval_slipped_in_before_the_check_passed():
    slipped = record.add(C2, record.make("person:ana", "approve", "close-checked", "2026-11-22T10:03:00Z", {"kind": "approval", "ref": CID, "sig": SIG_YES}))
    assert g.audit(CK, slipped) == {"ok": False, "at": 2, "reason": "not checked"}
    forged = record.add(C1, record.make("person:ana", "check", "close-checked", "2026-11-22T10:02:00Z",
                                        {"kind": "check", "ref": CID, "passed": True, "evidence": SAW_GOOD, "sig": "00" * 64}))
    assert g.audit(CK, forged) == {"ok": False, "at": 1, "reason": "bad signature"}


def test_a_rule_that_names_approvers_and_not_whether_they_are_wanted_is_refused():
    # 25 Dec 2026: {"approvers": [...]} with "approval" forgotten or misspelled ran the action at once
    for bad in ({"approvers": ["person:ana"]}, {"aproval": True, "approvers": ["person:ana"]}, {"needs": 2}, {"approval": False, "checkers": ["ci"]}):
        assert why(lambda: g.request({"x": bad}, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")) == "gate: rule is not well formed"
    for fine in ({}, {"approval": False, "approvers": ["person:ana"]}, {"approvers": None}, {"keys": {"ci": "ab"}}):
        assert len(g.request({"x": fine}, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")) == 1


def test_a_rule_that_cannot_be_read_is_refused_not_guessed_at():
    # 6 Dec 2026: approval given as 1, "true" or "yes" meant no approval was needed
    for odd in (1, "true", "yes", 0, None):
        r = {"x": {"approval": odd, "approvers": ["person:ana"]}}
        with pytest.raises(ValueError, match="rule is not well formed"):
            g.request(r, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")
        with pytest.raises(ValueError, match="rule is not well formed"):
            g.request({"x": {"approval": False, "check": odd}}, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")
    # needs given as 2.0 is 2, as in TypeScript (it counted as 1)
    r = {"x": {"approval": True, "approvers": [], "needs": 2.0}}
    l = g.request(r, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")
    rid = chain.head(l)
    assert g.status(r, g.approve(r, l, "person:p", rid, "2026-11-22T10:00:01Z"), rid) == "waiting"


def test_lists_and_keys_that_are_not_what_they_should_be_are_refused_under_any_rule():
    # 25 Dec 2026: one text where a list belongs let "person" and "ana" approve for "person:ana",
    # and a list where the keys belong asked for no signature
    for odd in ({"approvers": "person:ana"}, {"approvers": {}}, {"approvers": ""}, {"approvers": 0}, {"approvers": [1]}, {"checkers": "person:ana"},
                {"keys": []}, {"keys": ""}, {"keys": [["person:ana", PK]]}, {"keys": {"person:ana": None}}, {"Approval": False}, {"KEYS": {}}):
        with pytest.raises(ValueError, match="rule is not well formed"):
            g.request({"x": {"approval": True, **odd}}, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")
    for fine in ({"approvers": None}, {"approvers": ("person:ana",)}, {"approvers": {"person:ana"}}, {"check": False, "checkers": []}, {"keys": {}}, {"keys": None}, {"note": "a remark"}):
        g.request({"x": {"approval": True, **fine}}, (), "agent:a", "w", "x", "2026-11-22T10:00:00Z")


def test_a_carried_request_is_held_to_a_rule_that_can_be_read():
    # 25 Dec 2026: only the record of a request asked this, and in a new file an open request came
    # without one, so a rule for person:anabel, written as a text, let person:ana approve it
    good = {"x": {"approval": True, "approvers": ["person:anabel"]}, "y": {"approval": False}}
    asked = g.request(good, g.request(good, (), BOT, "w", "x", T), BOT, "w", "y", T)
    rid = asked[0]["seal"]
    carry = record.add((), record.make("keeper", "carry", "carry", T, {"kind": "carry", **g.carry_state(good, asked)}))
    assert g.audit(good, carry)["ok"]
    for odd in ({"approval": True, "approvers": "person:anabel"}, {"approval": True, "keys": []}, {"Approval": True}, {"approval": None}, {"approvers": ["person:ana"]}, None):
        rules = dict(good, x=odd)
        assert g.audit(rules, carry) == {"ok": False, "at": 0, "reason": "rule is not well formed"}, odd
        for call in (lambda: g.approve(rules, carry, "person:ana", rid, T), lambda: g.start(rules, carry, asked[1]["seal"], T)):
            with pytest.raises(ValueError, match="gate: "):
                call()


@pytest.mark.parametrize("stamped", [False, True])
def test_a_carried_request_whose_rule_is_gone_is_refused_as_in_a_single_file(stamped):
    # 27 Dec 2026: the new file passed the audit, and what was approved under the rule could still be
    # started after the rule was taken away. Until then the test before this one asked it of a waiting request alone.
    good = {"x": {"approval": True, "approvers": ["person:anabel"], **({"stamped": True} if stamped else {})}, "y": {"approval": False}}
    gone = {"y": good["y"]}
    waiting = g.request(good, (), BOT, "w", "x", T)
    rid = chain.head(waiting)
    approved = g.approve(good, waiting, "person:anabel", rid, T)
    started = g.start(good, approved, rid, T)
    for log in (waiting, approved, started):
        carry = record.add((), record.make("keeper", "carry", "carry", T, {"kind": "carry", **g.carry_state(good, log)}))
        assert g.audit(good, carry) == OK
        assert g.audit(gone, log) == {"ok": False, "at": 0, "reason": "unknown rule"}
        assert g.audit(gone, carry) == {"ok": False, "at": 0, "reason": "rule does not match its stamp" if stamped else "unknown rule"}
        for call in (lambda: g.approve(gone, carry, "person:anabel", rid, T), lambda: g.start(gone, carry, rid, T), lambda: g.done(gone, carry, rid, T),
                     lambda: g.request(gone, carry, BOT, "w", "y", T)):  # nothing else goes on in this log either
            assert why(call) == "gate: the log does not check out"
    done = g.done(good, started, rid, T)  # what has finished needs its rule no more
    carry = record.add((), record.make("keeper", "carry", "carry", T, {"kind": "carry", **g.carry_state(good, done)}))
    assert g.audit(gone, carry) == OK


def test_every_call_checks_and_replays_the_log_once(monkeypatch):
    # 24 Dec 2026: one check to see that the log is good and more for its state (BUGS.md, rows 681 and 701)
    checking = {"x": {"approval": True, "approvers": [], "check": True}}
    asked = g.request(checking, (), BOT, "w", "x", T)
    rid, seen = chain.head(asked), []
    check, replay = record.check, g._replay
    monkeypatch.setattr(record, "check", lambda *a: seen.append("check") or check(*a))
    monkeypatch.setattr(g, "_replay", lambda *a: seen.append("replay") or replay(*a))
    started = g.start(RULES, A4, BIG, T)
    for call in (lambda: g.audit(RULES, A4),
                 lambda: g.request(RULES, A4, BOT, "w", "refunds-over-50", T),
                 lambda: g.approve(RULES, A3, "person:ana", BIG, T),
                 lambda: g.deny(RULES, A3, "person:ana", BIG, T),
                 lambda: g.checked(checking, asked, "person:ana", rid, T, True),
                 lambda: g.start(RULES, A4, BIG, T),
                 lambda: g.done(RULES, started, BIG, T),
                 lambda: g.fail(RULES, started, BIG, T, "no")):
        seen.clear()
        call()
        assert seen == ["check", "replay"]


def test_a_carry_record_the_caller_worked_out_is_taken_as_it_is_and_the_rest_is_checked():
    # 25 Dec 2026: the keeper works out the carry record a file must start with, compares, and hands on its own
    log = record.add((), record.make("keeper", "carry", "carry", T, {"kind": "carry", **g.carry_state(RULES, A3)}))
    log = g.request(RULES, g.approve(RULES, log, "person:ana", BIG, T), BOT, "w", "refunds-under-50", T)
    assert len(log) == 3 and [row["status"] for row in g.requests(RULES, log)] == ["allowed", "allowed"]
    assert g.requests(RULES, log, 1) == g.requests(RULES, log)
    changed = log[:2] + ({**log[2], "entry": log[1]["entry"]},)
    not_allowed = chain.append(log, record.make(BOT, "start", "refunds-under-50", T, {"kind": "start", "ref": "0" * 64}))
    for wrong in (changed, not_allowed):
        assert why(lambda: g.requests(RULES, wrong, 1)) == why(lambda: g.requests(RULES, wrong))


# ---- the third form of the carry record (26 Dec 2026; SPEC.md, "The third form") ----
A6 = g.request(RULES, A5, BOT, "close account 7", "delete-account", "2026-11-22T10:05:02Z")
OPENED = chain.head(A6)


def ended_rows(log):
    return [{"id": q["id"], "who": q["who"], "rule": q["rule"], "how": q["status"]} for q in g.requests(RULES, log) if q["status"] in ("denied", "done", "failed")]


def after(log, **change):
    """A new file that goes on from log: its carry record alone, in the form a keeper writes."""
    d = {"kind": "carry", "open": [q for q in g.requests(RULES, log) if q["status"] not in ("denied", "done", "failed")], "ended": ended_rows(log), **change}
    return record.add((), record.make("keeper", "carry", "carry", T, {k: v for k, v in d.items() if v is not None}))


def test_a_log_goes_on_from_a_carry_record_that_names_what_ended_in_the_file_before():
    new = after(A6)
    assert g.audit(RULES, new) == OK and not g.names_all(g.carried(new)) and [q["id"] for q in g.requests(RULES, new)] == [OPENED]
    assert [g.status(RULES, new, rid) for rid in (SMALL, BIG, OPENED)] == [g.status(RULES, A6, rid) for rid in (SMALL, BIG, OPENED)] == ["done", "done", "waiting"]
    calls = [lambda l, rid: g.start(RULES, l, rid, T), lambda l, rid: g.done(RULES, l, rid, T), lambda l, rid: g.fail(RULES, l, rid, T, "x"),
             lambda l, rid: g.approve(RULES, l, "person:ana", rid, T), lambda l, rid: g.deny(RULES, l, "person:ana", rid, T), lambda l, rid: g.checked(RULES, l, "person:ana", rid, T, True)]
    for call in calls:
        for rid in (SMALL, BIG):
            assert why(lambda: call(new, rid)) == why(lambda: call(A6, rid))
    # The next file names what ended in this one. What ended two files back is no request this gate knows,
    # and is refused all the same: the keeper finds the older carry record that names it.
    new = g.done(RULES, g.start(RULES, g.approve(RULES, new, "person:ana", OPENED, T), OPENED, T), OPENED, T)
    third = after(new)
    assert [q["id"] for q in ended_rows(new)] == [OPENED] and why(lambda: g.start(RULES, third, OPENED, T)) == "gate: not allowed"
    assert g.status(RULES, third, BIG) == "unknown" and why(lambda: g.start(RULES, third, BIG, T)) == "gate: no such request"
    # the list of the older form cannot be made from a log that does not have it
    assert why(lambda: g.carry_state(RULES, new)) == "gate: the carry record this log starts with does not name every finished request"


def test_the_ended_rows_of_a_carry_record_have_their_shape():
    first, second = ended_rows(A6)
    not_well_formed = {"ok": False, "at": 0, "reason": "carry record is not well formed"}
    for fine in ([], [first], [{**first, "key": "k1"}], [{**first, "key": "", "machine": "run", "slip": BIG}, second]):
        assert g.audit(RULES, after(A6, ended=fine)) == OK, fine
    odd = [{**first, name: value} for name, value in (("id", "abc"), ("id", 7), ("id", OPENED), ("who", ""), ("who", None), ("rule", ""), ("how", "started"),
                                                      ("how", "lost"), ("key", 1), ("machine", None), ("slip", "abc"), ("extra", "x"))]
    odd += [{k: v for k, v in first.items() if k != name} for name in first] + [None, 7, SMALL, [SMALL]]
    for row in odd:
        assert g.audit(RULES, after(A6, ended=[row])) == not_well_formed, row
    for ended in ([first, first], None, {}, "x"):
        assert g.audit(RULES, after(A6, ended=ended)) == not_well_formed, ended
    # a record is of one form
    assert g.audit(RULES, after(A6, **g.carry_state(RULES, A6))) == not_well_formed
    assert g.audit(RULES, after(A6, finished=g.carry_state(RULES, A6)["finished"], ended=None)) == OK


# ---- a yes that ends, and a no that takes a yes back (27 Dec 2026). The same story in every language.
T9, T9L = "2026-11-22T10:09:00Z", "2026-11-22T10:09:01Z"
ENDS = {"two": {"approval": True, "approvers": ["person:ana", "person:ben"], "needs": 2}, "one": {"approval": True}}
UNTIL = g._signature.sign(g.approval_message("approval", WIRE, "person:ana", T5, T9), SK)
W5 = g.approve(SIGNED, W1, "person:ana", WIRE, T5, UNTIL, T9)
N1 = g.request(ENDS, (), "agent:pay-1", "wire 25000 to ACME", "two", "2026-11-22T10:00:00Z", {"amount": 25000})
ENDING = chain.head(N1)
N3 = g.approve(ENDS, g.approve(ENDS, N1, "person:ana", ENDING, T5), "person:ben", ENDING, T5, until=T9)


def carry_of(log, **row):
    """A new file that goes on from log, the one open request of it changed; None takes a field out."""
    rows = [{k: v for k, v in {**q, **row}.items() if v is not None or k == "checked"} for q in g.requests(ENDS, log)]
    return record.add((), record.make("keeper", "carry", "carry", T9, {"kind": "carry", "file": 1, "open": rows, "ended": []}))


def test_ends_shared_vectors():
    assert UNTIL == "c50c073f41203c394d2992b0138593bfa99eb66150643a998465556729865caff58293bb39aaff2d53f40de28771b7f0f22be96af5728e80fb52dbe409b43209"
    assert chain.head(W5) == "a42dfc953b71046af7c4aed977d4fda4568887e527be9d76241b0fd6ae3d146f"
    assert chain.head(g.start(SIGNED, W5, WIRE, T9)) == "069dd6a943fdf72906ac25ca745f5624c30e5d217f1155981fb1569484ee5690"
    assert chain.head(N3) == "6923c24145f1305c602e101deaadfb5f8fe00beb6af6088963347be539bb273d"
    assert chain.head(carry_of(N3)) == "b6e6a21b1eb50a8405806de5c0a1c3e00558ef4f082c5d561e688a7a80ecf8a0"


def test_a_yes_is_good_up_to_its_end_and_not_a_second_longer():
    assert g.status(SIGNED, g.start(SIGNED, W5, WIRE, T9), WIRE) == "started"
    assert why(lambda: g.start(SIGNED, W5, WIRE, T9L)) == why(lambda: g.done(SIGNED, W5, WIRE, T9L)) == "gate: not allowed"
    slipped = slip(W5, "agent:pay-1", "start", T9L, {"kind": "start", "ref": WIRE}, "wire-transfer")
    assert g.audit(SIGNED, slipped) == {"ok": False, "at": 2, "reason": "not allowed"}
    # what started in time may end later
    assert g.audit(SIGNED, g.done(SIGNED, g.start(SIGNED, W5, WIRE, T9), WIRE, "2026-11-22T11:00:00Z")) == OK


def test_the_end_of_a_yes_is_signed():
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5, YES, T9)) == "gate: bad signature"
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5, UNTIL)) == "gate: bad signature"
    assert why(lambda: g.approve(SIGNED, W1, "person:ana", WIRE, T5, UNTIL, T9L)) == "gate: bad signature"


@pytest.mark.parametrize("odd", ["", "tomorrow", "2026-11-22", "2026-11-22T10:09:00z", 7, True, [], {}])
def test_an_end_is_a_time(odd):
    assert g.audit(ENDS, slip(N1, "person:ana", "approve", T5, {"kind": "approval", "ref": ENDING, "until": odd}, "two")) == {"ok": False, "at": 1, "reason": "not a gate record"}


def test_an_end_of_null_is_none_and_a_no_has_no_end():
    none = slip(N1, "person:ana", "approve", T5, {"kind": "approval", "ref": ENDING, "until": None}, "two")
    assert g.audit(ENDS, none) == OK and "until" not in g.requests(ENDS, none)[0]
    assert g.audit(ENDS, slip(N1, "person:ana", "deny", T5, {"kind": "denial", "ref": ENDING, "until": "tomorrow"}, "two")) == OK


def test_after_the_end_the_request_waits_and_the_same_person_may_say_yes_again():
    assert g.requests(ENDS, N3)[0]["status"] == g.requests(ENDS, N3, at=T9)[0]["status"] == "allowed" and g.requests(ENDS, N3)[0]["until"] == [None, T9]
    late = g.requests(ENDS, N3, at=T9L)[0]
    assert (late["status"], late["approvals"], "until" in late) == ("waiting", ["person:ana"], False)
    assert why(lambda: g.approve(ENDS, N3, "person:ben", ENDING, T9)) == "gate: already decided"
    assert why(lambda: g.approve(ENDS, N3, "person:ana", ENDING, T9L)) == "gate: already approved by this person"
    again = g.approve(ENDS, N3, "person:ben", ENDING, T9L, until=T9L)
    assert g.status(ENDS, again, ENDING) == "allowed" and g.requests(ENDS, again)[0]["until"] == [None, T9L]
    assert g.status(ENDS, g.start(ENDS, again, ENDING, T9L), ENDING) == "started"


def test_a_carry_record_holds_the_ends():
    new = carry_of(N3)
    assert g.audit(ENDS, new) == OK and g.requests(ENDS, new) == g.requests(ENDS, N3)
    assert g.status(ENDS, g.start(ENDS, new, ENDING, T9), ENDING) == "started" and why(lambda: g.start(ENDS, new, ENDING, T9L)) == "gate: not allowed"
    for odd in ([], [T9], [None, None], [None, T9, None], [None, "tomorrow"], [None, 7], {"person:ben": T9}, T9, 0):
        assert g.audit(ENDS, carry_of(N3, until=odd)) == {"ok": False, "at": 0, "reason": "carry record is not well formed"}


def test_a_no_takes_a_yes_back_until_the_action_starts():
    log = g.request(ENDS, (), BOT, "x", "one", "2026-11-22T10:00:00Z")
    rid = chain.head(log)
    yes = g.approve(ENDS, log, "person:ana", rid, T5)
    for who in ("person:ana", "person:ben"):
        no = g.deny(ENDS, yes, who, rid, T5)
        assert g.status(ENDS, no, rid) == "denied" and why(lambda: g.start(ENDS, no, rid, T5)) == "gate: not allowed"
        assert why(lambda: g.approve(ENDS, no, "person:ana", rid, T5)) == "gate: already decided"
    assert why(lambda: g.deny(ENDS, yes, BOT, rid, T5)) == "gate: self approval"
    begun = g.start(ENDS, yes, rid, T5)
    assert why(lambda: g.deny(ENDS, begun, "person:ana", rid, T5)) == why(lambda: g.deny(ENDS, g.done(ENDS, begun, rid, T5), "person:ana", rid, T5)) == "gate: already decided"
