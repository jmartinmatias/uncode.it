"""A log in several files (specs/level-4/keeper/SPEC.md, "A log in several files"; the rules are
proved in Lean on a model, `keeper_roll_*` in proofs/lean/Uncode/Level4.lean). Added 7 Dec 2026.

A log whose file names a limit goes on in a new file once a file holds that many records. These
tests use small limits. They show: the log rolls over and every file checks out; a call reads one
file however long the history is; nothing is done twice across files; what was pending goes on;
a keeper that rolls answers every call as a keeper with one file; a real kill at each moment of a
roll-over leaves a log that is not rolled or is rolled, never between; a log with no limit is
written as it always was; and the checker refuses every forged carry record.

(26 Dec 2026) The carry record has a new form: it names what ended in the one file before it, and no
longer everything that ever ended. Logs in the old form are still read, checked and gone on from, so
the tests that say how a log answers run on the new form, on the old one and on a log with both.
"""
import copy
import importlib.util
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_kit_spec = importlib.util.spec_from_file_location("rolled_kit", os.path.join(HERE, "test_rolled_kit.py"))
kit = importlib.util.module_from_spec(_kit_spec)
_kit_spec.loader.exec_module(kit)
when = kit.when
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
_spec = importlib.util.spec_from_file_location("keeper_rollover", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)
chain, gate = k._chain, k.gate

# RFC 8032 test key 1: a published test key, not a secret.
SK, PK = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
RULES = {"notes": {"approval": False},
         "wires": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": PK}},
         "two": {"approval": True, "approvers": ["person:ana", "person:bo", "person:cy"], "needs": 2}}


def _bytes(file):
    with open(file, "rb") as fh:
        return fh.read()


def _stored(file):
    with open(file, encoding="utf-8") as fh:
        return json.load(fh)


def _records(file):
    stored = _stored(file)
    return stored[kit.name_of(stored)]


@pytest.fixture(params=kit.FORMS)
def form(request, monkeypatch):
    kit.write_form(monkeypatch, k, request.param)
    return request.param


@pytest.fixture
def old_form(monkeypatch):
    kit.write_form(monkeypatch, k, "old")


def _names(tmp_path):
    return sorted(os.listdir(tmp_path))


def _note(log, n):
    """One finished note: request, start, done. Three records."""
    rid = k.request(log, RULES, "agent:a", "note-%d" % n, "notes", {"n": n}, at=when(n))
    assert k.act(log, RULES, rid, lambda q: q["data"]["n"], at=when(n)) == {"ok": True, "result": n}
    return rid


# ---- rolling over ----
def test_a_log_that_passes_its_limit_goes_on_in_a_new_file(tmp_path):
    log = str(tmp_path / "log.json")
    k.init(log, limit=6)
    assert _stored(log) == {"log": [], "head": "0" * 64, "limit": 6}
    first = [_note(log, n) for n in range(2)]  # six records: the file is full
    assert _names(tmp_path) == ["log.json"] and len(_stored(log)["log"]) == 6
    full, head = _bytes(log), _stored(log)["head"]
    third = k.request(log, RULES, "agent:a", "note-2", "notes", at=when(2))  # the seventh record does not fit
    assert _names(tmp_path) == ["log.json", "log.json.1"]
    assert _bytes(log + ".1") == full  # the old file is the log as it stood, to the byte
    new = _stored(log)
    assert sorted(new) == ["goes_on", "head", "limit"] and new["limit"] == 6 and len(new["goes_on"]) == 2
    carry = new["goes_on"][0]["entry"]
    assert (carry["who"], carry["what"], carry["rule"], carry["when"]) == ("keeper", "carry", "carry", when(1))
    assert carry["detail"] == {"kind": "carry", "file": 1, "from": head, "first": first[0], "records": 6, "open": [],
                               "ended": [{"id": rid, "who": "agent:a", "rule": "notes", "how": "done"} for rid in first]}
    assert new["goes_on"][0]["prev"] == chain.GENESIS and new["goes_on"][1]["seal"] == third == new["head"]
    assert k.audit(log, RULES) == {"ok": True, "at": -1, "reason": ""}
    assert [q["what"] for q in k.requests(log, RULES)] == ["note-0", "note-1", "note-2"]
    assert [q["status"] for q in k.requests(log, RULES)] == ["done", "done", "allowed"]
    for n in range(3, 9):  # and on, through more files
        _note(log, n)
    assert _names(tmp_path) == ["log.json", "log.json.1", "log.json.2", "log.json.3", "log.json.4"]
    assert k.audit(log, RULES)["ok"] and [len(part) for part in k.parts(log)] == [6, 6, 6, 6, 5]
    assert [q["what"] for q in k.requests(log, RULES)] == ["note-%d" % n for n in range(9)]


def test_a_request_in_a_rolled_log_reads_one_file_however_long_the_history(tmp_path, monkeypatch):
    """The cost of a call is the records it reads. With the log in several files a request reads
    the newest file once, whether two files came before it or twenty."""
    read, real = [], k._read_file

    def counting(path):
        links, limit = real(path)
        read.append(len(links))
        return links, limit

    seen = {}
    for name, notes in (("short", 7), ("long", 67)):
        log = str(tmp_path / (name + ".json"))
        k.init(log, limit=10)
        for n in range(notes):
            _note(log, n)
        monkeypatch.setattr(k, "_read_file", counting)
        read.clear()
        k.request(log, RULES, "agent:a", "one more", "notes", at=when(100))
        monkeypatch.setattr(k, "_read_file", real)
        seen[name] = list(read)
        assert len(read) == 1 and read[0] <= 10
    assert len(k.parts(str(tmp_path / "short.json"))) == 3 and len(k.parts(str(tmp_path / "long.json"))) == 23
    assert seen["short"] == seen["long"]  # both newest files stood at the same place: the history made no difference


def test_a_request_finished_in_the_first_file_is_not_done_twice_in_the_third(tmp_path, form):
    log, twin = str(tmp_path / "log.json"), str(tmp_path / "twin.json")
    k.init(log, limit=4)
    k.init(twin)
    ran = []
    ids = {}
    for path in (log, twin):
        ids[path] = k.request(path, RULES, "agent:a", "pay once", "notes", at=when(0))
        assert k.act(path, RULES, ids[path], lambda q: ran.append(q["what"]) or "paid", at=when(1))["ok"]
        failed = k.request(path, RULES, "agent:a", "fails", "notes", at=when(2))
        assert not k.act(path, RULES, failed, lambda q: 1 / 0, at=when(3))["ok"]
        ids[path + "failed"] = failed
        for n in range(4, 9):
            _note(path, n)
    assert len(k.parts(log)) >= 3 and len(k.parts(twin)) == 1 and ran == ["pay once", "pay once"]
    newest = k.load(log, rolled=True)
    assert not any(link["entry"]["detail"].get("ref") == ids[log] or link["seal"] == ids[log] for link in newest[1:])
    told = {}
    for path in (log, twin):
        for name, call in (
                ("act", lambda p: k.act(p, RULES, ids[p], lambda q: ran.append("again"))),
                ("act failed", lambda p: k.act(p, RULES, ids[p + "failed"], lambda q: ran.append("again"))),
                ("resolve", lambda p: k.resolve(p, RULES, ids[p], "person:ops", done="seen")),
                ("approve", lambda p: k.answer(p, RULES, "approve", ids[p], "person:ana")),
                ("deny failed", lambda p: k.answer(p, RULES, "deny", ids[p + "failed"], "person:ana")),
                ("start", lambda p: _told(p, "start", ids[p])),
                ("done", lambda p: _told(p, "done", ids[p])),
                ("done with a result", lambda p: _told(p, "done", ids[p], "--result", "1")),
                ("fail", lambda p: _told(p, "fail", ids[p], "--reason", "x"))):
            with pytest.raises((k.KeeperError, ValueError)) as err:
                call(path)
            told[path, name] = str(err.value)
    assert ran == ["pay once", "pay once"]  # nothing ran again
    for name in ("act", "act failed", "resolve", "approve", "deny failed", "start", "done", "done with a result", "fail"):
        assert told[log, name] == told[twin, name], name  # and each refusal says what one file would say
    assert told[log, "act"] == "keeper: that request is done, not allowed"
    assert told[log, "act failed"] == "keeper: that request is failed, not allowed"
    assert told[log, "approve"] == "gate: no approval needed" and "gate: not started" in told[log, "fail"]
    assert "gate: not allowed" in told[log, "start"] and "gate: not allowed" in told[log, "done"]
    # the gate by itself, asked with the newest file and nothing else, refuses as well: it knows of
    # what ended in the file before, and since 26 Dec 2026 not of what ended before that
    with pytest.raises(ValueError, match="gate: no such request" if form == "new" else "gate: not allowed" if form == "old" else "gate: no"):
        k.update(log, lambda links: gate.start(RULES, links, ids[log], when(99)), rules=RULES)
    # the request is still found, whole, from the older file
    found = k.find(log, RULES, ids[log][:8])
    assert (found["what"], found["status"], found["who"], found["when"]) == ("pay once", "done", "agent:a", when(0))
    assert found == dict(k.find(twin, RULES, ids[twin]), id=ids[log])


def _told(log, *command):
    """What the command line says when it refuses."""
    rules = log + ".rules"
    with open(rules, "w", encoding="utf-8") as fh:
        json.dump(RULES, fh)
    out = subprocess.run([sys.executable, "-B", os.path.join(HERE, "__init__.py"), log, rules, *command], capture_output=True, text=True, timeout=60)
    assert out.returncode != 0
    raise k.KeeperError((out.stderr or out.stdout).strip())


def test_an_approval_pending_across_a_roll_over_still_works(tmp_path, form):
    log = str(tmp_path / "log.json")
    k.init(log, limit=5)
    wire = k.request(log, RULES, "agent:a", "wire 100", "wires", {"amount": 100}, at=when(0))
    pair = k.request(log, RULES, "agent:a", "needs two", "two", at=when(1))
    k.answer(log, RULES, "approve", pair, "person:bo", at=when(2))  # one of two, before the roll-over
    stuck = k.request(log, RULES, "agent:a", "left started", "notes", at=when(3))
    with pytest.raises(KeyboardInterrupt):
        k.act(log, RULES, stuck, lambda q: (_ for _ in ()).throw(KeyboardInterrupt()), at=when(4))  # the process dies
    assert len(k.load(log)) == 5
    _note(log, 5)  # rolls over
    assert _names(tmp_path) == ["log.json", "log.json.1"]
    carry = k.load(log, rolled=True)[0]["entry"]["detail"]
    assert [(row["id"], row["status"], row["approvals"]) for row in carry["open"]] == [
        (wire, "waiting", []), (pair, "waiting", ["person:bo"]), (stuck, "started", [])]
    assert carry["open"][0]["data"] == {"amount": 100} and carry["ended" if form == "new" else "finished"] == ([] if form == "new" else {})
    assert [q["id"] for q in k.pending(log, RULES)] == [wire, pair, stuck]
    # the same person may not approve twice, across the files
    with pytest.raises(k.KeeperError, match="already approved by this person"):
        k.answer(log, RULES, "approve", pair, "person:bo", at=when(6))
    with pytest.raises(k.KeeperError, match="self approval"):
        k.answer(log, RULES, "approve", wire, "agent:a", SK, at=when(6))
    with pytest.raises(k.KeeperError, match="not allowed"):
        k.act(log, RULES, wire, lambda q: "sent", at=when(6))
    with pytest.raises(k.KeeperError, match="it will not be run again"):
        k.act(log, RULES, stuck, lambda q: "again", at=when(6))
    assert k.answer(log, RULES, "approve", wire, "person:ana", SK, at=when(7))["status"] == "allowed"
    _note(log, 8)  # rolls over again: the wire is allowed, in a third file
    assert len(k.parts(log)) == 3
    assert k.act(log, RULES, wire, lambda q: q["data"]["amount"], at=when(9)) == {"ok": True, "result": 100}
    assert k.answer(log, RULES, "approve", pair, "person:cy", at=when(10))["approvals"] == ["person:bo", "person:cy"]
    assert k.resolve(log, RULES, stuck, "person:ops", failed="nothing was sent", at=when(11))["status"] == "failed"
    assert k.audit(log, RULES) == {"ok": True, "at": -1, "reason": ""}
    by_id = {q["id"]: q for q in k.requests(log, RULES)}
    assert (by_id[wire]["status"], by_id[wire]["approvals"]) == ("done", ["person:ana"])
    assert (by_id[pair]["status"], by_id[stuck]["status"]) == ("allowed", "failed")


