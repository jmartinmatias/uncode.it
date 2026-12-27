"""How often one call of the keeper reads a file of the log from disk, counted (SPEC.md, "What
one call reads"). Added 7 Dec 2026, evening: each read checks the file, and on a rolled log the
newest file starts with a carry record that grows with the history.

The bound: one read of the newest file for each locked operation (each save), under the lock;
one read for a call that only looks. `check` looks, runs the command, and saves: two reads.
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_kit_spec = importlib.util.spec_from_file_location("rolled_kit", os.path.join(HERE, "test_rolled_kit.py"))
kit = importlib.util.module_from_spec(_kit_spec)
_kit_spec.loader.exec_module(kit)
when = kit.when
_spec = importlib.util.spec_from_file_location("keeper_reads", os.path.join(HERE, "__init__.py"))
k = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(k)

RULES = {"notes": {"approval": False}, "wires": {"approval": True, "approvers": ["person:ana"]},
         "tested": {"approval": False, "check": True, "checkers": ["person:bo"]}}


def rolled_log(tmp_path, limit=5):
    path = str(tmp_path / "log.json")
    k.init(path, limit=limit)
    for n in range(7):
        rid = k.request(path, RULES, "agent:a", "note %d" % n, "notes", at=when(n))
        k.act(path, RULES, rid, lambda q: "ok", at=when(n))
    assert len(k.parts(path)) > 3
    return path


def test_each_call_reads_the_newest_file_once_for_each_save_and_once_to_look(tmp_path, monkeypatch):
    path = rolled_log(tmp_path)
    read, _ = kit.counted(monkeypatch, k)

    def reads(call):
        del read[:]
        out = call()
        return out, list(read)

    rid, n = reads(lambda: k.request(path, RULES, "agent:a", "wire", "wires", at=when(20)))
    assert n == ["log.json"]
    assert reads(lambda: k.pending(path, RULES))[1] == ["log.json"]
    assert reads(lambda: k.find(path, RULES, rid[:8]))[1] == ["log.json"]
    assert reads(lambda: k.answer(path, RULES, "approve", rid, "person:ana", at=when(21)))[1] == ["log.json"]
    out, n = reads(lambda: k.act(path, RULES, rid, lambda q: {"sent": q["what"]}, at=when(22)))
    # every file once, before the lock is taken (25 Dec 2026: act checks the whole log before it runs
    # anything), then the newest for the start and for the outcome
    files = len(k.parts(path))
    names = sorted(["log.json"] + ["log.json.%d" % i for i in range(1, files)])
    assert out == {"ok": True, "result": {"sent": "wire"}} and sorted(n) == sorted(names + ["log.json"] * 2)
    left = k.request(path, RULES, "agent:a", "left", "notes", at=when(23))
    k.update(path, lambda log: k.gate.start(RULES, log, left, when(24)), rules=RULES)
    assert reads(lambda: k.resolve(path, RULES, left, "person:ana", done="seen", at=when(25)))[1] == ["log.json"]
    tested = k.request(path, RULES, "agent:a", "tested", "tested", at=when(26))
    # check looks for the request, runs what it was handed outside the lock, and saves
    assert reads(lambda: k.check(path, RULES, tested, "person:bo", lambda q: (True, "fine"), at=when(27)))[1] == ["log.json"] * 2
    files = len(k.parts(path))
    names = sorted(["log.json"] + ["log.json.%d" % i for i in range(1, files)])
    assert sorted(reads(lambda: k.audit(path, RULES))[1]) == names  # every file, each once
    assert sorted(reads(lambda: k.requests(path, RULES))[1]) == names
    monkeypatch.undo()
    assert k.audit(path, RULES)["ok"]


def test_the_effect_is_handed_the_request_as_the_log_holds_it_and_the_log_is_not_checked_again_for_it(tmp_path, monkeypatch):
    """act handed the effect the request as found, a second time, in the log "start" had just
    been added to: one more check of every stamp of the newest file. Now it is the request found
    under the lock, as started. What the effect gets is what `find` gives at that moment."""
    for name, limit in (("one.json", None), ("rolled.json", 3)):
        path = str(tmp_path / name)
        k.init(path, limit=limit)
        for n in range(2):
            k.act(path, RULES, k.request(path, RULES, "agent:a", "n", "notes", at=when(n)), lambda q: n, at=when(n))
        rid = k.request(path, RULES, "agent:a", "wire", "wires", {"to": "bo", "n": [1, 2.5, None, True]}, at=when(3))
        k.answer(path, RULES, "approve", rid, "person:ana", at=when(4))
        got = []
        read, checks = kit.counted(monkeypatch, k)

        def effect(q):
            seen = len(checks)
            got.append((q, k.find(path, RULES, rid)))
            del checks[seen:], read[1:]
            return "sent"

        assert k.act(path, RULES, rid, effect, at=when(5)) == {"ok": True, "result": "sent"}
        monkeypatch.undo()
        handed, found = got[0]
        assert handed == found and handed["status"] == "started" and handed["approvals"] == ["person:ana"]
        assert k.gate._record._hash.hash_value(handed) == k.gate._record._hash.hash_value(found)
        assert read == [name] * 2
        if limit is None:
            # the request found, "start" added, the outcome added, the gate checking the log once
            # for each: three checks. There were six, then five while the gate checked twice for
            # a start and an outcome (changed 7 Dec 2026 with the gate).
            assert len(checks) == 3, checks


def test_a_rules_file_that_gives_a_name_twice_is_refused(tmp_path):
    """Until 27 Dec 2026 the command took the last of two rules of one name, as json.load does and without
    a word: under this file "pay" was allowed at once, while its first line asks for two people."""
    two, none = '{"approval": true, "needs": 2, "approvers": ["person:ana", "person:bo"]}', '{"approval": false}'
    rules, path = tmp_path / "rules.json", str(tmp_path / "log.json")
    k.init(path)

    def said(text):
        rules.write_text(text, encoding="utf-8")
        try:
            return k.read_rules(str(rules))
        except k.KeeperError as err:
            return str(err)

    twice = "keeper: cannot read rules from %s: it gives a name twice in one object, %s, so two readers can read two rules in it"
    for text, name in (('{"pay": %s, "pay": %s}' % (two, none), '"pay"'),
                       ('{"pay": %s, "p\\u0061y": %s}' % (two, none), '"pay"'),  # one name, written in two ways
                       ('{"pay": {"approval": true, "needs": 2, "needs": 1, "approvers": ["person:ana", "person:bo"]}}', '"needs"'),
                       ('{"pay": {"approval": true, "approvers": ["person:ana"], "keys": {"person:ana": "aa", "person:ana": "bb"}}}', '"person:ana"')):
        assert said(text) == twice % (rules, name), text
        assert k.main([path, str(rules), "request", "--as", "agent:a", "--what", "pay 1", "--rule", "pay"]) == 1
    assert not k.load(path)  # nothing was asked, so nothing ran
    for text in ("", "[]", "null", "{", '{"pay": 1'):
        assert said(text) == "keeper: cannot read rules from %s" % rules, text
    fine = '{"pay": %s, "read": %s}' % (two, none)  # the same names in two objects are not twice in one
    assert said(fine) == {"pay": {"approval": True, "needs": 2, "approvers": ["person:ana", "person:bo"]}, "read": {"approval": False}}
    assert k.main([path, str(rules), "request", "--as", "agent:a", "--what", "pay 1", "--rule", "pay"]) == 0
    assert k.pending(path, k.read_rules(str(rules)))[0]["rule"] == "pay"
