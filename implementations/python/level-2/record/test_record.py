"""Tests for the `record` Level-2 primitive."""

import importlib.util
import os
import time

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
    # (6 Dec 2026: the receipt of such a log now also says how many of its entries are records)
    assert r.receipt(log) == {"count": 4, "records": 2, "head": chain.head(log), "from": T0, "to": T5}
    with pytest.raises(ValueError, match="time goes backwards"):
        r.add(log, r.make("a", "x", "r", T0))
    assert r.receipt(chain.append((), junk))["from"] is None and r.receipt(chain.append((), junk))["to"] is None


def test_the_receipt_counts_the_records_only_when_some_entries_are_not_records():
    # 6 Dec 2026: a receipt gave no sign that the log held entries that are not records. It now has
    # `records` for such a log; a log of records only has no such field, so the shared vector stands.
    assert "records" not in r.receipt(DEMO) and "records" not in r.receipt(())
    assert r.receipt(chain.append(DEMO, "free text"))["records"] == 3
    assert r.receipt(chain.append((), "free text")) == {
        "count": 1, "records": 0, "head": chain.head(chain.append((), "free text")), "from": None, "to": None}


def test_the_last_record_is_found_behind_entries_that_are_not_records():
    # the walk back from the end must pass over any number of non-records and stop at a record
    log = chain.append(chain.append(chain.append(DEMO, "free text"), {"who": "a"}), None)
    with pytest.raises(ValueError, match="time goes backwards"):
        r.add(log, r.make("a", "x", "r", T0))
    assert len(r.add(log, r.make("a", "x", "r", T5))) == 7
    assert len(r.add(chain.append((), "free text"), r.make("a", "x", "r", T0))) == 2


def test_building_a_long_log_does_not_take_quadratic_time():
    # 6 Dec 2026: since 29 Nov every add put the whole log through is_record to find the time of the
    # last record, so 4000 adds took 7 seconds and 20,000 took minutes. The chain itself copies the
    # log on every append, so the measure is a ratio against the chain: 20,000 adds may take no more
    # than 3 times as long as 20,000 plain appends of the same records (before: about 100 times).
    rec = r.make("a", "x", "r", T0)

    def clock(step):
        log, t0 = (), time.perf_counter()
        for _ in range(20000):
            log = step(log)
        assert len(log) == 20000
        return time.perf_counter() - t0

    plain = min(clock(lambda log: chain.append(log, dict(rec))) for _ in range(2))
    assert clock(lambda log: r.add(log, rec)) < 3 * plain


LONE = "\ud800"


@pytest.mark.parametrize("args", [
    ("a" + LONE, "x", "r", T0), ("a", "pay " + LONE, "r", T0), ("a", "x", "\udfff", T0),
    ("a", "x", "r", T0, "note " + LONE), ("a", "x", "r", T0, {"k": ["deep", {"n": LONE}]}),
    ("a", "x", "r", T0, {"key" + LONE: 1}), ("a", "x", "r", T0, ("in a tuple", LONE))])
def test_text_that_is_not_valid_unicode_is_refused(args):
    # 6 Dec 2026: hash reads every lone surrogate as U+FFFD, so "pay \ud800" and "pay \udc00" sealed
    # alike and one could replace the other in a log without check noticing
    with pytest.raises(ValueError, match="record: .*not valid Unicode"):
        r.make(*args)


def test_a_value_with_text_that_is_not_valid_unicode_is_not_a_record():
    bad = {**R1, "what": "pay " + LONE}
    deep = {**R1, "detail": {"amount": 12.5, "note": [LONE]}}
    assert not r.is_record(bad) and not r.is_record(deep) and r.is_record({**R1, "what": "pay \U0001F600 \ufffd"})
    for x in (bad, deep):
        with pytest.raises(ValueError, match="not a record"):
            r.add(DEMO, x)
        assert r.check(chain.append(DEMO, x)) == {"ok": False, "at": 3, "reason": "not a record"}
    assert r.receipt(chain.append(DEMO, bad))["records"] == 3


def test_lunna_refuses_text_that_is_not_valid_unicode_too():
    # the lunna record cannot hold this test itself: its formatter cannot save a file with a lone
    # surrogate in it, so the lunna brick is run from here (6 Dec 2026)
    import json
    import subprocess
    import sys
    lunna = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lunna")
    if not os.path.exists(os.path.join(lunna, "lunna.py")):
        pytest.skip("lunna is not here (the installed package holds the Python bricks only)")

    def run(expr):
        out = subprocess.run([sys.executable, "-B", os.path.join(lunna, "lunna.py"), "eval", expr, "--use",
                              os.path.join(lunna, "level-2", "record.lunna"), "--json"], capture_output=True, text=True)
        return json.loads(out.stdout)["value"]

    when = '"2026-11-22T10:00:00Z"'
    assert "not valid Unicode" in run('try(() => make("a", "pay \\u{d800}", "r", %s, nothing), m => m)' % when)
    assert "not valid Unicode" in run('try(() => make("a", "x", "r", %s, {"k\\u{dc00}": [1]}), m => m)' % when)
    bad = '{detail: [{n: "\\u{d800}"}], rule: "r", what: "x", when: %s, who: "a"}' % when
    assert run("is_record(%s)" % bad) == "false"
    assert run('try(() => add(demo, %s), m => m)' % bad) == '"record: not a record"'
    assert run("check(append(demo, %s)).reason" % bad) == '"not a record"'