def test_a_slip_taken_in_an_old_file_is_not_taken_twice(tmp_path, form):
    log, inbox, copy_of = str(tmp_path / "log.json"), str(tmp_path / "inbox"), str(tmp_path / "copy")
    k.init(log, limit=4)
    done_slip = k.submit(inbox, "agent:far", "from afar", "notes", {"n": 1}, at=when(0))
    open_slip = k.submit(inbox, "agent:far", "wire from afar", "wires", {"n": 2}, at=when(0))
    shutil.copytree(inbox, copy_of)  # the same slips come round again later, as after a merge
    taken = k.ingest(log, RULES, inbox, at=when(1))["taken"]
    by_slip = {t["slip"]: t["id"] for t in taken}
    assert sorted(by_slip) == sorted([done_slip, open_slip])
    assert k.act(log, RULES, by_slip[done_slip], lambda q: "ok", at=when(2))["ok"]
    for n in range(3, 8):
        _note(log, n)
    assert len(k.parts(log)) >= 3
    carry = k.load(log, rolled=True)[0]["entry"]["detail"]
    assert [row["data"]["slip"] for row in carry["open"]] == [open_slip]
    if form == "old":
        assert carry["slips"] == [done_slip]
    else:
        assert "slips" not in carry and not any("slip" in row for row in carry["ended"])  # it ended further back
        assert k._Past(log).took(k.load(log, rolled=True), done_slip) and not k._Past(log).took(k.load(log, rolled=True), open_slip)
    size = k._count(k.load(log, rolled=True))
    assert k.ingest(log, RULES, copy_of, at=when(9)) == {"taken": [], "refused": [], "known": 2}
    assert k._count(k.load(log, rolled=True)) == size and os.listdir(copy_of) == []
    assert k.audit(log, RULES)["ok"]


def test_an_open_request_that_names_a_slip_does_not_stand_for_it_in_the_next_file(tmp_path):
    """BUGS row 521, for the rows a carry record holds: agent:b files a request whose data names
    the slip of agent:far, and it is still waiting when the log goes on in a new file."""
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    k.init(log, limit=4)
    slip = k.submit(inbox, "agent:far", "wire from afar", "wires", {"n": 2}, at=when(0))
    k.request(log, RULES, "agent:b", "wire from afar", "wires", {"slip": slip, "asked_at": when(0), "payload": {"n": 2}}, at=when(1))
    for n in range(2, 4):
        _note(log, n)
    assert [row["data"]["slip"] for row in k.load(log, rolled=True)[0]["entry"]["detail"]["open"]] == [slip]
    report = k.ingest(log, RULES, inbox, at=when(5))
    assert [t["slip"] for t in report["taken"]] == [slip] and report["known"] == 0
    assert [q["who"] for q in k.pending(log, RULES)] == ["agent:b", "agent:far"]


def test_a_keeper_that_rolls_answers_every_call_as_a_keeper_with_one_file(tmp_path, form):
    """keeper_roll_changes_no_answer, on real files: the same calls at the same times on a log
    that rolls every 3 records and on one that never rolls. Every answer, every refusal and every
    list of requests must be the same, request for request (the ids differ: an id is a stamp)."""
    paths = {"rolls": str(tmp_path / "rolls.json"), "one": str(tmp_path / "one.json")}
    k.init(paths["rolls"], limit=3)
    k.init(paths["one"])
    ids = {"rolls": [], "one": []}
    steps = [("ask", "notes"), ("ask", "wires"), ("ask", "two"), ("act", 0), ("approve", 1, "person:ana"), ("approve", 2, "person:bo"),
             ("act", 0), ("act", 2), ("ask", "notes"), ("approve", 2, "person:bo"), ("approve", 2, "agent:a"), ("deny", 2, "person:cy"),
             ("act", 1), ("approve", 2, "person:ana"), ("ask", "wires"), ("fail-act", 3), ("resolve", 3), ("deny", 4, "person:ana"),
             ("act", 4), ("approve", 4, "person:ana"), ("ask", "notes"), ("die", 5), ("act", 5), ("ask", "nothing"), ("resolve", 5),
             ("act", 1), ("approve", 1, "person:ana"), ("ask", "notes"), ("act", 6), ("resolve", 0), ("act", 9)]

    def one(name, step, n):
        path, mine = paths[name], ids[name]
        rid = mine[step[1]] if step[0] != "ask" and step[1] < len(mine) else "f" * 64
        if step[0] == "ask":
            mine.append(k.request(path, RULES, "agent:a", "step %d" % n, step[1], {"n": n}, at=when(n)))
            return "asked"
        if step[0] in ("approve", "deny"):
            q = k.answer(path, RULES, step[0], rid, step[2], SK if step[2] == "person:ana" else None, at=when(n))
            return q["status"], q["approvals"]
        if step[0] == "act":
            return k.act(path, RULES, rid, lambda q: q["data"], at=when(n))
        if step[0] == "fail-act":
            return k.act(path, RULES, rid, lambda q: 1 / 0, at=when(n))
        if step[0] == "die":
            try:
                k.act(path, RULES, rid, lambda q: (_ for _ in ()).throw(KeyboardInterrupt()), at=when(n))
            except KeyboardInterrupt:
                return "died"
        if step[0] == "resolve":
            return k.resolve(path, RULES, rid, "person:ops", done="seen", at=when(n))["status"]

    def rows(name):
        return [{key: q[key] for key in q if key != "id"} for q in k.requests(paths[name], RULES)]

    for n, step in enumerate(steps):
        got = {}
        for name in ("rolls", "one"):
            try:
                got[name] = one(name, step, n)
            except k.KeeperError as err:
                got[name] = "refused: " + str(err)
        assert got["rolls"] == got["one"], (n, step)
        assert rows("rolls") == rows("one"), (n, step)
        assert [ids["rolls"].index(q["id"]) for q in k.pending(paths["rolls"], RULES)] == \
            [ids["one"].index(q["id"]) for q in k.pending(paths["one"], RULES)]
    assert len(k.parts(paths["rolls"])) >= 5 and len(k.parts(paths["one"])) == 1
    assert k.audit(paths["rolls"], RULES)["ok"] and k.audit(paths["one"], RULES)["ok"]
    for a, b in zip(ids["rolls"], ids["one"]):
        assert {**k.find(paths["rolls"], RULES, a), "id": b} == k.find(paths["one"], RULES, b)


def test_a_call_that_is_refused_rolls_nothing(tmp_path):
    """keeper_roll_refused_call_changes_no_file: the stamp a user kept stays the last stamp."""
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    k.init(log, limit=3)
    rid = _note(log, 0)
    full = _bytes(log)
    with pytest.raises(k.KeeperError, match="unknown rule"):
        k.request(log, RULES, "agent:a", "no such rule", "nothing", at=when(1))
    with pytest.raises(k.KeeperError, match="done, not allowed"):
        k.act(log, RULES, rid, lambda q: 1, at=when(1))
    assert k.ingest(log, RULES, inbox) == {"taken": [], "refused": [], "known": 0}
    assert _bytes(log) == full and _names(tmp_path) == ["log.json"]


# ---- the plain functions ----
def test_load_and_update_without_the_rules_refuse_a_log_in_several_files(tmp_path):
    """A program that reads the whole history from the one file (the toolbox and the kept machine
    do) must be refused, not handed the newest file as if it were everything."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    _note(log, 0)
    k.update(log, lambda links: gate.request(RULES, links, "agent:a", "plain", "notes", when(1)))  # full, and not rolled
    assert _names(tmp_path) == ["log.json"] and len(k.load(log)) == 4
    k.request(log, RULES, "agent:a", "rolls", "notes", at=when(2))
    assert _names(tmp_path) == ["log.json", "log.json.1"]
    with pytest.raises(k.KeeperError, match="goes on from an older file"):
        k.load(log)
    before = _bytes(log)
    with pytest.raises(k.KeeperError, match="goes on from an older file"):
        k.update(log, lambda links: gate.request(RULES, links, "agent:a", "plain", "notes", when(3)))
    assert _bytes(log) == before and not os.path.exists(log + ".lock")
    assert len(k.load(log, rolled=True)) == 2 and gate.carried(k.load(log, rolled=True))["file"] == 1
    assert len(k.load(log + ".1")) == 4  # the old file is a whole log of its own


def test_the_limit_is_kept_in_the_file_and_only_a_good_one_is_taken(tmp_path):
    log = str(tmp_path / "log.json")
    for bad in (1, -3, 2.0, "5", True, 2 ** 53):
        with pytest.raises(k.KeeperError, match="a limit is a whole number"):
            k.init(log, limit=bad)
    assert _names(tmp_path) == []
    assert k.open_log(log, limit=4) is True and k.open_log(log, limit=9) is False
    assert _stored(log)["limit"] == 4
    k.request(log, RULES, "agent:a", "kept", "notes", at=when(0))
    assert _stored(log)["limit"] == 4 and list(_stored(log)) == ["log", "head", "limit"]
    k.set_limit(log, 0)  # never
    for n in range(1, 4):
        _note(log, n)
    assert _names(tmp_path) == ["log.json"] and _stored(log)["limit"] == 0 and len(k.load(log)) == 10
    k.set_limit(log, None)
    assert list(_stored(log)) == ["log", "head"]
    with pytest.raises(k.KeeperError, match="a limit is a whole number"):
        k.set_limit(log, 1)
    stored = _stored(log)
    for bad in (1, "4", 2.5, True):
        with open(log, "w", encoding="utf-8") as fh:
            json.dump(dict(stored, limit=bad), fh)
        with pytest.raises(k.KeeperError, match="cannot read a log"):
            k.requests(log, RULES)


def test_set_limit_is_one_writer_among_the_others(tmp_path, monkeypatch):
    log = str(tmp_path / "log.json")
    k.init(log)
    k.request(log, RULES, "agent:a", "first", "notes", at=when(0))
    # while another writer holds the lock it is refused, and what that writer adds is there after
    def change(links):
        with pytest.raises(k.KeeperError, match="is locked by another writer"):
            k.set_limit(log, 9, wait=0)
        return gate.request(RULES, links, "agent:a", "second", "notes", when(1))
    k.update(log, change, rules=RULES)
    assert [q["what"] for q in k.requests(log, RULES)] == ["first", "second"] and "limit" not in _stored(log)
    # another writer that saves just before set_limit has the lock loses nothing
    link = os.link
    def late(src, dst, **kw):
        if str(dst).endswith(".lock"):
            monkeypatch.setattr(k.os, "link", link)
            k.request(log, RULES, "agent:b", "third", "notes", at=when(2))
        return link(src, dst, **kw)
    monkeypatch.setattr(k.os, "link", late)
    k.set_limit(log, 9)
    assert [q["what"] for q in k.requests(log, RULES)] == ["first", "second", "third"] and _stored(log)["limit"] == 9


def test_a_log_with_no_limit_is_written_as_it_always_was(tmp_path):
    """A log from before this change names no limit. It never rolls over, and every byte the
    keeper writes into it is what the keeper of before wrote: the two keys, in their order."""
    fixture = os.path.join(ROOT, "specs", "level-4", "keeper", "fixture-log.json")
    rules = _stored(os.path.join(ROOT, "specs", "level-4", "keeper", "fixture-rules.json"))
    log = str(tmp_path / "log.json")
    shutil.copy(fixture, log)
    links = k.load(log)
    assert k.audit(log, rules)["ok"]
    k.update(log, lambda old: old, rules=rules)  # a save that adds nothing
    expected = json.dumps({"log": list(links), "head": chain.head(links)}, indent=1, ensure_ascii=False) + "\n"
    assert _bytes(log) == expected.encode("utf-8")
    plain = str(tmp_path / "plain.json")
    k.init(plain)
    assert _bytes(plain) == b'{\n "log": [],\n "head": "' + b"0" * 64 + b'"\n}\n'
    for n in range(12):
        _note(plain, n)
    assert sorted(os.listdir(tmp_path)) == ["log.json", "plain.json"] and len(k.load(plain)) == 36
    assert list(_stored(plain)) == ["log", "head"]
    rebuilt = ()
    for link in k.load(plain):
        rebuilt = chain.append(rebuilt, link["entry"])
    assert rebuilt == k.load(plain)  # every stamp is the stamp of a plain chain from the start


# ---- a keeper from before this change ----
def test_a_keeper_from_before_this_change_cannot_read_a_file_that_goes_on_from_another(tmp_path):
    """What the keeper of 0.1 does: it asks the file for "log" and "head". A file that goes on from
    another has no "log", so it refuses it whole, before any record is read as something it is not.
    The keepers from 7 to 25 Dec 2026 ask for "log" or "rolled". A carry record of today would tell
    them of no request that ended three files back, and a key used there would run again: so a file
    that starts with one has a third name."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    for n in range(2):
        _note(log, n)
    stored = _stored(log)
    assert "log" not in stored and "rolled" not in stored and isinstance(stored["goes_on"], list) and isinstance(stored["head"], str)
    assert "goes_on" not in _stored(log + ".1")
    # the same links under the old key would be read, and the carry record taken for a bad record
    for wrong in ({"log": stored["goes_on"]}, {"rolled": stored["goes_on"]}, {"log": [], "goes_on": stored["goes_on"]},
                  {"rolled": stored["goes_on"], "goes_on": stored["goes_on"]}, {}):
        with open(str(tmp_path / "as-log.json"), "w", encoding="utf-8") as fh:
            json.dump({**wrong, "head": stored["head"]}, fh)
        with pytest.raises(k.KeeperError, match="does not hold a log" if len(wrong) == 1 else "cannot read a log"):
            k.load(str(tmp_path / "as-log.json"), rolled=True)


