"""Tests for the `record` Level-2 primitive."""

import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location("record_module", os.path.join(os.path.dirname(__file__), "__init__.py"))
r = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(r)
chain, hash_value = r._chain, r._hash.hash_value

T0, T5 = "2026-11-22T10:00:00Z", "2026-11-22T10:05:00Z"
R1 = r.make("agent:support-1", "refund order 1042", "refunds-under-50", T0, {"amount": 12.5})
R2 = r.make("person:ana", "approve refund 1042", "four-eyes", T5)
R3 = r.make("agent:support-1", "send refund 1042", "approved-refunds", T5, {"amount": 12.5})
DEMO = r.add(r.add(r.add((), R1), R2), R3)


def test_shared_vectors():
    assert hash_value(R1) == "4f8a66b2be788b97984439f4e17f0005c296cd207e19fb93e353914d2edd5193"
    assert chain.head(DEMO) == "8daa09edd8120bdd7e668ad95b054e7928b0d8521c0f8d278567f5326a346d34"
    assert hash_value(r.receipt(DEMO)) == "5af59cef1042e9a9382a9fcf4e1b54a25d1eca12a17c182f3c776c80a8d96a49"


def test_the_log_checks_out_and_the_receipt_sums_it_up():
    assert r.check(DEMO) == {"ok": True, "at": -1, "reason": ""} and r.check(())["ok"]
    assert r.receipt(DEMO) == {"count": 3, "head": chain.head(DEMO), "from": T0, "to": T5}
    assert r.receipt(()) == {"count": 0, "head": chain.GENESIS, "from": None, "to": None}


@pytest.mark.parametrize("args", [("", "x", "r", T0), ("a", "", "r", T0), ("a", "x", 7, T0), ("a", "x", "r", "22/11/2026"),
                                  ("a", "x", "r", "2026-11-22 10:00:00"), ("a", "x", "r", "2026-11-22T10:00:00+01:00"),
                                  ("a", "x", "r", "２０２６-11-22T10:00:00Z"), ("a", "x", "r", 0), (None, "x", "r", T0)])
def test_bad_records_are_refused(args):
    with pytest.raises(ValueError):
        r.make(*args)


def test_time_cannot_go_backwards_but_the_same_second_is_fine():
    with pytest.raises(ValueError, match="time goes backwards"):
        r.add(DEMO, r.make("a", "x", "r", "2026-11-22T09:59:59Z"))
    assert r.check(r.add(DEMO, r.make("a", "x", "r", T5)))["ok"]


@pytest.mark.parametrize("x", [{"who": "a"}, "note", None, 1, [], {**R1, "extra": 1}, {**R1, "who": ""}])
def test_what_is_not_a_record_is_refused(x):
    with pytest.raises(ValueError, match="not a record"):
        r.add(DEMO, x)


def test_add_does_not_change_the_log_or_the_record_it_was_given():
    before = chain.head(DEMO)
    mine = r.make("a", "x", "r", T5)
    longer = r.add(DEMO, mine)
    mine["who"] = "someone else"
    assert len(DEMO) == 3 and chain.head(DEMO) == before and longer[3]["entry"]["who"] == "a" and r.check(longer)["ok"]


def test_an_edited_record_is_found():
    forged = tuple({**l, "entry": {**l["entry"], "who": "person:eve"}} if i == 1 else l for i, l in enumerate(DEMO))
    assert r.check(forged) == {"ok": False, "at": 1, "reason": "broken link"}


def test_entries_slipped_in_through_the_chain_are_found():
    assert r.check(chain.append(DEMO, "free text")) == {"ok": False, "at": 3, "reason": "not a record"}
    late = chain.append(DEMO, r.make("a", "x", "r", "2026-11-22T09:00:00Z"))
    assert r.check(late) == {"ok": False, "at": 3, "reason": "time goes backwards"}


def test_who_did_what():
    assert len(r.by(DEMO, "who", "agent:support-1")) == 2 and r.by(DEMO, "rule", "four-eyes") == [R2]
    assert r.by(DEMO, "who", "nobody") == [] and len(r.by(DEMO, "detail", {"amount": 12.5})) == 2


def test_a_detail_that_cannot_be_hashed_is_refused():
    with pytest.raises(Exception):
        r.add((), r.make("a", "x", "r", T0, lambda: 1))


def test_a_record_edited_at_the_start_is_found():
    # found by a mutation sweep (29 Nov 2026): no test broke the first link
    forged = tuple({**l, "entry": {**l["entry"], "who": "person:eve"}} if i == 0 else l for i, l in enumerate(DEMO))
    assert r.check(forged) == {"ok": False, "at": 0, "reason": "broken link"}


def test_a_log_with_entries_that_are_not_records_uses_its_records_only():
    # found by scripts/record_diff.py (29 Nov 2026): Python crashed on such a log, TypeScript read a
    # time out of whatever was there, Go and Rust took the first or last entry only
    junk = {"who": "agent:support-1"}
    log = chain.append(chain.append(chain.append(chain.append((), junk), R1), R2), "free text")
    assert r.by(log, "who", "agent:support-1") == [R1]
    assert r.receipt(log) == {"count": 4, "head": chain.head(log), "from": T0, "to": T5}
    with pytest.raises(ValueError, match="time goes backwards"):
        r.add(log, r.make("a", "x", "r", T0))
    assert r.receipt(chain.append((), junk))["from"] is None and r.receipt(chain.append((), junk))["to"] is None