# ---- how deep the detail may be (7 Dec 2026) ----
def nested(depth, leaf="a", obj=False):
    v = leaf
    for _ in range(depth):
        v = {"k": v} if obj else [v]
    return v


DEEPEST = r.MAX_DETAIL_DEPTH


def test_detail_up_to_the_limit_is_recorded_and_checks_out():
    assert DEEPEST == 198
    for obj in (False, True):
        for depth in (DEEPEST - 1, DEEPEST):
            rec = r.make("a", "x", "r", T5, nested(depth, obj=obj))
            log = r.add(DEMO, rec)
            assert r.is_record(rec) and r.check(log) == {"ok": True, "at": -1, "reason": ""}
            assert r.by(log, "detail", nested(depth, obj=obj)) == [rec]
            with pytest.raises(ValueError, match="not valid Unicode"):
                r.make("a", "x", "r", T5, nested(depth, LONE, obj))
            assert not r.is_record({**rec, "detail": nested(depth, LONE, obj)})
    # shared vector: the same in TypeScript and Go
    assert chain.head(r.add((), r.make("a", "x", "r", T0, nested(DEEPEST)))) == "ec4769db9ef80c12d7b6f5a9cc9c9b8fe2db5c0dcf5e1a8eb683cf2cf58532d7"


@pytest.mark.parametrize("depth", [199, 200, 201, 480, 600, 1001, 100_000])
def test_detail_deeper_than_the_limit_is_refused(depth):
    # 7 Dec 2026: Python stopped with a bare RecursionError on valid detail about 490 levels deep,
    # and Go took text that is not valid when it lay more than 1000 levels down
    for obj in (False, True):
        for leaf in ("a", LONE, 1):
            with pytest.raises(ValueError, match="record: detail nested deeper than 198 lists and objects"):
                r.make("a", "x", "r", T5, nested(depth, leaf, obj))
            x = {"who": "a", "what": "x", "rule": "r", "when": T5, "detail": nested(depth, leaf, obj)}
            assert not r.is_record(x)
            with pytest.raises(ValueError, match="not a record"):
                r.add(DEMO, x)
            log = chain.append(DEMO, x) if depth <= 198 else DEMO + ({"entry": x, "prev": chain.head(DEMO), "seal": "0" * 64},)
            assert r.check(log)["ok"] is False and r.check(log)["at"] == 3
            assert r.receipt(log)["records"] == 3 and r.by(log, "who", "a") == []


def test_detail_that_holds_itself_is_refused():
    loop = ["a"]
    loop.append(loop)
    with pytest.raises(ValueError, match="nested deeper than 198"):
        r.make("a", "x", "r", T5, loop)
    assert not r.is_record({"who": "a", "what": "x", "rule": "r", "when": T5, "detail": loop})


def from_deep(call, frames=None):
    """call() made from a call stack `frames` deep in all (default: 100 short of the interpreter's limit)."""
    import sys
    want = sys.getrecursionlimit() - 100 if frames is None else frames
    depth, f = 0, sys._getframe()
    while f is not None:
        depth, f = depth + 1, f.f_back

    def down(n):
        return call() if n <= 0 else down(n - 1)
    return down(want - depth - 1)


def test_the_answer_does_not_depend_on_how_deep_the_caller_is():
    # 7 Dec 2026: Python hash called itself once per list or object, so a caller about 580 calls
    # deep got a bare RecursionError when it added a record with detail at the limit
    for obj in (False, True):
        detail = nested(DEEPEST, obj=obj)
        rec = r.make("a", "x", "r", T5, detail)
        log = r.add(DEMO, rec)

        def work():
            made = r.make("a", "x", "r", T5, detail)
            added = r.add(DEMO, made)
            return made, added, r.is_record(made), r.check(added), r.by(added, "detail", detail), r.receipt(added)
        assert from_deep(work) == (rec, log, True, {"ok": True, "at": -1, "reason": ""}, [rec], r.receipt(log))
        with pytest.raises(ValueError, match="record: detail nested deeper than 198 lists and objects"):
            from_deep(lambda: r.make("a", "x", "r", T5, nested(DEEPEST + 1, obj=obj)))
        with pytest.raises(ValueError, match="not valid Unicode"):
            from_deep(lambda: r.make("a", "x", "r", T5, nested(DEEPEST, LONE, obj)))


def test_records_the_caller_has_checked_are_not_checked_again():
    for known in range(4):
        assert r.check(DEMO, known) == r.check(DEMO)
        for at in range(3):
            worse = chain.build([link["entry"] if i != at else {**link["entry"], "more": 1} for i, link in enumerate(DEMO)])
            assert r.check(worse, known) == ({"ok": False, "at": at, "reason": "not a record"} if at >= known else r.check(DEMO)), (known, at)
    early = chain.append(DEMO, dict(R1))
    assert r.check(early, 3) == r.check(early) == {"ok": False, "at": 3, "reason": "time goes backwards"}  # the time goes on from them