def _other(name):
    if name == "typescript":
        if not (shutil.which("npx") and os.path.isdir(os.path.join(ROOT, "node_modules"))):
            return None
        return ["npx", "tsx", os.path.join(ROOT, "verify", "verify.ts")], ROOT
    if not shutil.which("go"):
        return None
    return ["go", "run", "."], os.path.join(ROOT, "verify", "go")


# Until phase 2 a test here said that the TypeScript and Go keepers refuse a rolled log. Both read
# one now (7 Dec 2026); their own tests and verify/selftest.py hold them to this keeper's files.


# ---- real kills at each moment of a roll-over ----
# The child files requests named save-<n>, says TRY <n> before each and ACK <n> after. While it
# files number `die`, which is the one that rolls the log over, it kills itself at `moment` (kit.DIE_AT).
CHILD = kit.DIE_AT + r"""
k = brick
log, first, count, die, moment = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
now = [first]
die_at(k, log, moment, lambda roll: now[0] == die)
for n in range(first, first + count):
    now[0] = n
    print("TRY", n, flush=True)
    k.request(log, {"notes": {"approval": False}}, "agent:a", "save-%d" % n, "notes")
    print("ACK", n, flush=True)
"""
NOTES = {"notes": {"approval": False}}


def _child(log, first, count, die=-1, moment=-1):
    return subprocess.Popen([sys.executable, "-B", "-c", CHILD, os.path.join(HERE, "__init__.py"), log,
                             str(first), str(count), str(die), str(moment)], stdout=subprocess.PIPE, text=True)


@pytest.mark.parametrize("moment", range(7))
def test_a_writer_killed_at_each_moment_of_a_roll_over_leaves_a_log_that_is_rolled_or_is_not(tmp_path, moment):
    """The table of kill points in specs/level-neg2/STORAGE.md, "A log that goes on in a new
    file". Up to the rename of the new file the log is not rolled; from it on it is rolled and
    the old file is whole. In neither case is anything lost, and the next writer goes on."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=4)
    for n in range(4):
        k.request(log, NOTES, "agent:a", "save-%d" % n, "notes")
    full = _bytes(log)
    child = _child(log, 4, 1, 4, moment)
    out = child.communicate(timeout=60)[0]
    assert child.returncode == -signal.SIGKILL and out.split() == ["TRY", "4"]
    rolled = moment >= 5
    if not rolled:
        assert _bytes(log) == full  # not one byte of the log changed
    k.clear_dead_lock(log)  # the dead writer's lock, and the files of its own
    names = _names(tmp_path)
    if moment < 2:
        assert names == ["log.json"]
    else:
        assert names == ["log.json", "log.json.1"] and _bytes(log + ".1") == full
    if 2 <= moment < 5:
        assert os.path.samefile(log, log + ".1") and "log" in _stored(log)  # a second name, which nothing reads
    assert k.audit(log, NOTES) == {"ok": True, "at": -1, "reason": ""}
    assert [q["what"] for q in k.requests(log, NOTES)] == ["save-%d" % n for n in range(5 if rolled else 4)]
    assert len(k.parts(log)) == (2 if rolled else 1)
    # the next writer goes on: it rolls the log over if the dead one had not
    k.request(log, NOTES, "agent:a", "save-next", "notes")
    assert _names(tmp_path) == ["log.json", "log.json.1"] and _bytes(log + ".1") == full
    assert not os.path.samefile(log, log + ".1")
    assert k.audit(log, NOTES)["ok"] and len(k.parts(log)) == 2
    assert [q["what"] for q in k.requests(log, NOTES)][-1] == "save-next"
    assert len(k.requests(log, NOTES)) == (6 if rolled else 5)


def test_writers_killed_at_moments_nobody_chose_while_the_log_rolls_over_again_and_again(tmp_path):
    """Every save is a roll-over or next to one (a limit of 2), and the kill comes from outside."""
    import random
    import time
    log = str(tmp_path / "log.json")
    k.init(log, limit=2)
    held, rng = [], random.Random(20261207)
    for _ in range(10):
        child = _child(log, len(held), 400)
        first = child.stdout.readline()
        time.sleep(rng.uniform(0.0, 0.05))
        child.kill()
        out = first + child.communicate(timeout=60)[0]
        assert child.returncode == -signal.SIGKILL
        tried = [int(line.split()[1]) for line in out.splitlines() if line.startswith("TRY ")]
        acked = [int(line.split()[1]) for line in out.splitlines() if line.startswith("ACK ")]
        k.clear_dead_lock(log)
        assert k.audit(log, NOTES) == {"ok": True, "at": -1, "reason": ""}
        got = [int(q["what"].split("-")[1]) for q in k.requests(log, NOTES)]
        assert got in (held + acked, held + tried), "neither the old content nor the new"
        held = got
        files = len(k.parts(log))
        allowed = {"log.json"} | {"log.json.%d" % n for n in range(1, files + 1)}  # one name ahead may be left
        assert set(_names(tmp_path)) <= allowed and {"log.json.%d" % n for n in range(1, files)} <= set(_names(tmp_path))
    assert len(held) > 10


def test_a_roll_over_whose_folder_sync_fails_writes_nothing(tmp_path, monkeypatch):
    """The old file's new name must be on disk before the new file takes the name of the log: or a
    power cut could leave the new file with no file before it. So a failed sync there stops the call."""
    import errno
    import stat as stat_
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    _note(log, 0)
    full, real = _bytes(log), os.fsync

    def failing(fd):
        if stat_.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError(errno.EIO, "Input/output error")
        real(fd)

    monkeypatch.setattr(k.os, "fsync", failing)
    with pytest.raises(k.KeeperError, match="could not be put on disk .*nothing was written") as err:
        k.request(log, RULES, "agent:a", "not written", "notes", at=when(1))
    assert not getattr(err.value, "in_place", False)
    monkeypatch.setattr(k.os, "fsync", real)
    assert _bytes(log) == full and _names(tmp_path) == ["log.json", "log.json.1"] and os.path.samefile(log, log + ".1")
    assert [q["what"] for q in k.requests(log, RULES)] == ["note-0"]
    k.request(log, RULES, "agent:a", "written", "notes", at=when(1))
    assert k.audit(log, RULES)["ok"] and len(k.parts(log)) == 2 and _bytes(log + ".1") == full


def test_a_file_in_the_way_of_the_old_file_is_replaced_only_when_it_is_this_log(tmp_path):
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    _note(log, 0)
    full = _bytes(log)
    with open(log + ".1", "w", encoding="utf-8") as fh:
        fh.write("somebody's notes\n")
    with pytest.raises(k.KeeperError, match="is in the way"):
        k.request(log, RULES, "agent:a", "stopped", "notes", at=when(1))
    assert _bytes(log) == full and _bytes(log + ".1") == b"somebody's notes\n"
    # an earlier length of this very log: what a killed roll-over leaves when a keeper that does not roll wrote since
    links = k.load(log)
    k.save(log + ".1", links[:2])
    k.request(log, RULES, "agent:a", "goes on", "notes", at=when(1))
    assert _bytes(log + ".1") == full and k.audit(log, RULES)["ok"] and len(k.parts(log)) == 2


def test_another_log_in_the_way_of_the_old_file_is_not_replaced(tmp_path):
    """A whole log stands at the name, no longer than this one, and it is not an earlier length of it."""
    log, other = str(tmp_path / "log.json"), str(tmp_path / "log.json.1")
    k.init(log, limit=3)
    _note(log, 0)
    k.init(other)
    k.request(other, RULES, "agent:b", "somebody's note", "notes", at=when(0))
    full, theirs = _bytes(log), _bytes(other)
    with pytest.raises(k.KeeperError, match="is in the way"):
        k.request(log, RULES, "agent:a", "stopped", "notes", at=when(1))
    assert _bytes(log) == full and _bytes(other) == theirs and _names(tmp_path) == ["log.json", "log.json.1"]


def test_a_change_that_adds_what_no_log_may_hold_rolls_nothing(tmp_path):
    """The last guard, for a change made by hand, holds at the save that rolls the log over too."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    _note(log, 0)
    full = _bytes(log)
    for bad, words in ((float("nan"), "NaN or infinite"), (2 ** 53, "whole number beyond")):
        with pytest.raises(k.KeeperError, match=words):
            k.update(log, lambda links: chain.append(links, {"who": "x", "n": bad}), rules=RULES)
    assert _bytes(log) == full and _names(tmp_path) == ["log.json"]


# ---- the checker: no carry record is believed ----
def _rolled(tmp_path):
    """A log in three files whose newest holds the carry record and one request that nothing
    refers to, so that a forger can rewrite the carry and seal the file again."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=5)
    wire = k.request(log, RULES, "agent:a", "wire 100", "wires", {"amount": 100}, at=when(0))
    _note(log, 1)
    k.request(log, RULES, "agent:a", "pad", "notes", at=when(2))  # five records: full
    _note(log, 3)
    k.request(log, RULES, "agent:a", "pad 2", "notes", at=when(4))  # the carry record and four: full
    k.request(log, RULES, "agent:a", "last", "notes", at=when(5))
    assert [len(part) for part in k.parts(log)] == [5, 5, 2] and k.audit(log, RULES)["ok"]
    rules = str(tmp_path / "rules.json")
    with open(rules, "w", encoding="utf-8") as fh:
        json.dump(RULES, fh)
    return log, rules, wire


def _forge(log, change):
    """Rewrite the carry record of the newest file and seal the whole file again, as a tamperer
    who can compute every stamp would."""
    stored = _stored(log)
    name = kit.name_of(stored)
    entries = [copy.deepcopy(link["entry"]) for link in stored[name]]
    change(entries[0]["detail"])
    links = chain.build(entries)
    with open(log, "w", encoding="utf-8") as fh:
        json.dump({name: list(links), "head": chain.head(links), "limit": stored["limit"]}, fh)


def _checker(log, rules):
    out = subprocess.run([sys.executable, os.path.join(ROOT, "verify", "verify.py"), log, rules], capture_output=True, text=True, timeout=120)
    return out.returncode, json.loads(out.stdout)


def test_the_checker_accepts_a_log_in_several_files_and_reports_its_last_stamp(tmp_path, form):
    log, rules, _ = _rolled(tmp_path)
    code, verdict = _checker(log, rules)
    assert code == 0 and verdict == {"checker": "python", "ok": True, "reason": "", "records": 12, "head": _stored(log)["head"], "files": 3}
    assert k.audit(log, RULES) == {"ok": True, "at": -1, "reason": ""}
    # the old files are logs of their own, and check out alone
    code, verdict = _checker(log + ".1", rules)
    assert code == 0 and verdict["records"] == 5 and "files" not in verdict


def _ended(rid, how="done", **more):
    return dict({"id": rid, "who": "agent:a", "rule": "notes", "how": how}, **more)


FORGERIES = [
    ("a finished request the old file does not hold",
     lambda d, wire: d["ended"].append(_ended("f" * 64)),
     "claims a finished request the file before it does not show"),
    ("an open request moved to the finished: the wire called done",
     lambda d, wire: (d["open"].clear(), d["ended"].append(_ended(wire, rule="wires"))),
     "claims a finished request the file before it does not show"),
    ("a finished request left out",
     lambda d, wire: d["ended"].pop(0),
     "leaves out a finished request of the file before it"),
    ("a finished request of the file before that one, put here again",
     lambda d, wire: d["ended"].insert(0, _ended("d" * 64)),
     "claims a finished request the file before it does not show"),
    ("another ending", lambda d, wire: d["ended"][0].update(how="failed"), "claims a finished request the file before it does not show"),
    ("another asker", lambda d, wire: d["ended"][0].update(who="agent:z"), "alters a finished request of the file before it"),
    ("a key", lambda d, wire: d["ended"][0].update(key="k1"), "alters a finished request of the file before it"),
    ("a machine", lambda d, wire: d["ended"][0].update(machine="run"), "alters a finished request of the file before it"),
    ("a slip", lambda d, wire: d["ended"][0].update(slip="a" * 64), "alters a finished request of the file before it"),
    ("an open request dropped",
     lambda d, wire: d["open"].clear(),
     "drops an open request of the file before it"),
    ("an open request altered: the amount",
     lambda d, wire: d["open"][0]["data"].update(amount=9),
     "alters an open request of the file before it"),
    ("an open request altered: waiting made allowed",
     lambda d, wire: d["open"][0].update(status="allowed"),
     "alters an open request of the file before it"),
    ("an open request altered: an approval added",
     lambda d, wire: d["open"][0]["approvals"].append("person:ana"),
     "alters an open request of the file before it"),
    ("an open request altered: true where the number 1 stood",
     lambda d, wire: d["open"][0]["data"].update(amount=True),
     "alters an open request of the file before it"),
    ("an open request nobody asked for",
     lambda d, wire: d["open"].append(dict(d["open"][0], id="e" * 64, status="allowed")),
     "holds an open request the file before it does not"),
    ("the count of records changed",
     lambda d, wire: d.update(records=d["records"] + 1),
     "does not count the records before it rightly"),
]
OLD_FORGERIES = [
    ("a finished key the old file does not hold",
     lambda d, wire: d["finished"]["notes"]["done"].append("f" * 64),
     "claims a finished request the file before it does not show"),
    ("an open request moved to finished: the wire called done",
     lambda d, wire: (d["open"].clear(), d["finished"].setdefault("wires", {}).setdefault("done", []).append(wire)),
     "claims a finished request the file before it does not show"),
    ("a finished key left out",
     lambda d, wire: d["finished"]["notes"]["done"].pop(0),
     "leaves out a finished request of the file before it"),
    ("a finished request filed under another ending",
     lambda d, wire: d["finished"]["notes"].update(failed=[d["finished"]["notes"]["done"].pop(0)]),
     "claims a finished request the file before it does not show"),
    ("a slip claimed as taken",
     lambda d, wire: d["slips"].append("a" * 64),
     "does not hold the slips the file before it took"),
]


def _is_refused(log, rules, reason):
    assert gate.audit(RULES, k.load(log, rolled=True))["ok"]  # the forged file is a good log taken alone
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["ok"] is False and reason in verdict["reason"] and verdict["reason"].endswith(f"(in {log})")
    assert k.audit(log, RULES) == {"ok": False, "at": 0, "reason": verdict["reason"]}


@pytest.mark.parametrize("name,change,reason", FORGERIES, ids=[f[0] for f in FORGERIES])
def test_the_checker_refuses_a_carry_record_that_is_not_what_the_old_file_gives(tmp_path, name, change, reason):
    log, rules, wire = _rolled(tmp_path)
    _forge(log, lambda d: change(d, wire))
    _is_refused(log, rules, reason)


@pytest.mark.parametrize("name,change,reason", OLD_FORGERIES, ids=[f[0] for f in OLD_FORGERIES])
def test_the_checker_refuses_a_forged_carry_record_of_the_old_form(tmp_path, old_form, name, change, reason):
    log, rules, wire = _rolled(tmp_path)
    _forge(log, lambda d: change(d, wire))
    _is_refused(log, rules, reason)


@pytest.mark.parametrize("name,change", [
    ("the finished requests as an object", lambda d: d.update(ended={})),
    ("no finished requests", lambda d: d.pop("ended")),
    ("the record of the old form added to it", lambda d: d.update(finished={}, slips=[], keys={}, machines={})),
    ("slips", lambda d: d.update(slips=[])),
    ("a row with one field more", lambda d: d["ended"][0].update(what="note-3")),
    ("a row with one field less", lambda d: d["ended"][0].pop("who")),
    ("an id that is no id", lambda d: d["ended"][0].update(id="k1")),
    ("a request that did not end", lambda d: d["ended"][0].update(how="allowed")),
    ("a key that is a number", lambda d: d["ended"][0].update(key=7)),
    ("a slip that is no id", lambda d: d["ended"][0].update(slip="mine")),
    ("nobody asked", lambda d: d["ended"][0].update(who="")),
], ids=lambda x: x if isinstance(x, str) else "")
def test_finished_requests_that_are_not_well_formed_are_not_a_log(tmp_path, name, change):
    log, rules, _ = _rolled(tmp_path)
    _forge(log, change)
    with pytest.raises(k.KeeperError, match="does not hold a log"):
        k.load(log, rolled=True)
    if name != "slips":  # those are the keeper's own business
        assert not gate.audit(RULES, chain.build([link["entry"] for link in _records(log)]))["ok"]
    assert k.audit(log, RULES)["ok"] is False and _checker(log, rules)[1]["ok"] is False


def test_the_checker_refuses_a_missing_file(tmp_path):
    log, rules, _ = _rolled(tmp_path)
    os.remove(log + ".1")
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["reason"] == f"keeper: {log}.1 is missing: the log goes on from it"
    with pytest.raises(k.KeeperError, match="is missing"):
        k.requests(log, RULES)
    assert [q["what"] for q in k.pending(log, RULES)] == ["wire 100", "pad", "pad 2", "last"]  # the newest file still answers what is open


def test_the_checker_refuses_a_wrong_link(tmp_path):
    log, rules, _ = _rolled(tmp_path)
    good = _bytes(log + ".2")
    # the file before, cut by one record and sealed again: a good log, with another last stamp
    stored = _stored(log + ".2")
    links = chain.build([link["entry"] for link in stored["goes_on"][:-1]])
    with open(log + ".2", "w", encoding="utf-8") as fh:
        json.dump({"goes_on": list(links), "head": chain.head(links)}, fh)
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["reason"] == f"keeper: {log}.2 does not end at the stamp the file after it names: it was changed, cut or replaced"
    with open(log + ".2", "wb") as fh:
        fh.write(good)
    assert _checker(log, rules)[0] == 0
    # the carry record itself names another stamp
    _forge(log, lambda d: d.update({"from": "c" * 64}))
    code, verdict = _checker(log, rules)
    assert code == 1 and "does not end at the stamp the file after it names" in verdict["reason"]


def test_the_checker_refuses_files_out_of_their_order_and_a_change_inside_an_old_file(tmp_path):
    log, rules, _ = _rolled(tmp_path)
    _forge(log, lambda d: d.update(file=1, **{"from": _stored(log + ".1")["head"]}))  # skips the second file
    code, verdict = _checker(log, rules)
    assert code == 1 and "the carry record" in verdict["reason"]
    os.makedirs(tmp_path / "again")
    log, rules, _ = _rolled(tmp_path / "again")
    stored = _stored(log + ".1")
    stored["log"][0]["entry"]["what"] = "wire 999"  # seals untouched
    with open(log + ".1", "w", encoding="utf-8") as fh:
        json.dump(stored, fh)
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["reason"] == f"broken link (in {log}.1)" and verdict["at"] == 0


def test_a_carry_record_anywhere_but_first_is_not_a_gate_record(tmp_path):
    log, rules, _ = _rolled(tmp_path)
    links = k.load(log, rolled=True)
    twice = chain.append(links, dict(links[0]["entry"], when=links[-1]["entry"]["when"]))
    assert gate.audit(RULES, twice) == {"ok": False, "at": 2, "reason": "not a gate record"}
    k.set_limit(log, 2)  # the newest file, with its two records, is now full
    with pytest.raises(k.KeeperError, match="may only add records"):
        k.update(log, lambda fresh: (), rules=RULES)
    bad = copy.deepcopy(links[0]["entry"])
    bad["detail"]["open"][0]["status"] = "done"
    assert gate.audit(RULES, chain.build([bad])) == {"ok": False, "at": 0, "reason": "carry record is not well formed"}


# ---- three gaps found by planting faults (7 Dec 2026): each fault went through every test above ----
def test_a_change_that_adds_nothing_to_a_full_file_rolls_nothing(tmp_path):
    """Planted: "roll whenever the file is full", also when the change added no record. No test
    saw it, because every refused call raises. A change that returns the log as it was given it
    must leave one file, and the stamp a user kept must stay the last stamp."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    _note(log, 0)
    head = _stored(log)["head"]
    assert k.update(log, lambda fresh: fresh, rules=RULES) == k.load(log)
    assert _names(tmp_path) == ["log.json"] and _stored(log)["head"] == head and len(k.load(log)) == 3
    k.request(log, RULES, "agent:a", "now it rolls", "notes", at=when(1))
    assert _names(tmp_path) == ["log.json", "log.json.1"] and [len(part) for part in k.parts(log)] == [3, 2]


def test_a_file_that_is_not_the_one_its_number_says_is_refused(tmp_path):
    """Planted: the numbers of the files were not compared. audit still refused, by the carry
    record; parts, which requests and find read with, did not."""
    log, rules, _ = _rolled(tmp_path)
    shutil.copy(log + ".2", log + ".3")
    _forge(log, lambda d: d.update(file=3))  # the link is right: the copy ends at the same stamp
    with pytest.raises(k.KeeperError, match="log.json.3 is not file 3 of the log"):
        k.parts(log)
    with pytest.raises(k.KeeperError, match="is not file 3 of the log"):
        k.requests(log, RULES)
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["reason"] == f"keeper: {log}.3 is not file 3 of the log"


def test_a_carry_record_that_names_a_request_twice_is_not_well_formed(tmp_path):
    """Planted: the gate took an open request that stands twice in a carry record. Also here: one
    that is open and finished at once."""
    log, _, wire = _rolled(tmp_path)
    carry = k.load(log, rolled=True)[0]["entry"]
    twice = copy.deepcopy(carry)
    twice["detail"]["open"].append(copy.deepcopy(twice["detail"]["open"][0]))
    assert gate.audit(RULES, chain.build([twice])) == {"ok": False, "at": 0, "reason": "carry record is not well formed"}
    for rows in ([_ended(wire, rule="wires")], [_ended("a" * 64), _ended("a" * 64)]):  # open and finished at once; finished twice
        both = copy.deepcopy(carry)
        both["detail"]["ended"] += rows
        assert gate.audit(RULES, chain.build([both])) == {"ok": False, "at": 0, "reason": "carry record is not well formed"}
    assert gate.audit(RULES, chain.build([carry]))["ok"]


# ---- the keys and the machines in the carry record ----
# (7 Dec 2026) The carry record of the old form names every finished request that was asked with a
# key, under who asked and the key, with the number of the file it ended in; and for each machine its
# last step, the file that step was done in and how many steps there are. (26 Dec 2026) The new form
# says of each request that ended in the one file before whose it was, its key and its machine. The
# toolbox and the kept machine of level 5 look both up through the keeper's _Past.
def _call(log, who, key, n, rule="notes"):
    """One tool call asked with a key and carried out: request, start, done."""
    rid = k.request(log, RULES, who, "call", rule, {"tool": "t", "args": n, "key": key}, at=when(n))
    assert k.act(log, RULES, rid, lambda q: n, at=when(n)) == {"ok": True, "result": n}
    return rid


def _ask_step(log, who, machine, n, key=None):
    return k.request(log, RULES, who, "event", "notes", {"machine": machine, "n": n, "event": "GO", "payload": None, "key": key}, at=when(n))


def _step(log, who, machine, n, key=None):
    """One step of a machine as the kept machine records it: request, start, done with the state."""
    rid = _ask_step(log, who, machine, n, key)
    assert k.act(log, RULES, rid, lambda q: {"state": "s%d" % n, "context": {}}, at=when(n))["ok"]
    return rid


def _carry_of(log):
    return _records(log)[0]["entry"]["detail"]


def _past(log):
    """What the files before the newest hold, as whoever looks for it finds it."""
    past, newest = k._Past(log), k.load(log, rolled=True)
    keys = {(who, key): [] for who, key, _, _, _ in past.with_keys(newest)}
    for who, key in keys:
        keys[who, key] = past.keyed(newest, who, key)
    return keys, lambda who, name: (past.last_step(newest, who, name), past.steps(newest, who, name))


def test_what_ended_in_the_file_before_is_named_in_its_order_with_key_machine_and_slip(tmp_path):
    log, inbox = str(tmp_path / "log.json"), str(tmp_path / "inbox")
    k.init(log, limit=13)
    early = k.request(log, RULES, "agent:b", "asked first, done last", "notes", {"key": "e", "n": 1}, at=when(0))
    a = _call(log, "agent:a", "k1", 0)
    s = _step(log, "agent:a", "run", 1, key="k1")
    slip = k.submit(inbox, "agent:far", "from afar", "notes", {"key": "inside", "n": 1}, at=when(1))
    far = k.ingest(log, RULES, inbox, at=when(2))["taken"][0]["id"]
    odd = k.request(log, RULES, "agent:a", "odd", "notes", {"key": 7, "machine": None, "slip": "x"}, at=when(3))
    wire = k.request(log, RULES, "agent:a", "wire", "wires", at=when(3))
    k.answer(log, RULES, "deny", wire, "person:ana", SK, at=when(4))
    k.act(log, RULES, odd, lambda q: 1, at=when(4))
    assert len(k.load(log)) == 13  # full
    k.update(log, lambda links: gate.start(RULES, links, early, when(5)), rules=RULES)  # rolls over
    d = _carry_of(log)
    assert d["ended"] == [{"id": a, "who": "agent:a", "rule": "notes", "how": "done", "key": "k1"},
                          {"id": s, "who": "agent:a", "rule": "notes", "how": "done", "key": "k1", "machine": "run"},
                          {"id": odd, "who": "agent:a", "rule": "notes", "how": "done"},
                          {"id": wire, "who": "agent:a", "rule": "wires", "how": "denied"}]
    assert [row["id"] for row in d["open"]] == [early, far] and d["open"][1]["data"]["slip"] == slip
    k.act(log, RULES, far, lambda q: 1, at=when(6))
    k.update(log, lambda links: gate.done(RULES, links, early, when(7)), rules=RULES)
    for n in range(8, 12):
        _note(log, n)
    d = _carry_of(log)  # the two that were carried open ended in the second file: first, in the order they were asked
    assert d["file"] == 2 and d["ended"][:2] == [{"id": early, "who": "agent:b", "rule": "notes", "how": "done", "key": "e"},
                                                 {"id": far, "who": "agent:far", "rule": "notes", "how": "done", "slip": slip}]
    assert k.audit(log, RULES)["ok"]


def test_the_keys_and_the_machines_are_found_with_their_files(tmp_path, form):
    log = str(tmp_path / "log.json")
    k.init(log, limit=6)
    a1 = _call(log, "agent:a", "k1", 0)
    s1 = _step(log, "agent:a", "run", 1, key="k1")  # six records: full
    b1 = _call(log, "agent:b", "k1", 2)  # the second file: the carry record and three
    keys, machine = _past(log)
    assert keys == {("agent:a", "k1"): [[a1, 1], [s1, 1]]} and machine("agent:a", "run") == ((s1, 1), 1)
    wire = k.request(log, RULES, "agent:a", "pay", "two", {"tool": "pay", "args": 1, "key": "k2"}, at=when(3))
    s2 = _ask_step(log, "agent:a", "run", 4)  # six records: full, and the step is asked and not done
    assert k.act(log, RULES, s2, lambda q: {"state": "s4", "context": {}}, at=when(4))["ok"]  # done in the third file
    keys, machine = _past(log)
    assert [row["id"] for row in _carry_of(log)["open"]] == [wire, s2]
    assert keys == {("agent:a", "k1"): [[a1, 1], [s1, 1]], ("agent:b", "k1"): [[b1, 2]]}  # an open request is in `open`
    assert machine("agent:a", "run") == ((s1, 1), 1)  # a step that is not done is no step yet
    k.answer(log, RULES, "deny", wire, "person:ana", at=when(5))
    failed = k.request(log, RULES, "agent:a", "call", "notes", {"tool": "t", "args": 6, "key": "k2"}, at=when(6))
    assert k.act(log, RULES, failed, lambda q: 1 / 0, at=when(6))["ok"] is False  # its start fills the third file, its failure is in the fourth
    _step(log, "agent:b", "other", 7)
    k.request(log, RULES, "agent:a", "pad", "notes", at=when(8))  # six
    k.request(log, RULES, "agent:a", "pad", "notes", at=when(9))  # the fifth file
    keys, machine = _past(log)
    assert keys == {("agent:a", "k1"): [[a1, 1], [s1, 1]], ("agent:a", "k2"): [[wire, 3], [failed, 4]], ("agent:b", "k1"): [[b1, 2]]}
    assert machine("agent:a", "run") == ((s2, 3), 2) and machine("agent:a", "other") == (None, 0)  # asked in the second file, done in the third
    assert machine("agent:b", "other")[0][1] == 4 and machine("agent:b", "other")[1] == 1
    past, newest = k._Past(log), k.load(log, rolled=True)
    assert past.where(newest, failed) == (None if form == "old" else 4) and past.where(newest, a1) == (1 if form == "new" else None)
    assert {(rid, how) for rid, _, how, _ in past.starts_with(newest, "")} >= {(wire, "denied"), (failed, "failed"), (a1, "done"), (s2, "done")}
    assert k.audit(log, RULES) == {"ok": True, "at": -1, "reason": ""} and len(k.parts(log)) == 5


def test_the_carry_record_of_the_old_form_names_the_keys_and_the_machines_with_their_files(tmp_path, old_form):
    log = str(tmp_path / "log.json")
    k.init(log, limit=6)
    a1 = _call(log, "agent:a", "k1", 0)
    s1 = _step(log, "agent:a", "run", 1, key="k1")  # six records: full
    b1 = _call(log, "agent:b", "k1", 2)  # the second file: the carry record and three
    d = _carry_of(log)
    assert d["file"] == 1 and d["keys"] == {"agent:a": {"k1": [[a1, 1], [s1, 1]]}}
    assert d["machines"] == {"agent:a": {"run": {"last": s1, "file": 1, "steps": 1}}}
    wire = k.request(log, RULES, "agent:a", "pay", "two", {"tool": "pay", "args": 1, "key": "k2"}, at=when(3))
    s2 = _ask_step(log, "agent:a", "run", 4)  # six records: full, and the step is asked and not done
    assert k.act(log, RULES, s2, lambda q: {"state": "s4", "context": {}}, at=when(4))["ok"]  # done in the third file
    d = _carry_of(log)
    assert d["file"] == 2 and [row["id"] for row in d["open"]] == [wire, s2]
    assert d["keys"] == {"agent:a": {"k1": [[a1, 1], [s1, 1]]}, "agent:b": {"k1": [[b1, 2]]}}  # an open request is in `open`, not here
    assert d["machines"] == {"agent:a": {"run": {"last": s1, "file": 1, "steps": 1}}}  # a step that is not done is no step yet
    k.answer(log, RULES, "deny", wire, "person:ana", at=when(5))
    failed = k.request(log, RULES, "agent:a", "call", "notes", {"tool": "t", "args": 6, "key": "k2"}, at=when(6))

    def boom(q):
        raise RuntimeError("no")

    assert k.act(log, RULES, failed, boom, at=when(6))["ok"] is False  # its start fills the third file, its failure is in the fourth
    d = _carry_of(log)
    assert d["file"] == 3 and d["open"][0]["id"] == failed
    assert d["keys"] == {"agent:a": {"k1": [[a1, 1], [s1, 1]], "k2": [[wire, 3]]}, "agent:b": {"k1": [[b1, 2]]}}
    assert d["machines"] == {"agent:a": {"run": {"last": s2, "file": 3, "steps": 2}}}  # asked in the second file, done in the third
    o1 = _step(log, "agent:b", "other", 7)
    k.request(log, RULES, "agent:a", "pad", "notes", at=when(8))  # six
    k.request(log, RULES, "agent:a", "pad", "notes", at=when(9))  # the fifth file
    d = _carry_of(log)
    assert d["file"] == 4
    assert d["keys"] == {"agent:a": {"k1": [[a1, 1], [s1, 1]], "k2": [[wire, 3], [failed, 4]]}, "agent:b": {"k1": [[b1, 2]]}}
    assert d["machines"] == {"agent:a": {"run": {"last": s2, "file": 3, "steps": 2}},
                             "agent:b": {"other": {"last": o1, "file": 4, "steps": 1}}}
    assert k.audit(log, RULES) == {"ok": True, "at": -1, "reason": ""}
    assert len(k.parts(log)) == 5


def _rolled_with_keys(tmp_path):
    """A log in three files whose newest holds the carry record and one request that nothing
    refers to. The two files before it hold two keys and a machine of two steps."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=7)
    a1 = _call(log, "agent:a", "k1", 0)
    s1 = _step(log, "agent:a", "run", 1)
    k.request(log, RULES, "agent:a", "pad", "notes", at=when(2))  # seven records: full
    a2 = _call(log, "agent:a", "k2", 3)
    s2 = _step(log, "agent:a", "run", 4)  # the carry record and six: full
    k.request(log, RULES, "agent:a", "last", "notes", at=when(5))
    assert [len(part) for part in k.parts(log)] == [7, 7, 2] and k.audit(log, RULES)["ok"]
    keys, machine = _past(log)
    assert keys == {("agent:a", "k1"): [[a1, 1]], ("agent:a", "k2"): [[a2, 2]]} and machine("agent:a", "run") == ((s2, 2), 2)
    rules = str(tmp_path / "rules.json")
    with open(rules, "w", encoding="utf-8") as fh:
        json.dump(RULES, fh)
    return log, rules, {"a1": a1, "s1": s1, "a2": a2, "s2": s2}


ENDED_FORGERIES = [
    ("a key dropped", lambda rows: rows[0].pop("key"), "alters a finished request"),
    ("another key", lambda rows: rows[0].update(key="k9"), "alters a finished request"),
    ("a key given to a step", lambda rows: rows[1].update(key="k1"), "alters a finished request"),
    ("a machine dropped", lambda rows: rows[1].pop("machine"), "alters a finished request"),
    ("another machine", lambda rows: rows[1].update(machine="ghost"), "alters a finished request"),
    ("the steps given to another asker", lambda rows: rows[1].update(who="agent:z"), "alters a finished request"),
    ("another order", lambda rows: rows.reverse(), "does not hold the finished requests in their order"),
]


@pytest.mark.parametrize("name,change,reason", ENDED_FORGERIES, ids=[f[0] for f in ENDED_FORGERIES])
def test_the_checker_refuses_a_finished_request_with_another_key_or_machine(tmp_path, name, change, reason):
    log, rules, ids = _rolled_with_keys(tmp_path)
    assert [row["id"] for row in _carry_of(log)["ended"]] == [ids["a2"], ids["s2"]]
    _forge(log, lambda d: change(d["ended"]))
    _is_refused(log, rules, reason)


KEY_FORGERIES = [
    ("a request under a key moved to another file",
     lambda d, ids: d["keys"]["agent:a"]["k1"][0].__setitem__(1, 2),
     "names another file than the one a request ended in"),
    ("a key dropped",
     lambda d, ids: d["keys"]["agent:a"].pop("k2"),
     "leaves out a request asked with a key"),
    ("every key dropped",
     lambda d, ids: d["keys"].clear(),
     "leaves out a request asked with a key"),
    ("a key added",
     lambda d, ids: d["keys"]["agent:a"].update(k9=[["f" * 64, 1]]),
     "names under a key a request the files before it do not show"),
    ("a step named as a keyed request",
     lambda d, ids: d["keys"]["agent:a"]["k1"].append([ids["s1"], 1]),
     "names under a key a request the files before it do not show"),
    ("a request moved under another key",
     lambda d, ids: d["keys"]["agent:a"].update(k9=d["keys"]["agent:a"].pop("k2")),
     "does not hold the keys of the files before it"),
    ("the keys given to another asker",
     lambda d, ids: d["keys"].update({"agent:z": d["keys"].pop("agent:a")}),
     "does not hold the keys of the files before it"),
    ("a wrong count of steps",
     lambda d, ids: d["machines"]["agent:a"]["run"].update(steps=3),
     "does not count the steps of a machine rightly"),
    ("a wrong last step",
     lambda d, ids: d["machines"]["agent:a"]["run"].update(last=ids["s1"]),
     "names a last step of a machine that is not its last"),
    ("the last step in another file",
     lambda d, ids: d["machines"]["agent:a"]["run"].update(file=1),
     "names another file than the one the last step of a machine is in"),
    ("a machine dropped",
     lambda d, ids: d["machines"].clear(),
     "leaves out a machine of the files before it"),
    ("a machine added",
     lambda d, ids: d["machines"]["agent:a"].update(ghost={"last": ids["s1"], "file": 1, "steps": 1}),
     "holds a machine the files before it do not"),
]


@pytest.mark.parametrize("name,change,reason", KEY_FORGERIES, ids=[f[0] for f in KEY_FORGERIES])
def test_the_checker_refuses_forged_keys_and_machines(tmp_path, old_form, name, change, reason):
    log, rules, ids = _rolled_with_keys(tmp_path)
    _forge(log, lambda d: change(d, ids))
    assert gate.audit(RULES, k.load(log, rolled=True))["ok"]  # the forged file is a good log taken alone
    verdict = k.audit(log, RULES)
    assert verdict["ok"] is False and reason in verdict["reason"] and verdict["reason"].endswith(f"(in {log})")
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["ok"] is False and reason in verdict["reason"]


@pytest.mark.parametrize("name,change", [
    ("a file the log does not have yet", lambda d: d["keys"]["agent:a"]["k1"][0].__setitem__(1, 3)),
    ("the files of one key going down", lambda d: d["keys"]["agent:a"].update(k1=[["f" * 64, 2], ["e" * 64, 1]])),
    ("a key with no request", lambda d: d["keys"]["agent:a"].update(k9=[])),
    ("an asker with no key", lambda d: d["keys"].update({"agent:z": {}})),
    ("a pair that is not an id and a file", lambda d: d["keys"]["agent:a"].update(k1=[["k1", 1]])),
    ("true for the file", lambda d: d["keys"]["agent:a"]["k1"][0].__setitem__(1, True)),
    ("a machine of no steps", lambda d: d["machines"]["agent:a"]["run"].update(steps=0)),
    ("a machine with one field more", lambda d: d["machines"]["agent:a"]["run"].update(state="s9")),
    ("the keys as a list", lambda d: d.update(keys=[])),
    ("no machines", lambda d: d.pop("machines")),
], ids=lambda x: x if isinstance(x, str) else "")
def test_keys_or_machines_that_are_not_well_formed_are_not_a_log(tmp_path, old_form, name, change):
    log, rules, _ = _rolled_with_keys(tmp_path)
    _forge(log, change)
    with pytest.raises(k.KeeperError, match="does not hold a log"):
        k.load(log, rolled=True)
    assert k.audit(log, RULES)["ok"] is False
    assert _checker(log, rules)[1]["ok"] is False


def test_a_log_rolled_over_in_the_first_form_of_the_carry_record_is_refused_by_name(tmp_path, old_form):
    """The carry record gained its keys and machines the day it was made. A log rolled over by
    the keeper of that morning (never in a release) has a carry record without them. It is not
    read: a reader that took it would find no key and no machine in the older files."""
    log, rules, _ = _rolled_with_keys(tmp_path)
    _forge(log, lambda d: (d.pop("keys"), d.pop("machines")))
    assert gate.audit(RULES, k.load(log + ".1"))["ok"]  # the first file is a log of its own, as before
    words = 'starts with a carry record of the first form, without "keys" and "machines"'
    before = _bytes(log)
    for call in (lambda: k.load(log, rolled=True), lambda: k.parts(log), lambda: k.pending(log, RULES),
                 lambda: k.request(log, RULES, "agent:a", "more", "notes", at=when(9)),
                 lambda: k.update(log, lambda links: links, rules=RULES)):
        with pytest.raises(k.KeeperError) as err:
            call()
        assert words in str(err.value) and "this keeper does not read it" in str(err.value)
    assert _bytes(log) == before
    verdict = k.audit(log, RULES)
    assert verdict["ok"] is False and words in verdict["reason"]
    code, verdict = _checker(log, rules)
    assert code == 1 and verdict["ok"] is False and words in verdict["reason"]


@pytest.mark.parametrize("moment", range(7))
def test_a_writer_killed_at_each_moment_of_a_roll_over_leaves_the_keys_and_machines_right(tmp_path, moment):
    log = str(tmp_path / "log.json")
    k.init(log, limit=6)
    a1 = _call(log, "agent:a", "k1", 0)
    s1 = _step(log, "agent:a", "run", 1, key="k1")
    full = _bytes(log)
    child = _child(log, 6, 1, 6, moment)
    out = child.communicate(timeout=60)[0]
    assert child.returncode == -signal.SIGKILL and out.split() == ["TRY", "6"]
    k.clear_dead_lock(log)
    rolled = moment >= 5
    assert k.audit(log, RULES) == {"ok": True, "at": -1, "reason": ""}
    assert len(k.parts(log)) == (2 if rolled else 1)
    if not rolled:
        assert _bytes(log) == full
    k.request(log, RULES, "agent:a", "next", "notes", at=when(9))  # rolls the log over if the dead writer had not
    keys, machine = _past(log)
    assert keys == {("agent:a", "k1"): [[a1, 1], [s1, 1]]} and machine("agent:a", "run") == ((s1, 1), 1)
    assert k.audit(log, RULES)["ok"] and _bytes(log + ".1") == full


def test_a_step_that_failed_is_under_its_key_and_is_not_counted_as_a_step(tmp_path, form):
    """Found by a planted fault, 7 Dec 2026: the Go keeper counting every finished request of a
    machine went through the Go tests, and only the comparison with the Lean definition saw it."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=6)
    failed = _ask_step(log, "agent:a", "other", 0, key="kf")

    def effect(q):
        raise RuntimeError("it did not work")
    assert k.act(log, RULES, failed, effect, at=when(0))["ok"] is False
    done = _step(log, "agent:a", "run", 1)  # six records: full
    k.request(log, RULES, "agent:a", "last", "notes", at=when(2))
    keys, machine = _past(log)
    assert keys == {("agent:a", "kf"): [[failed, 1]]}
    assert machine("agent:a", "run") == ((done, 1), 1) and machine("agent:a", "other") == (None, 0)
    assert k.audit(log, RULES)["ok"]


# ---- act checks the whole log before it runs anything (25 Dec 2026, the owner's decision) ----
def _allowed_over_files(tmp_path, limit=4):
    """A log in three files or more, with an allowed request in the newest."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=limit)
    for n in range(4):
        _note(log, n)
    rid = k.request(log, RULES, "agent:a", "last", "notes", at=when(9))
    assert len(k.parts(log)) >= 3
    return log, rid


def _refused_unrun(log, rid, reason):
    """act runs nothing, writes nothing and leaves nothing behind."""
    before, names, ran = _bytes(log), sorted(os.listdir(os.path.dirname(log))), []
    with pytest.raises(k.KeeperError, match="keeper: the log does not check out, and nothing was run: .*" + reason):
        k.act(log, RULES, rid, lambda q: ran.append(q["id"]), at=when(10))
    assert ran == [] and _bytes(log) == before and sorted(os.listdir(os.path.dirname(log))) == names


def test_act_refuses_a_request_nobody_asked_for_put_in_the_carry_record(tmp_path, form):
    log, _ = _allowed_over_files(tmp_path)
    fake = {"id": "e" * 64, "who": "agent:a", "what": "pay", "rule": "wires", "when": when(1), "data": None,
            "status": "allowed", "approvals": ["person:ana"], "checked": None}
    kit.forge(chain, log, lambda d: d["open"].append(fake))
    assert k.find(log, RULES, "e" * 64)["status"] == "allowed"  # a look still tells what the file says
    _refused_unrun(log, "e" * 64, "holds an open request the file before it does not")


def test_act_refuses_a_log_with_an_older_file_changed_or_missing(tmp_path):
    log, rid = _allowed_over_files(tmp_path)
    first = _bytes(log + ".1")
    entries = [link["entry"] for link in k.load(log + ".1")]
    entries[0] = dict(entries[0], what="another note")
    k.save(log + ".1", chain.build(entries))
    _refused_unrun(log, rid, "does not end at the stamp the file after it names")
    os.remove(log + ".1")
    _refused_unrun(log, rid, "is missing")
    with open(log + ".1", "wb") as fh:
        fh.write(first)
    assert k.act(log, RULES, rid, lambda q: "ran", at=when(10)) == {"ok": True, "result": "ran"}


def test_act_still_runs_when_its_start_or_another_writer_rolls_the_log_over(tmp_path, monkeypatch):
    """The whole log is checked before the lock is taken. What a roll-over puts first in the new
    file is then not what was checked: this process's own is made from the file that was, and
    another writer's is checked under the lock."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=4)
    _note(log, 0)
    rid = k.request(log, RULES, "agent:a", "one", "notes", at=when(1))  # the first file is full
    assert k.act(log, RULES, rid, lambda q: 1, at=when(2))["ok"] and len(k.parts(log)) == 2
    k.request(log, RULES, "agent:a", "two", "notes", at=when(3))  # and now the second: carry, start, done, request
    rid = k.requests(log, RULES)[-1]["id"]
    assert len(k.load(log, rolled=True)) == 4
    assert k.act(log, RULES, rid, lambda q: 2, at=when(4))["ok"] and len(k.parts(log)) == 3
    rid = k.request(log, RULES, "agent:a", "three", "notes", at=when(5))
    real, others = k._lock, []

    def another_writer_first(path, lock, wait):
        if not others:
            others.append(1)
            for n in range(3):
                k.request(log, RULES, "agent:b", "other", "notes", {"n": n}, at=when(6))
        return real(path, lock, wait)

    monkeypatch.setattr(k, "_lock", another_writer_first)
    assert k.act(log, RULES, rid, lambda q: 3, at=when(7)) == {"ok": True, "result": 3}
    assert len(k.parts(log)) >= 4 and k.audit(log, RULES)["ok"]


def test_act_on_a_log_in_one_file_reads_it_no_more_than_before(tmp_path, monkeypatch):
    log = str(tmp_path / "log.json")
    k.init(log)
    _note(log, 0)
    rid = k.request(log, RULES, "agent:a", "one", "notes", at=when(1))
    read, checks = kit.counted(monkeypatch, k)
    k.act(log, RULES, rid, lambda q: 1, at=when(2))
    assert read == ["log.json"] * 2 and len(checks) == 3


def test_an_older_file_is_checked_once_by_a_program_that_stays(tmp_path, monkeypatch, form):
    """Every action reads every file, and checked every one anew: 32 seconds on a log of 20 000 calls.
    What a file gives is a function of the rules and its bytes."""
    log, rid = _allowed_over_files(tmp_path)
    older = len(k.parts(log)) - 1
    k._CHECKED.clear()
    read, checks = kit.counted(monkeypatch, k)

    def checked(call):
        """How many times the gate checks a file; and every file is read, each older one once."""
        del read[:], checks[:]
        call()
        assert sorted(set(read)) == sorted(["log.json"] + ["log.json.%d" % n for n in range(1, older + 1)])
        assert len(read) - read.count("log.json") == older
        return len(checks)

    def one_more(n, rules=RULES):
        q = k.request(log, RULES, "agent:a", "again", "notes", {"n": n}, at=when(20 + n))
        return checked(lambda: k.act(log, rules, q, lambda q: n, at=when(20 + n)))

    k.set_limit(log, 0)  # no roll-over from here on
    first, few = checked(lambda: k.act(log, RULES, rid, lambda q: 1, at=when(10))), one_more(1)
    assert first == few + older and one_more(2) == few
    assert one_more(3, dict(RULES, more={"approval": False})) == few + older  # other rules
    as_set = dict(RULES, wires=dict(RULES["wires"], approvers=set(RULES["wires"]["approvers"])))
    assert one_more(7, as_set) == few + older and one_more(8, as_set) == few  # a set is not a list, and is remembered too
    for _ in range(2):  # audit believes nothing that was checked before
        assert checked(lambda: k.audit(log, RULES)) == 1 + older
    k._CHECKED.clear()
    k.audit(log, RULES)  # and what it has checked need not be checked again
    assert one_more(4) == few
    k.set_limit(log, 4)
    k.request(log, RULES, "agent:a", "next", "notes", at=when(30))  # rolls over: one file more
    k.set_limit(log, 0)
    older += 1
    assert one_more(5) == few + 1 and one_more(6) == few


def test_a_file_that_was_checked_and_then_changed_stops_every_action(tmp_path, form):
    """The same length, the same times, the same place on disk: only the bytes tell."""
    log, rid = _allowed_over_files(tmp_path)
    assert k.act(log, RULES, rid, lambda q: 1, at=when(10))["ok"]
    for number in range(1, len(k.parts(log))):
        rid = k.request(log, RULES, "agent:a", "again", "notes", {"n": number}, at=when(20 + number))
        file, seen = f"{log}.{number}", os.stat(f"{log}.{number}")
        good = _bytes(file)
        with open(file, "r+b") as fh:
            fh.write(good.replace(b"note-0", b"note-9") if number == 1 else good[:-70] + (b"a" if good[-70:-69] != b"a" else b"b") + good[-69:])
        os.utime(file, ns=(seen.st_atime_ns, seen.st_mtime_ns))
        assert os.stat(file).st_size == seen.st_size and os.stat(file).st_ino == seen.st_ino and _bytes(file) != good
        _refused_unrun(log, rid, "")
        with open(file, "r+b") as fh:
            fh.write(good)
        assert k.act(log, RULES, rid, lambda q: number, at=when(30)) == {"ok": True, "result": number}


@pytest.mark.parametrize("good, other", [
    ({"pay": {"approval": True, "approvers": ["person:\ufffd"]}}, {"pay": {"approval": True, "approvers": ["person:\ud800"]}}),
    ({"pay": {"approval": True, "approvers": ["person:\ufffd"]}}, {"pay": {"approval": True, "approvers": ["person:zoe"]}}),
    ({"pay\ufffd": {"approval": True, "approvers": ["person:\ufffd"]}}, {"pay\ud800": {"approval": True, "approvers": ["person:\ufffd"]}}),
])
def test_two_tables_of_rules_are_never_taken_for_one(tmp_path, good, other):
    """The first form of the memory knew the rules by their level 0 hash, which half a character shares
    with U+FFFD: a log good under the first table was then believed under the second."""
    log, (pay,), good, other = str(tmp_path / "log.json"), good, dict(good, notes=RULES["notes"]), dict(other, notes=RULES["notes"])
    k.init(log, limit=4)
    rid = k.request(log, good, "agent:a", "pay 9999", pay, at=when(0))
    k.answer(log, good, "approve", rid, "person:\ufffd", at=when(1))
    for n in range(4):
        k.act(log, good, rid, lambda q: 1, at=when(2 + n))
        rid = k.request(log, good, "agent:a", "note", "notes", {"n": n}, at=when(2 + n))
    k.act(log, good, rid, lambda q: 1, at=when(8))
    rid = k.request(log, good, "agent:a", "last", "notes", at=when(9))
    ran = []
    assert not k.audit(log, other)["ok"]
    with pytest.raises(k.KeeperError, match="the log does not check out, and nothing was run"):
        k.act(log, other, rid, ran.append, at=when(10))
    assert ran == [] and k.act(log, good, rid, lambda q: 1, at=when(10))["ok"]


def test_rules_changed_during_a_check_are_not_remembered_as_what_they_were(tmp_path, monkeypatch):
    """Another thread changes the table a program hands over, and changes it back."""
    log, rules = str(tmp_path / "log.json"), {"notes": {"approval": False}, "pay": {"approval": True, "approvers": ["person:bo"]}}
    k.init(log, limit=4)
    rid = k.request(log, rules, "agent:a", "pay", "pay", at=when(0))
    k.answer(log, rules, "approve", rid, "person:bo", at=when(1))
    for n in range(4):
        k.act(log, rules, rid, lambda q: 1, at=when(2 + n))
        rid = k.request(log, rules, "agent:a", "note", "notes", {"n": n}, at=when(2 + n))
    k._CHECKED.clear()
    rules["pay"]["approvers"] = ["person:ana"]  # under these the log is not good
    real, ran = k._links, []

    def while_it_is_changed(*a):
        rules["pay"]["approvers"] = ["person:bo"] if "log.json." in a[0] else ["person:ana"]
        return real(*a)

    with monkeypatch.context() as m:
        m.setattr(k, "_links", while_it_is_changed)
        k._all_check_out(log, rules)
    rules["pay"]["approvers"] = ["person:ana"]
    assert not k.audit(log, rules)["ok"]
    with pytest.raises(k.KeeperError, match="not an approver"):
        k.act(log, rules, rid, ran.append, at=when(9))
    assert ran == []


def test_audit_says_what_is_wrong_when_an_older_file_is_an_empty_log(tmp_path):
    """And it takes a Path, as it always did."""
    log, rid = _allowed_over_files(tmp_path)
    assert k.audit(pathlib.Path(log), RULES) == {"ok": True, "at": -1, "reason": ""}
    os.remove(log + ".2")
    k.init(log + ".2")
    told = k.audit(log, RULES)
    assert not told["ok"] and "log.json.2 does not end at the stamp the file after it names" in told["reason"]
    _refused_unrun(log, rid, "log.json.2 does not end at the stamp the file after it names")


def test_what_is_remembered_says_what_a_check_of_every_file_says(tmp_path, monkeypatch, form):
    """Files changed at random and sealed again, so that each reads as a good file: with what was
    checked before and without it, the answer is the one of the full check, in its words."""
    import random
    log = str(tmp_path / "log.json")
    k.init(log, limit=5)
    for n in range(9):
        rid = k.request(log, RULES, "agent:a", "note", "notes", {"key": "k%d" % n, "n": n}, at=when(n))
        k.act(log, RULES, rid, lambda q: n, at=when(n))
    files = [log] + [f"{log}.{n}" for n in range(1, len(k.parts(log)))]
    good, dice, refused = {f: _bytes(f) for f in files}, random.Random(5), 0
    assert k.audit(log, RULES)["ok"] and len(files) > 4

    def change(links, at):
        entry = json.loads(json.dumps(links[at]["entry"]))
        d = entry["detail"]
        if d["kind"] == "carry":
            kind = dice.choice(["records", "finished", "keys", "from"] if "finished" in d else ["records", "ended", "key", "from"])
            if kind == "records":
                d["records"] += 1
            elif kind == "ended":
                d["ended"].pop()
            elif kind == "key":
                d["ended"][0]["key"] = "another"
            elif kind == "finished":
                d["finished"]["notes"]["done"].pop()
            elif kind == "keys":
                d["keys"]["agent:a"].popitem()
            else:
                d["from"] = "a" * 64
        elif dice.random() < 0.5:
            entry["what"] += "!"
        else:
            entry["when"] = when(8)
        return entry

    for turn in range(120):
        for f in dice.sample(files, dice.choice([1, 1, 2])):
            links = list(k.load(f, rolled=True))
            entries = [link["entry"] for link in links]
            at = dice.randrange(len(links))
            entries[at] = change(links, at)
            try:
                k.save(f, chain.build(entries))
            except k.KeeperError:
                pass  # not a file the keeper writes: it stays as it was
        told = k._audited(log, RULES)[0]
        assert told["ok"] == (k._all_check_out(log, RULES) is not None) == (k._all_check_out(log, RULES, anew=True) is not None), told
        assert k.audit(log, RULES) == told
        refused += not told["ok"]
        for f in files:
            with open(f, "wb") as fh:
                fh.write(good[f])
        assert k.audit(log, RULES)["ok"]
    assert refused > 100


def _with_an_open_request(tmp_path, data):
    """A log in several files; each carry record holds one open request, keys and machines."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=4)
    k.request(log, RULES, "agent:a", "pay", "two", data, at=when(0))
    for n in range(8):
        rid = k.request(log, RULES, "agent:a", "note", "notes", {"key": "k%d" % n, "machine": "m"}, at=when(n))
        assert k.act(log, RULES, rid, lambda q: n, at=when(n))["ok"]
    assert len(k.parts(log)) > 5 and k.audit(log, RULES)["ok"]
    return log


@pytest.mark.parametrize("form", ["new", "old"])
def test_a_carry_record_that_says_the_same_in_other_words_is_judged_as_the_full_check_judges_it(tmp_path, monkeypatch, form):
    """(25 Dec 2026, evening) The carry record a file starts with is compared with the one the file
    before gives, not looked through again. The text of one is changed here by hand and no stamp is:
    what says the same passes, and what no log may hold is refused though it compares equal."""
    import re
    kit.write_form(monkeypatch, k, form)
    log = _with_an_open_request(tmp_path, {"n": 1, "f": 0.5})
    file, records = log + ".3", r'"records": (\d+)'
    good, seen = _bytes(file).decode(), []

    def judged(text):
        assert text != good
        with open(file, "wb") as fh:
            fh.write(text.encode())
        told = k._audited(log, RULES)[0]["ok"]
        for forget in (True, False, False):  # and with what was remembered of the others, and of this one
            if forget:
                k._CHECKED.clear()
            assert (k._all_check_out(log, RULES) is not None) == told, text[:900]
        assert k.audit(log, RULES)["ok"] == told
        seen.append(told)
        return told

    def put(pattern, new):
        return judged(re.sub(pattern, new, good, count=1))

    number = r'(",\s+)(\d+)(\s+\])'  # the file a request with a key ended in
    for same in ((records, r'"records":\n\1 '), (records, r'"r\\u0065cords": \1'), (records, r'"records": 7, "records": \1'),
                 (r'"n": 1', '"n": 1.0'), (r'"n": 1', '"n": 1e0'), (r'"f": 0.5', '"f": 5e-1')):
        assert put(*same), same
    of_the_form = ((number, r'\1\2.0\3'), (number, r'\1\2, 1\3'), (r'"steps": (\d+)', r'"steps": \1.0')) if form == "old" else (
        (r'"how": "done"', '"how": "failed"'), (r'"machine": "m"', '"machine": "n"'), (r'"machine": "m"', '"machine": "m", "more": 1'))
    for other in (*of_the_form, (records, r'"records": \1.0'), (records, r'"records": \1e0'), (records, r'"records": "\1"'), (records, r'"records": \1, "records": 7'),
                  (records, r'"records": \1, "more": null'), (r'"records": \d+,', ''), (r'"file": 2', '"file": 2.0'),
                  (r'"n": 1', '"n": true'), (r'"n": 1', '"n": 2'), (r'"n": 1', '"n": 1, "\\\\ud800": 1'), (r'"checked": null', '"checked": false')):
        assert not put(*other), other
    stored = json.loads(good)

    def turned(v):  # the names of every object in the other order
        return {name: turned(v[name]) for name in reversed(v)} if isinstance(v, dict) else [turned(x) for x in v] if isinstance(v, list) else v

    assert judged(json.dumps(turned(stored))) and judged(json.dumps(stored, separators=(",", ":")))
    for field in ("prev", "seal"):
        wrong = json.loads(good)
        wrong[kit.name_of(wrong)][0][field] = "a" * 64
        assert not judged(json.dumps(wrong)), field
    assert len(seen) == 24


def test_a_carry_record_that_holds_what_no_log_may_hold_is_refused_though_it_follows(tmp_path):
    """What was asked lies one level deeper in a carry record than in its own. No keeper takes data as
    deep as this; a forger can write it, and every stamp with it. The request ends in the second file:
    the carry record of the third holds nothing of it."""
    for deep in (105, 106, 107):
        data = 1
        for _ in range(deep):
            data = [data]
        log = str(tmp_path / ("log-%d.json" % deep))
        first = chain.append((), gate._record.make("agent:a", "note", "notes", when(0), {"kind": "request", "data": data}))
        second = gate.done(RULES, gate.start(RULES, k._carry(RULES, first), first[0]["seal"], when(1)), first[0]["seal"], when(1))
        for number, links in ((1, first), (2, second), (None, k._carry(RULES, second))):
            with open(log + (".%d" % number if number else ""), "w") as fh:
                json.dump({"log" if number == 1 else "goes_on": list(links), "head": chain.head(links)}, fh)
        fits = deep == 105
        k._CHECKED.clear()
        assert k._audited(log, RULES)[0]["ok"] == fits, deep
        assert (k._all_check_out(log, RULES) is not None) == fits and k.audit(log, RULES)["ok"] == fits, deep


def test_working_out_a_carry_record_changes_nothing_of_the_old_file(tmp_path, form):
    """The new record takes over the lists of the one before. A key used in both files adds to one."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=4)
    for n in range(4):
        rid = k.request(log, RULES, "agent:a", "note", "notes", {"key": "one", "machine": "m"}, at=when(n))
        k.act(log, RULES, rid, lambda q: n, at=when(n))
    for old in k.parts(log)[1:]:
        before = json.dumps(old)
        assert k._carry(RULES, old) == k._carry(RULES, old) and json.dumps(old) == before


def test_each_carry_record_is_sealed_once(tmp_path, monkeypatch, form):
    """Each names every request before it. With two seals of each and six walks through each, the
    first action of a program on a log of 20 000 calls took 20 seconds."""
    log = _with_an_open_request(tmp_path, {"n": 1})
    older, sealed, real = len(k.parts(log)) - 1, [], k._chain._hash.hash_value

    def counting(value):
        if isinstance(value, list) and isinstance(value[1], dict) and value[1].get("what") == "carry":
            sealed.append(value[1]["detail"]["file"])
        return real(value)

    monkeypatch.setattr(k._chain._hash, "hash_value", counting)
    k._CHECKED.clear()
    assert k._all_check_out(log, RULES)
    assert [sealed.count(n) for n in range(1, older)] == [1] * (older - 1)
    assert sealed.count(older) == 2  # the newest file is read first and by itself


def test_a_signature_is_checked_once_by_a_program_that_stays(tmp_path):
    """Before anything runs every file is checked, and in Python one signature takes 3 to 4 ms: with
    1,000 signed yeses in the log each action took 10 seconds. Whether a signature fits its message and
    its key never changes, so a program remembers the ones it has checked."""
    log = str(tmp_path / "log.json")
    k.init(log, 6)

    def wire(n):
        rid = k.request(log, RULES, "agent:a", "wire-%d" % n, "wires", {"n": n}, at=when(n))
        assert k.answer(log, RULES, "approve", rid, "person:ana", SK, at=when(n))
        assert k.act(log, RULES, rid, lambda q: q["data"]["n"], at=when(n)) == {"ok": True, "result": n}

    for n in range(6):
        wire(n)
    assert len(k.parts(log)) > 3
    before = k._signature.ed25519_verify.cache_info().misses
    wire(6)
    assert k._signature.ed25519_verify.cache_info().misses - before == 1  # the new yes, and none of the old ones
    # a yes that does not fit is refused as before, however often the right one was checked
    rid = k.request(log, RULES, "agent:a", "wire-7", "wires", {"n": 7}, at=when(7))
    for _ in range(2):
        with pytest.raises(k.KeeperError, match="bad signature"):
            k.answer(log, RULES, "approve", rid, "person:ana", "22" * 32, at=when(7))


def test_what_is_run_is_what_was_checked(tmp_path):
    """The log act has in hand is not the one in the file: a writer that goes around the lock."""
    log, _ = _allowed_over_files(tmp_path)
    still = k._whole_log(log, RULES)
    links = k.load(log, rolled=True)
    still(links)
    with pytest.raises(k.KeeperError, match="the log was changed while it was checked, and nothing was run"):
        still([dict(links[0].items(), seal="a" * 64)] + list(links[1:]))


# ---- back through the carry records (26 Dec 2026) ----
def _far_back(tmp_path):
    """A log in more than ten files, all of them of the new form; the first call has a key."""
    log = str(tmp_path / "log.json")
    k.init(log, limit=5)
    first = _call(log, "agent:a", "first", 0)
    for n in range(1, 16):
        _note(log, n)
    k.request(log, RULES, "agent:a", "last", "notes", at=when(20))
    assert len(k.parts(log)) > 10
    return log, first


def test_the_carry_record_does_not_grow_with_the_log(tmp_path):
    """The old form named every finished request of every file before: on 20 000 calls the carry
    records were 122 of the 158 MB of the log, and the first action of a program read them all."""
    log, _ = _far_back(tmp_path)
    ended = [len(gate.carried(part)["ended"]) for part in k.parts(log)[1:]]
    assert max(ended) <= 3 and sum(ended) >= 15  # the sixteenth may have ended in the newest file
    sizes = [len(json.dumps(part[0])) for part in k.parts(log)[1:]]
    assert max(sizes[2:]) - min(sizes[2:]) < 1200


def test_a_log_of_the_old_form_goes_on_in_the_new_one_and_never_back(tmp_path, monkeypatch):
    log = str(tmp_path / "log.json")
    k.init(log, limit=5)
    with monkeypatch.context() as m:
        kit.write_form(m, k, "old")
        first = _call(log, "agent:a", "first", 0)
        for n in range(1, 6):
            _note(log, n)
    files, names = {n: _bytes(f"{log}.{n}") for n in range(1, len(k.parts(log)))}, [kit.name_of(_stored(log))]
    for n in range(6, 12):
        _note(log, n)
        names.append(kit.name_of(_stored(log)))
    assert names == sorted(names, reverse=True) and names[0] == "rolled" and names[-1] == "goes_on"
    assert all(_bytes(f"{log}.{n}") == was for n, was in files.items())  # nothing that was there is rewritten
    assert k.audit(log, RULES)["ok"] and k._Past(log).keyed(k.load(log, rolled=True), "agent:a", "first") == [[first, 1]]
    with pytest.raises(k.KeeperError, match="that request is done, not allowed"):
        k.act(log, RULES, first, lambda q: 1, at=when(30))
    # a record of the old form after one of the new says it names everything, and nobody could hold it to that
    parts = k.parts(log)
    number = gate.carried(parts[-1])["file"]
    claims = copy.deepcopy(parts[-1][0]["entry"])
    del claims["detail"]["ended"], claims["detail"]["first"]
    claims["detail"].update(finished={"notes": {"done": sorted(row["id"] for row in gate.carried(parts[-1])["ended"])}}, slips=[], keys={}, machines={})
    links = chain.build([claims])
    with open(log, "w", encoding="utf-8") as fh:
        json.dump({"rolled": list(links), "head": chain.head(links)}, fh)
    rules = str(tmp_path / "rules.json")
    with open(rules, "w", encoding="utf-8") as fh:
        json.dump(RULES, fh)
    told = k.audit(log, RULES)
    assert not gate.names_all(gate.carried(parts[number - 1])) and not told["ok"] and "the one of the file before it does not" in told["reason"]
    assert k._all_check_out(log, RULES) is None and _checker(log, rules)[1]["reason"] == told["reason"]


def test_looking_back_reads_the_start_of_each_older_file_and_not_the_file(tmp_path, monkeypatch):
    log, first = _far_back(tmp_path)
    newest = k.load(log, rolled=True)
    older = len(k.parts(log)) - 1
    read, _ = kit.counted(monkeypatch, k)
    starts, real = [], k._first_link
    monkeypatch.setattr(k, "_first_link", lambda file, *a: starts.append(file) or real(file, *a))
    past = k._Past(log)
    assert past.keyed(newest, "agent:a", "first") == [[first, 1]] and past.where(newest, first) == 1 and not past.took(newest, "a" * 64)
    assert read == [] and starts == [f"{log}.{n}" for n in range(older, 1, -1)]  # each once; the first file starts with no carry record
    assert past.last_step(newest, "agent:a", "none") is None and past.steps(newest, "agent:a", "none") == 0
    del starts[:]
    last = gate.carried(newest)["ended"][0]["id"]
    assert past.where(newest, last) == older and k._Past(log).where(newest, last) == older and starts == []  # no further back than it must


def test_looking_back_finds_the_same_in_a_file_that_was_laid_out_by_another_hand(tmp_path):
    log, first = _far_back(tmp_path)
    with open(log + ".5", encoding="utf-8") as fh:
        stored = json.load(fh)
    for text in (json.dumps(stored), json.dumps(dict(reversed(stored.items())), indent=2), json.dumps(stored, indent=1) + "\n\n"):
        with open(log + ".5", "w", encoding="utf-8") as fh:
            fh.write(text)
        assert k._first_link(log + ".5", 5, stored["head"]) is None  # the whole file is read
        assert k._Past(log).keyed(k.load(log, rolled=True), "agent:a", "first") == [[first, 1]]
    # what a keeper writes is read by its start, however long the first record is and wherever it is cut
    with open(log + ".5", encoding="utf-8") as fh:
        stored = json.load(fh)
    stored["goes_on"][0]["entry"]["detail"]["open"][:] = [dict(_open_row("€" * 90001))]
    links = chain.build([link["entry"] for link in stored["goes_on"]])
    os.remove(log + ".5")
    k._write_to(log + ".5", links)
    assert k._first_link(log + ".5", 5, chain.head(links)) == links[0]


def _open_row(text):
    return {"id": "b" * 64, "who": "agent:a", "what": "wire", "rule": "wires", "when": when(0), "data": text, "status": "waiting", "approvals": [], "checked": None}


def test_looking_back_is_stopped_by_an_older_file_that_is_missing_changed_or_not_the_one(tmp_path):
    log, first = _far_back(tmp_path)
    newest, good = k.load(log, rolled=True), _bytes(log + ".5")

    def look():
        return k._Past(log).keyed(newest, "agent:a", "first")

    def refused(data, words):
        if data is None:
            os.remove(log + ".5")
        else:
            with open(log + ".5", "wb") as fh:
                fh.write(data)
        with pytest.raises(k.KeeperError, match=words):
            look()
        with open(log + ".5", "wb") as fh:
            fh.write(good)
        assert look() == [[first, 1]]

    refused(None, "log.json.5 is missing: the log goes on from it")
    refused(good.replace(b'"who": "agent:a"', b'"who": "agent:z"', 1), "log.json.5: broken link at its first record")
    refused(good.replace(b'"file": 4', b'"file": 3', 1), "is not file 5 of the log")
    refused(good.replace(b'"how": "done"', b'"how": "over"', 1), "does not end at the stamp the file after it names")
    refused(_bytes(log + ".6"), "does not end at the stamp the file after it names")
    # (26 Dec 2026, a second reader) sealed again, it is a good record by itself: but it is not the one file 6 names
    d = json.loads(good)["goes_on"][0]["entry"]
    d["detail"]["ended"] = []
    refused(_resealed(good, d), "log.json.5 does not start with the record the file after it names")
    refused(b"", "log.json.5")
    refused(good[: len(good) // 2], "log.json.5")


def _resealed(data, entry):
    """The bytes of a file whose first record says this instead, sealed again; the rest of it, its last stamp too, is as it was."""
    stored = json.loads(data)
    link = next(iter(stored.values()))[0]
    link.update(entry=entry, seal=chain._seal(link["prev"], entry))
    return (json.dumps(stored, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


@pytest.mark.parametrize("form", kit.FORMS)
def test_find_tells_nothing_of_a_request_whose_file_was_cut(tmp_path, monkeypatch, form):
    # (26 Dec 2026) It read the file and did not ask whether it is the one the log goes on from: one cut before the
    # end of the request told that the request, done long ago, was still waiting to be carried out.
    kit.write_form(monkeypatch, k, form)
    log = str(tmp_path / "log.json")
    k.init(log, limit=4)
    first = _note(log, 0)
    for n in range(1, 9):
        _note(log, n)
    good = k.load(log + ".1")
    assert k.find(log, RULES, first)["status"] == "done"
    k.save(log + ".1", good[:1], None)
    for prefix in (first, first[:8]):
        with pytest.raises(k.KeeperError, match="log.json.1 does not end at the stamp the file after it names"):
            k.find(log, RULES, prefix)


def test_a_slip_an_older_file_no_longer_names_is_not_taken_a_second_time(tmp_path):
    # The file that says the slip was taken is changed and sealed again, the slip handed in once more, and the file put
    # back. Until 26 Dec 2026, on a log of the third form, the slip was then taken twice and the audit had nothing to say.
    log, inbox, rules = str(tmp_path / "log.json"), str(tmp_path / "in"), {"notes": {"approval": False}}
    k.init(log, limit=4)
    k.submit(inbox, "agent:a", "handed in", "notes", {"n": 1}, at=when(0))
    (name,), slip = os.listdir(inbox), _bytes(os.path.join(inbox, os.listdir(inbox)[0]))
    rid = k.ingest(log, rules, inbox, at=when(0))["taken"][0]["id"]
    k.act(log, rules, rid, lambda q: 1, at=when(0))
    for n in range(1, 9):
        _note(log, n)
    number = next(d["file"] for d in k._Past(log).details(k.load(log, rolled=True)) if any("slip" in row for row in d["ended"])) + 1
    good = _bytes(f"{log}.{number}")
    entry = json.loads(good)["goes_on"][0]["entry"]
    entry["detail"]["ended"] = [row for row in entry["detail"]["ended"] if "slip" not in row]
    with open(f"{log}.{number}", "wb") as fh:
        fh.write(_resealed(good, entry))
    was = _bytes(log)
    with open(os.path.join(inbox, name), "wb") as fh:
        fh.write(slip)
    with pytest.raises(k.KeeperError, match="does not start with the record the file after it names"):
        k.ingest(log, rules, inbox, at=when(20))
    assert _bytes(log) == was and name in os.listdir(inbox)
    with open(f"{log}.{number}", "wb") as fh:
        fh.write(good)
    assert k.ingest(log, rules, inbox, at=when(20))["known"] == 1 and _bytes(log) == was


@pytest.mark.parametrize("seen", [True, False])
def test_a_writer_whose_lock_was_deleted_leaves_the_files_of_a_log_another_rolled_over(tmp_path, monkeypatch, seen):
    # Until 26 Dec 2026 it put the other's new file in the place of the full one, said that nothing was written, and
    # the records of the full file were gone. seen: it finds that its lock is gone; not seen: the lock goes after it looked.
    log = str(tmp_path / "log.json")
    k.init(log, limit=6)
    first = [_note(log, 0), _note(log, 1)]
    full = _bytes(log)
    if not seen:
        monkeypatch.setattr(k, "_still_locked", lambda *a: None)

    def change(links):
        os.remove(log + ".lock")
        k.request(log, RULES, "agent:b", "other", "notes", at=when(2))
        return gate.request(RULES, links, "agent:a", "late", "notes", when(3))

    with pytest.raises(k.KeeperError, match="was taken from this writer before it saved" if seen else "was written by another writer while this one was at work; nothing was written"):
        k.update(log, change, rules=RULES)
    assert _bytes(log + ".1") == full and _names(tmp_path) == ["log.json", "log.json.1"]
    assert k.audit(log, RULES)["ok"] and [q["what"] for q in k.requests(log, RULES)] == ["note-0", "note-1", "other"] and first


def _over_an_old_record(log, **changed):
    """The newest file of a log whose second file starts with a carry record of the second form, with these fields changed."""
    def of(**detail):
        return {"who": "keeper", "what": "carry", "rule": "carry", "when": when(0), "detail": {"kind": "carry", "open": [], **detail}}

    links = chain.build([of(**{"file": 1, "from": "0" * 64, "records": 3, "finished": {"notes": {"done": ["a" * 64, "b" * 64]}},
                               "slips": [], "keys": {}, "machines": {}, **changed})])
    if os.path.exists(f"{log}.2"):
        os.remove(f"{log}.2")
    k._write_to(f"{log}.2", links)
    return chain.build([of(**{"file": 2, "from": chain.head(links), "first": links[0]["seal"], "records": 6, "ended": []})])


def test_a_record_of_the_second_form_in_an_older_file_is_refused_in_words_when_its_finished_requests_are_not_well_formed(tmp_path):
    # (26 Dec 2026) The gate is not given an older file, and looking back fell over such a record with an error of Python's own.
    log, a, b = str(tmp_path / "log.json"), "a" * 64, "b" * 64
    assert [hit[:3] for hit in k._Past(log).starts_with(_over_an_old_record(log), a)] == [(a, "notes", "done")]
    for finished in (1.5, [], {"notes": 1.5}, {"notes": {}}, {"": {"done": [a]}}, {"notes": {"over": [a]}}, {"notes": {"done": a}}, {"notes": {"done": []}},
                     {"notes": {"done": [1]}}, {"notes": {"done": ["x"]}}, {"notes": {"done": [b, a]}}, {"notes": {"done": [a, a]}}):
        newest = _over_an_old_record(log, finished=finished)
        for look in (lambda past: past.starts_with(newest, a), lambda past: past.keyed(newest, "agent:a", "k"), lambda past: list(past.with_keys(newest))):
            with pytest.raises(k.KeeperError, match="log.json.2 does not hold a log" if isinstance(finished, dict) else "log.json.2 does not end at the stamp"):
                look(k._Past(log))
    newest = _over_an_old_record(log, keys={"agent:a": {"k": [["c" * 64, 1]]}})
    with pytest.raises(k.KeeperError, match="names under a key a request the files before it do not show \\(cccccccccccc\\)"):
        list(k._Past(log).with_keys(newest))


def test_a_refusal_of_a_request_that_ended_long_ago_is_told_by_the_start_of_its_id_too(tmp_path, form):
    log = str(tmp_path / "log.json")
    k.init(log, limit=4)
    first = _note(log, 0)
    for n in range(1, 9):
        _note(log, n)
    for prefix in (first, first[:12], first[:6]):
        with pytest.raises(k.KeeperError, match="keeper: that request is done, not allowed"):
            k.act(log, RULES, prefix, lambda q: 1, at=when(20))
        with pytest.raises(k.KeeperError, match="gate: no approval needed"):
            k.answer(log, RULES, "approve", prefix, "person:ana", at=when(20))
        assert k.find(log, RULES, prefix)["what"] == "note-0"
    for prefix, words in ((first[:5], "at least 6"), ("0" * 64, "no request starts with"), ("", "at least 6")):
        with pytest.raises(k.KeeperError) as err:
            k.act(log, RULES, prefix, lambda q: 1, at=when(20))
        plain = str(tmp_path / "plain.json")
        if not os.path.exists(plain):
            k.init(plain)
            _note(plain, 0)
        with pytest.raises(k.KeeperError) as same:
            k.act(plain, RULES, prefix, lambda q: 1, at=when(20))
        assert str(err.value) == str(same.value)
