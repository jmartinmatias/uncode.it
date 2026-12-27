"""Tests for the toolbox on a keeper log that goes on in new files (SPEC.md, "A log in several files").

Until 7 Dec 2026 the toolbox read the whole history from one file and refused a rolled log.
The rules these follow are proved in Lean on a model (`toolbox_roll_*` in
proofs/lean/Uncode/Level5.lean); the code is tested against them here.
"""
import importlib.util
import json
import os
import signal
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
_kit_spec = importlib.util.spec_from_file_location("rolled_kit", os.path.join(HERE, "..", "..", "level-4", "keeper", "test_rolled_kit.py"))
kit = importlib.util.module_from_spec(_kit_spec)
_kit_spec.loader.exec_module(kit)
when = kit.when


def fresh(name="toolbox_roll_module"):
    """The toolbox as a new process has it: nothing remembered of any file."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


t = fresh()
k = t.keeper
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}


def box_with(path, ran, mod=None, fail_times=0, **extra):
    def note(args):
        ran.append(args)
        if len([a for a in ran if a == args]) <= fail_times:
            raise RuntimeError("not yet")
        return {"did": args}

    tools = {"note": {"fn": note, "rule": "free", **extra}, "pay": {"fn": note, "rule": "money"}}
    return (mod or t).toolbox(path, RULES, "agent:a", tools)


def new_log(tmp_path, limit=4, name="log.json"):
    p = str(tmp_path / name)
    k.init(p, limit=limit)
    return p


def fill(path, box, count, start=0):
    """`count` finished calls under keys of their own: three records each."""
    for n in range(start, start + count):
        assert box.call("note", {"n": n}, key="fill-%d" % n, at=when(n))["status"] == "done"


def files(path):
    return len(k.parts(path))


def plain(story):
    """A story without what differs between a log in one file and the same log in several: the ids."""
    return {name: value for name, value in story.items() if name != "id"}


# ---- a keyed call finished before a roll-over is not run again (toolbox_roll_finished_call_is_not_run_again) ----


@pytest.fixture(params=kit.FORMS)
def form(request, monkeypatch):
    """The form of the carry records this process writes: see test_rolled_kit. A process made by
    `fresh` goes on in the new one."""
    kit.write_form(monkeypatch, k, request.param)
    return request.param


def test_a_keyed_call_finished_in_the_first_file_and_called_again_in_the_third_runs_nothing(tmp_path):
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    first = box.call("note", {"n": "once"}, key="k", at=when(0))
    assert first["status"] == "done" and first["result"] == {"did": {"n": "once"}} and files(path) == 1
    fill(path, box, 3, start=1)
    assert files(path) >= 3 and len(ran) == 4
    size = sum(len(part) for part in k.parts(path))
    again = box_with(path, ran).call("note", {"n": "once"}, key="k", at=when(50))  # the restart
    assert again == first and len(ran) == 4
    assert sum(len(part) for part in k.parts(path)) == size  # nothing was written
    assert box.story("k") == first and box.ask("note", {"n": "once"}, key="k") == first["id"]
    assert k.audit(path, RULES) == {"ok": True, "at": -1, "reason": ""}


def test_a_process_that_has_read_nothing_yet_finds_the_old_call_too(tmp_path, form):
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    first = box.call("note", 1, key="k", at=when(0))
    fill(path, box, 5, start=1)
    assert files(path) >= 4
    again = box_with(path, ran, mod=fresh("toolbox_roll_cold")).call("note", 1, key="k", at=when(60))
    assert again == first and ran.count(1) == 1


def test_a_key_used_in_an_old_file_for_a_different_call_is_refused(tmp_path):
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    box.call("note", 1, key="k", at=when(0))
    fill(path, box, 3, start=1)
    with pytest.raises(t.ToolboxError, match="already used for a different call"):
        box.call("note", 2, key="k")
    assert ran.count(2) == 0


# ---- the same answers as on one file (toolbox_roll_call_answers_as_on_the_whole_history) ----
def _a_life(path):
    """A run of calls of every kind; gives every story a caller saw and the final history."""
    ran, seen = [], []
    box = box_with(path, ran, fail_times=1, repeatable=True)
    seen.append(box.call("note", "a", key="a", at=when(1)))          # fails once: failed
    seen.append(box.call("pay", 5, key="p", at=when(2)))             # waits for ana
    seen.append(box.call("note", "b", key="b", at=when(3)))          # fails once: failed
    seen.append(box.retry("a", at=when(4)))                          # asked once more
    seen.append(box.call("note", "a", key="a", at=when(5)))          # done at the second request
    k.answer(path, RULES, "approve", seen[1]["id"], "person:ana", at=when(6))
    seen.append(box.call("pay", 5, key="p", at=when(7)))             # allowed now: runs, fails once
    seen.append(box.call("note", "c", at=when(8)))                   # no key
    seen.append(box.call("pay", 6, key="q", at=when(9)))
    k.answer(path, RULES, "deny", seen[-1]["id"], "person:ana", at=when(10))
    seen.append(box.call("pay", 6, key="q", at=when(11)))            # denied: not run
    seen.append(box.call("note", "a", key="a", at=when(12)))         # done long ago
    seen.append(box.call("note", "b", key="b", at=when(13)))         # failed stays failed
    return [plain(s) for s in seen], [plain(s) for s in box.history()], ran


@pytest.mark.parametrize("limit", [2, 3, 4, 5, 7])
def test_every_call_is_answered_on_a_rolled_log_as_on_a_log_in_one_file(tmp_path, limit, form):
    one = str(tmp_path / "one.json")
    k.init(one)
    rolled = new_log(tmp_path, limit=limit, name="rolled.json")
    want, got = _a_life(one), _a_life(rolled)
    assert got == want
    assert files(rolled) >= 3 and files(one) == 1
    assert k.audit(rolled, RULES)["ok"]
    assert [plain(s) for s in t.history(rolled, RULES)] == [plain(s) for s in t.history(one, RULES)]
    strip = lambda items: [{n: v for n, v in item.items() if n != "id"} for item in items]
    assert strip(t.timeline(rolled, RULES)) == strip(t.timeline(one, RULES))


# ---- a retry after a failure, across a roll-over ----
def test_a_retry_after_a_failure_in_an_older_file(tmp_path, form):
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran, fail_times=1, repeatable=True)
    failed = box.call("note", "x", key="k", at=when(0))
    assert failed["status"] == "failed" and ran == ["x"]
    fill(path, box_with(path, []), 3, start=1)
    assert files(path) >= 3
    assert box.call("note", "x", key="k", at=when(40)) == failed and ran == ["x"]  # a failure is final until retry
    asked = box.retry("k", at=when(41))
    assert asked["status"] == "allowed" and asked["id"] != failed["id"] and asked["key"] == "k"
    done = box.call("note", "x", key="k", at=when(42))
    assert done["status"] == "done" and done["id"] == asked["id"] and ran == ["x", "x"]
    with pytest.raises(t.ToolboxError, match="is done, not failed"):
        box.retry("k")
    assert [s["status"] for s in box.history() if s["key"] == "k"] == ["failed", "done"]
    assert k.audit(path, RULES)["ok"]


def test_a_retry_is_refused_across_files_as_in_one(tmp_path):
    path = new_log(tmp_path)
    box = box_with(path, [], fail_times=1)  # not repeatable
    box.call("note", "x", key="k", at=when(0))
    fill(path, box_with(path, []), 3, start=1)
    with pytest.raises(t.ToolboxError, match="is not repeatable"):
        box.retry("k")
    with pytest.raises(t.ToolboxError, match="no call of this toolbox has the key 'nope'"):
        box.retry("nope")


# ---- a call left started in an older file ----
def test_a_call_left_started_before_a_roll_over_is_not_run_again_and_is_reported(tmp_path):
    path, ran = new_log(tmp_path), []

    def dies(args):
        ran.append(args)
        raise KeyboardInterrupt  # the process is stopped while the tool runs

    tools = {"pay": {"fn": dies, "rule": "free"}}
    with pytest.raises(KeyboardInterrupt):
        t.toolbox(path, RULES, "agent:a", tools).call("pay", 7, key="p", at=when(0))
    fill(path, box_with(path, []), 3, start=1)
    assert files(path) >= 3
    after = t.toolbox(path, RULES, "agent:a", tools)
    story = after.call("pay", 7, key="p", at=when(40))
    assert story["status"] == "started" and story["started_at"] == when(0) and ran == [7]
    assert after.stuck() == [story]
    k.resolve(path, RULES, story["id"], "person:ana", done="the money left", at=when(41))
    resolved = after.call("pay", 7, key="p", at=when(42))
    assert resolved["status"] == "done" and resolved["resolved_by"] == "person:ana" and resolved["started_at"] == when(0)
    assert ran == [7] and after.stuck() == []


def test_a_repeatable_call_left_started_before_a_roll_over_is_asked_again_once(tmp_path):
    path, ran = new_log(tmp_path), []

    def dies(args):
        ran.append(args)
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        t.toolbox(path, RULES, "agent:a", {"note": {"fn": dies, "rule": "free", "repeatable": True}}).call("note", 7, key="p", at=when(0))
    fill(path, box_with(path, []), 3, start=1)
    box = box_with(path, ran, repeatable=True)
    done = box.call("note", 7, key="p", at=when(40))
    assert done["status"] == "done" and ran == [7, 7]
    assert [s["status"] for s in box.history() if s["key"] == "p"] == ["failed", "done"]
    assert box.call("note", 7, key="p", at=when(41)) == done and ran == [7, 7]


def test_an_approval_given_after_a_roll_over_lets_the_call_run_once(tmp_path):
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    waiting = box.call("pay", 9, key="p", at=when(0))
    assert waiting["status"] == "waiting"
    fill(path, box, 3, start=1)
    assert files(path) >= 3 and box.call("pay", 9, key="p", at=when(40)) == waiting
    k.answer(path, RULES, "approve", waiting["id"], "person:ana", at=when(41))
    stories = box.run_allowed(at=when(42))
    assert [s["status"] for s in stories] == ["done"] and stories[0]["approved_by"] == ["person:ana"]
    assert stories[0]["asked_at"] == when(0) and ran.count(9) == 1
    assert box.call("pay", 9, key="p", at=when(43)) == stories[0] and ran.count(9) == 1


# ---- what a call reads ----
def test_a_call_reads_each_older_file_once_to_check_it_and_nothing_else_more_however_long_the_history(tmp_path, monkeypatch):
    """Counted, not timed: a call with a new key and a call with an old one read the newest file a
    fixed number of times. The new one runs a tool, so it reads each older file once first."""
    seen = {}
    for name, calls in (("short", 5), ("long", 41)):
        path, ran = new_log(tmp_path, limit=6, name=name + ".json"), []
        box = box_with(path, ran)
        box.call("note", "first", key="first", at=when(0))
        fill(path, box, calls, start=1)
        read, _ = kit.counted(monkeypatch, t.keeper, sizes=True)
        box.call("note", "new", key="new-key", at=when(200))
        new = list(read)
        del read[:]
        box.call("note", "first", key="first", at=when(201))
        old = list(read)
        monkeypatch.undo()
        # a call that runs a tool checks the whole log first, each older file once (25 Dec 2026)
        older = [n for n, _ in new if n != name + ".json"]
        assert sorted(older) == sorted("%s.json.%d" % (name, n) for n in range(1, files(path))) and all(count <= 7 for _, count in new)
        new = [n for n, _ in new if n not in older]
        # the old call's story is read from the one file that holds it, the first
        assert {n for n, _ in old} <= {name + ".json", name + ".json.1"} and all(count <= 7 for _, count in old)
        seen[name] = (len(new), len(old))
    assert files(str(tmp_path / "short.json")) == 4 and files(str(tmp_path / "long.json")) == 26
    # besides that check, the same handful of reads of one small file, after 4 files or after 26 (one
    # read more or less, by where in its newest file each log stood)
    assert all(new <= 8 and old <= 6 for new, old in seen.values())


def _cold(monkeypatch, name, path, tools=None):
    """A toolbox as a new process has it, with every file it reads counted: (box, ran, read)."""
    cold, ran = fresh(name), []
    read, _ = kit.counted(monkeypatch, cold.keeper, sizes=True)
    box = cold.toolbox(path, RULES, "agent:a", tools) if tools else box_with(path, ran, mod=cold)
    return box, ran, read


def test_the_first_look_of_a_new_process_reads_the_newest_file_and_at_most_one_older_file(tmp_path, monkeypatch, form):
    """Counted from a cold start, at 20 files. The carry records name every finished call with its key
    and the file it ended in, so a new process reads the newest file, and for a key whose call ended
    in an older file that one file. Until 7 Dec 2026 it read every older file. (Of the others it reads
    the carry record they start with: the keeper's tests of looking back count that.) Past a carry record
    of the second form it reads each file down to that one, once (27 Dec 2026): see kit.read_whole."""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    first = box.call("note", "first", key="first", at=when(0))
    n = 1
    while files(path) < 9:
        fill(path, box, 1, start=n)
        n += 1
    middle = box.call("note", "middle", key="middle", at=when(n))
    while files(path) < 20:
        n += 1
        fill(path, box, 1, start=n)
    whole = sum(len(part) for part in k.parts(path))
    newest = k.load(path, rolled=True)
    where = {key: k._Past(path).keyed(newest, "agent:a", key) for key in ("first", "middle")}
    assert files(path) == 20 and whole > 110
    assert where["first"] == [[first["id"], 1]] and where["middle"][0][0] == middle["id"] and 8 <= where["middle"][0][1] <= 10
    for at, (key, told) in enumerate((("first", first), ("middle", middle))):
        again, ran2, read = _cold(monkeypatch, "toolbox_roll_cold_%d" % at, path)
        assert again.call("note", key, key=key, at=when(900)) == told and ran2 == []
        monkeypatch.undo()
        old = kit.read_whole(k, path, where[key][0][1])
        assert form != "new" or old == {"log.json.%d" % where[key][0][1]}  # so at most 56 records read, of more than 110
        names = sorted(name for name, _ in read if name != "log.json")
        assert names == sorted(old) and len(read) <= len(old) + 7 and all(count <= 7 for _, count in read)
    new, ran2, read = _cold(monkeypatch, "toolbox_roll_cold_new", path)
    assert new.call("note", "new", key="never-used", at=when(901))["status"] == "done" and ran2 == ["new"]
    monkeypatch.undo()
    # this one runs a tool: each older file once, to check the whole log first (25 Dec 2026), and the
    # one this very call filled and left behind it
    names = [name for name, _ in read]
    assert sorted(set(names) - {"log.json", "log.json.20"}) == sorted("log.json.%d" % n for n in range(1, 20))
    assert all(names.count("log.json.%d" % n) == 1 for n in range(1, 20)) and names.count("log.json") <= 5
    assert k.audit(path, RULES)["ok"]


def test_a_call_started_in_one_file_and_ended_in_a_later_one_is_told_whole_to_a_new_process(tmp_path, monkeypatch, form):
    path, ran = new_log(tmp_path), []

    def dies(args):
        ran.append(args)
        raise KeyboardInterrupt

    tools = {"pay": {"fn": dies, "rule": "free"}}
    with pytest.raises(KeyboardInterrupt):
        t.toolbox(path, RULES, "agent:a", tools).call("pay", 7, key="p", at=when(0))
    fill(path, box_with(path, []), 3, start=1)
    started = files(path)
    k.resolve(path, RULES, t.toolbox(path, RULES, "agent:a", tools).story("p")["id"], "person:ana", done="the money left", at=when(41))
    fill(path, box_with(path, []), 6, start=50)
    (_, ended), = k._Past(path).keyed(k.load(path, rolled=True), "agent:a", "p")
    assert 1 < started <= ended < files(path) - 2
    box, _, read = _cold(monkeypatch, "toolbox_roll_cold_started", path, tools)
    story = box.call("pay", 7, key="p", at=when(90))
    monkeypatch.undo()
    assert story["status"] == "done" and story["resolved_by"] == "person:ana" and story["started_at"] == when(0)
    assert story["asked_at"] == when(0) and story["ended_at"] == when(41) and ran == [7]
    # the file it ended in, and back from there to the file that holds its start: the first
    assert {name for name, _ in read} == {"log.json"} | {"log.json.%d" % n for n in range(1, ended + 1)} | kit.read_whole(k, path, ended)


def test_a_key_a_machine_step_was_recorded_under_is_refused_for_a_call_on_a_rolled_log_as_on_one_file(tmp_path, form):
    for name, limit in (("one.json", None), ("rolled.json", 4)):
        path = str(tmp_path / name)
        k.init(path, limit=limit)
        rid = k.request(path, RULES, "agent:a", "event", "free", {"machine": "run", "n": 0, "event": "GO", "payload": None, "key": "k"}, at=when(0))
        assert k.act(path, RULES, rid, lambda q: {"state": "s", "context": {}}, at=when(0))["ok"]
        ran = []
        box = box_with(path, ran)
        fill(path, box, 3, start=1)
        cold = fresh("toolbox_roll_shared_" + name[:3])
        with pytest.raises(cold.ToolboxError, match="the key 'k' was already used for a different call"):
            box_with(path, ran, mod=cold).call("note", 1, key="k", at=when(50))
        assert 1 not in ran
    assert files(str(tmp_path / "one.json")) == 1 and files(str(tmp_path / "rolled.json")) >= 3


def test_a_carry_record_that_names_a_request_its_file_does_not_hold_stops_the_call(tmp_path):
    """The toolbox believes the carry record, as every writer does; `audit` does not. One that names
    under a key a request which the file before it does not hold is found at the first call."""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    fill(path, box, 5, start=1)
    assert files(path) >= 3
    kit.forge(t._chain, path, lambda d: d["ended"].append({"id": "f" * 64, "who": "agent:a", "rule": "free", "how": "done", "key": "k"}))
    cold = fresh("toolbox_roll_forged_new")
    with pytest.raises(cold.ToolboxError, match="does not hold the request .* the carry record names under a key"):
        box_with(path, ran, mod=cold).call("note", 1, key="k", at=when(60))
    assert 1 not in ran[5:] and k.audit(path, RULES)["ok"] is False


def test_a_carry_record_that_names_the_wrong_file_for_a_key_stops_the_call(tmp_path, monkeypatch):
    """The same for one of the old form, which names the file of every key."""
    kit.write_form(monkeypatch, k, "old")
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    box.call("note", 1, key="k", at=when(0))
    fill(path, box, 5, start=1)
    assert files(path) >= 3
    kit.forge(t._chain, path, lambda d: d["keys"]["agent:a"]["k"][0].__setitem__(1, 2))
    cold = fresh("toolbox_roll_forged")
    with pytest.raises(cold.ToolboxError, match="does not hold the request .* the carry record names under a key"):
        box_with(path, ran, mod=cold).call("note", 1, key="k", at=when(60))
    assert ran.count(1) == 1
    verdict = k.audit(path, RULES)
    assert verdict["ok"] is False and "names another file than the one a request ended in" in verdict["reason"]


def test_an_older_file_that_was_changed_is_refused_at_a_call_of_a_key_that_ended_in_it(tmp_path):
    """The older file must end at the stamp the carry record names. Here the last record of the
    file, how the keyed call ended, is rewritten and the file is made whole again: it reads as a
    good file, and what it says must not be handed back as the result of the call."""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    fill(path, box, 1)
    box.call("note", "first", key="first", at=when(5))
    box.call("note", "later", key="later", at=when(10))
    assert files(path) == 2 and k.load(path + ".1", rolled=True)[-1]["entry"]["detail"]["result"] == {"did": "first"}
    entries = [link["entry"] for link in k.load(path + ".1", rolled=True)]
    entries[-1] = dict(entries[-1], detail=dict(entries[-1]["detail"], result={"did": "nothing of the kind"}))
    k.save(path + ".1", t._chain.build(entries))
    cold = fresh("toolbox_roll_changed_older")
    with pytest.raises((cold.ToolboxError, cold.keeper.KeeperError), match="does not end at the stamp the file after it names"):
        box_with(path, ran, mod=cold).call("note", "first", key="first", at=when(11))
    assert ran.count("first") == 1


def _changed(path, change):
    """Change the records of a file with `change`, which is given what is stored; its stamps stay unless it makes them anew."""
    with open(path, encoding="utf-8") as fh:
        good = fh.read()
    stored = json.loads(good)
    change(next(iter(stored.values())))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(stored, ensure_ascii=False, indent=1) + "\n")
    return good


def _put_back(path, good):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(good)


def test_a_key_an_older_file_no_longer_names_is_not_asked_anew(tmp_path):
    """(26 Dec 2026, a second reader) The carry record that names the key is changed and sealed again, the
    call made, and the file put back. The call was refused before it ran, but a new request under the key
    had been written: the next call ran the tool a second time, and the audit had nothing to say."""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    box.call("note", "first", key="first", at=when(0))
    fill(path, box, 9, start=1)
    assert files(path) > 4

    def forget_it(links):
        links[0]["entry"]["detail"]["ended"] = [row for row in links[0]["entry"]["detail"]["ended"] if row.get("key") != "first"]
        links[0]["seal"] = t._chain._seal(links[0]["prev"], links[0]["entry"])

    good, was = _changed(path + ".2", forget_it), k.load(path, rolled=True)
    cold = fresh("toolbox_roll_unnamed_key")
    for call in (lambda b: b.call("note", "first", key="first", at=when(20)), lambda b: b.ask("note", "first", key="first", at=when(20))):
        with pytest.raises(cold.ToolboxError, match="log.json.2 does not start with the record the file after it names"):
            call(box_with(path, ran, mod=cold))
    assert k.load(path, rolled=True) == was
    _put_back(path + ".2", good)
    assert box_with(path, ran, mod=cold).call("note", "first", key="first", at=when(21))["result"] == {"did": "first"} and ran.count("first") == 1


def test_a_result_changed_in_an_older_file_is_not_handed_back(tmp_path, form):
    """The last stamp of the file is as it was: only its own seals tell. (26 Dec 2026)"""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    box.call("note", "first", key="first", at=when(0))
    fill(path, box, 9, start=1)
    done = next(i for i, link in enumerate(k.load(path + ".1", rolled=True)) if link["entry"]["detail"]["kind"] == "done")
    good = _changed(path + ".1", lambda links: links[done]["entry"]["detail"].update(result={"did": "nothing of the kind"}))
    cold = fresh("toolbox_roll_changed_result")
    with pytest.raises(cold.ToolboxError, match=f"log.json.1: broken link at record {done}: the file was changed"):
        box_with(path, ran, mod=cold).call("note", "first", key="first", at=when(20))
    _put_back(path + ".1", good)
    assert box_with(path, ran, mod=cold).call("note", "first", key="first", at=when(21))["result"] == {"did": "first"} and ran.count("first") == 1


def test_a_result_in_an_older_file_written_anew_is_not_handed_back(tmp_path, form):
    """(27 Dec 2026) Every seal of the file was made again, far behind a carry record of the second form, which gives
    the number of the file and not its last stamp: the toolbox handed back what the file then said."""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    box.call("note", "first", key="first", at=when(0))
    fill(path, box, 11, start=1)
    assert files(path) >= 7
    seen = []

    def change(d):
        if d.get("result") == {"did": "first"}:
            seen.append(d.update(result={"did": "nothing of the kind"}))

    with open(path + ".1", encoding="utf-8") as fh:
        good = fh.read()
    kit.anew(k._chain, path + ".1", change)
    cold = fresh("toolbox_roll_anew")
    assert len(seen) == 1 and cold.keeper.load(path + ".1")
    for use in (lambda b: b.call("note", "first", key="first", at=when(20)), lambda b: b.story("first"), lambda b: b.history()):
        with pytest.raises(cold.ToolboxError, match="log.json.1 does not end at the stamp the file after it names"):
            use(box_with(path, ran, mod=cold))
    _put_back(path + ".1", good)
    assert box_with(path, ran, mod=cold).call("note", "first", key="first", at=when(21))["result"] == {"did": "first"} and ran.count("first") == 1


def test_a_program_that_has_run_a_call_reads_no_more_for_a_far_one(tmp_path, monkeypatch, form):
    """(27 Dec 2026) The check before a tool runs has gone over every file, so nothing is read again on the way
    back past a carry record of the second form: only the file the call ended in."""
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    box.call("note", "first", key="first", at=when(0))
    fill(path, box, 11, start=1)
    again, ran2, read = _cold(monkeypatch, "toolbox_roll_warm", path)
    again.call("note", "new", key="never-used", at=when(20))
    del read[:]
    assert again.call("note", "first", key="first", at=when(21))["result"] == {"did": "first"} and ran2 == ["new"]
    monkeypatch.undo()
    assert {name for name, _ in read} == {"log.json", "log.json.1"}


@pytest.mark.parametrize("change", [lambda row: row.pop("who"), lambda row: row.pop("id"), lambda row: row.pop("data"), lambda row: row.pop("when"), lambda row: row.update(status="done")])
def test_an_open_request_that_is_not_well_formed_is_refused_as_a_toolbox_error(tmp_path, change):
    """(26 Dec 2026, a second reader) A row of the carry record with a word less came out as a KeyError,
    and one the gate refuses, in an older file, as the ValueError of the gate."""
    path = new_log(tmp_path, limit=3)
    box = box_with(path, [])
    box.call("pay", 1, key="k", at=when(0))
    fill(path, box, 1, start=1)
    kit.forge(t._chain, path, lambda d: change(d["open"][0]))
    cold = fresh("toolbox_roll_open_row")
    again = box_with(path, [], mod=cold)
    for use in (lambda: again.call("pay", 1, key="k", at=when(9)), lambda: again.story("k"), lambda: again.retry("k", at=when(9)), lambda: again.history()):
        with pytest.raises(cold.ToolboxError):
            use()


def test_a_log_rolled_over_in_the_first_form_of_the_carry_record_is_refused(tmp_path, monkeypatch):
    kit.write_form(monkeypatch, k, "old")
    path, ran = new_log(tmp_path, limit=6), []
    box = box_with(path, ran)
    fill(path, box, 4)
    kit.forge(t._chain, path, lambda d: (d.pop("keys"), d.pop("machines")))
    for use in (lambda: box.call("note", 9, key="new", at=when(60)), lambda: box.story("fill-0"), box.stuck, box.history):
        with pytest.raises(t.ToolboxError, match="carry record of the first form"):
            use()
    assert 9 not in ran


# ---- kills ----
PROGRAM = r"""
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("tb", sys.argv[1]); tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
work, repeatable = sys.argv[2], sys.argv[3] == "1"
log = os.path.join(work, "log.json")
if not os.path.exists(log):
    tb.keeper.init(log, limit=2)
def append(args):
    with open(os.path.join(work, "out.txt"), "a") as fh:
        fh.write(str(args) + "\n")
    if args == 2 and not os.path.exists(os.path.join(work, "died")):
        open(os.path.join(work, "died"), "w").close()
        os._exit(3)
    return args
box = tb.toolbox(log, {"free": {"approval": False}}, "agent:a", {"append": {"fn": append, "rule": "free", "repeatable": repeatable}})
for n in (1, 2, 3):
    if box.call("append", n, key="step-%d" % n)["status"] == "started":
        sys.exit(4)
"""


def _read(path):
    with open(path) as fh:
        return fh.read()


def test_a_restart_in_another_process_repeats_nothing_on_a_log_that_rolls_at_every_write(tmp_path):
    work = str(tmp_path)
    run = lambda: subprocess.run([sys.executable, "-B", "-c", PROGRAM, os.path.join(HERE, "__init__.py"), work, "0"]).returncode
    assert run() == 3      # killed in the middle of step 2
    assert run() == 4      # the restart: step 1 is not repeated, step 2 is left started
    assert run() == 4
    assert _read(os.path.join(work, "out.txt")).split() == ["1", "2"]
    log = os.path.join(work, "log.json")
    assert files(log) >= 3 and k.audit(log, {"free": {"approval": False}})["ok"]


def test_a_repeatable_step_killed_on_a_log_that_rolls_is_asked_again_and_the_job_ends(tmp_path):
    work = str(tmp_path)
    run = lambda: subprocess.run([sys.executable, "-B", "-c", PROGRAM, os.path.join(HERE, "__init__.py"), work, "1"]).returncode
    assert run() == 3
    assert run() == 0      # step 2 asked again and run; step 3 run
    assert run() == 0      # and nothing more
    assert _read(os.path.join(work, "out.txt")).split() == ["1", "2", "2", "3"]


# The child calls the tool `mark` under the keys call-<n>. While it makes call number `die` it
# kills itself at `moment` of the roll-over number `roll` that the call makes (a call writes three
# times: the request, the start, the outcome; with a limit of 2 each of them rolls the log over).
# The moments are those of specs/level-neg2/STORAGE.md, "A log that goes on in a new file".
KILLED = kit.DIE_AT + r"""
tb, k = brick, brick.keeper
work, first, count, die, roll, moment = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
log, now = os.path.join(work, "log.json"), [first]

def mark(args):
    with open(os.path.join(work, "out.txt"), "a") as fh:
        fh.write(str(args) + "\n")
    return args

box = tb.toolbox(log, {"free": {"approval": False}}, "agent:a", {"mark": {"fn": mark, "rule": "free"}})
die_at(k, log, moment, lambda n: now[0] == die and n == roll)
for n in range(first, first + count):
    now[0], rolled[0] = n, 0
    print("TRY", n, flush=True)
    print("END", n, box.call("mark", n, key="call-%d" % n)["status"], flush=True)
"""
FREE = {"free": {"approval": False}}


def _killed(work, first, count, die=-1, roll=-1, moment=-1):
    return subprocess.run([sys.executable, "-B", "-c", KILLED, os.path.join(HERE, "__init__.py"), work, str(first), str(count),
                           str(die), str(roll), str(moment)], capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("roll", [1, 2, 3])
@pytest.mark.parametrize("moment", range(7))
def test_a_call_killed_at_each_moment_of_each_of_its_roll_overs_never_runs_its_tool_twice(tmp_path, roll, moment):
    """roll 1: the request rolls the log over; 2: the start; 3: the outcome. Whatever the moment,
    the calls before stay done and are not run again, the killed call ran at most once, and the
    next process goes on: it finishes the call when the kill came before the start was on disk,
    and leaves it started for a person when it came after."""
    work = str(tmp_path)
    log = os.path.join(work, "log.json")
    k.init(log, limit=2)
    assert _killed(work, 0, 2).stdout.split() == ["TRY", "0", "END", "0", "done", "TRY", "1", "END", "1", "done"]
    child = _killed(work, 2, 1, die=2, roll=roll, moment=moment)
    assert child.returncode == -signal.SIGKILL and child.stdout.split() == ["TRY", "2"]
    k.clear_dead_lock(log)
    assert k.audit(log, FREE) == {"ok": True, "at": -1, "reason": ""}
    ran = _read(os.path.join(work, "out.txt")).split()
    # each write is on disk from moment 5 of its roll-over on; the tool runs between the start and the outcome
    assert ran == (["0", "1", "2"] if roll == 3 else ["0", "1"])
    started = (roll == 2 and moment >= 5) or (roll == 3 and moment < 5)  # the start is on disk and the outcome is not
    after = _killed(work, 0, 4)
    assert after.returncode == 0
    assert after.stdout.split() == ["TRY", "0", "END", "0", "done", "TRY", "1", "END", "1", "done",
                                    "TRY", "2", "END", "2", "started" if started else "done", "TRY", "3", "END", "3", "done"]
    ran = _read(os.path.join(work, "out.txt")).split()
    assert ran == (["0", "1", "3"] if roll == 2 and started else ["0", "1", "2", "3"])
    box = t.toolbox(log, FREE, "agent:a", {"mark": {"fn": lambda a: a, "rule": "free"}})
    assert [s["key"] for s in box.history()] == ["call-%d" % n for n in range(4)]  # one request per key
    assert [s["key"] for s in box.stuck()] == (["call-2"] if started else [])
    assert k.audit(log, FREE)["ok"]


def test_calls_killed_from_outside_while_the_log_rolls_over_again_and_again(tmp_path):
    import random
    import time
    work = str(tmp_path)
    log = os.path.join(work, "log.json")
    k.init(log, limit=2)
    rng, at = random.Random(20261207), 0
    for _ in range(8):
        child = subprocess.Popen([sys.executable, "-B", "-c", KILLED, os.path.join(HERE, "__init__.py"), work, str(at), "400",
                                  "-1", "-1", "-1"], stdout=subprocess.PIPE, text=True)
        first = child.stdout.readline()
        time.sleep(rng.uniform(0.0, 0.08))
        child.kill()
        out = first + child.communicate(timeout=60)[0]
        assert child.returncode == -signal.SIGKILL
        tried = [int(line.split()[1]) for line in out.splitlines() if line.startswith("TRY ")]
        k.clear_dead_lock(log)
        assert k.audit(log, FREE) == {"ok": True, "at": -1, "reason": ""}
        at = tried[-1]  # the next process begins with the call the kill cut short
    ran = _read(os.path.join(work, "out.txt")).split() if os.path.exists(os.path.join(work, "out.txt")) else []
    assert len(ran) == len(set(ran)), "a tool ran twice"
    box = t.toolbox(log, FREE, "agent:a", {"mark": {"fn": lambda a: a, "rule": "free"}})
    keys = [s["key"] for s in box.history()]
    assert len(keys) == len(set(keys)), "a key has two requests"
    done = {s["key"] for s in box.history() if s["status"] == "done"}
    assert done <= {"call-%s" % n for n in ran}  # done means the tool ran
    assert files(log) > 3


# ---- the limits of what was changed ----
def test_a_log_in_one_file_is_read_and_written_as_before(tmp_path):
    path = str(tmp_path / "log.json")
    k.init(path)
    box = box_with(path, [])
    fill(path, box, 6)
    assert files(path) == 1 and sorted(os.listdir(tmp_path)) == ["log.json"]
    with open(path) as fh:
        assert '"limit"' not in fh.read()


def test_story_by_key_and_by_id_across_files(tmp_path, form):
    path = new_log(tmp_path)
    box = box_with(path, [])
    first = box.call("note", 1, key="k", at=when(0))
    fill(path, box, 3, start=1)
    assert box.story("k") == first and box.story(first["id"][:10]) == first
    with pytest.raises(t.ToolboxError, match="no call of this toolbox has the key or id 'zz'"):
        box.story("zz")
    other = t.toolbox(path, RULES, "agent:b", {"note": {"fn": lambda a: a, "rule": "free"}})
    assert other.history() == [] and other.call("note", 1, key="k", at=when(90))["id"] != first["id"]  # a key is an asker's own


def test_asking_again_a_call_that_ended_in_an_older_file_writes_nothing(tmp_path, form):
    """What another process may leave between this one's look and its write: the call it saw
    started has ended, and the log has rolled over since. (A planted fault that took such a
    call for one left started went through every other test.)"""
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran, repeatable=True)
    done = box.call("note", 1, key="k", at=when(0))
    fill(path, box, 3, start=1)
    size = sum(len(part) for part in k.parts(path))
    assert box._ask_again(done["id"], "note", 1, "k", when(50)) == done["id"]
    assert sum(len(part) for part in k.parts(path)) == size and ran.count(1) == 1


def test_a_call_runs_nothing_on_a_log_that_does_not_check_out(tmp_path):
    """The approval of a call stands in the carry record, put there by hand. Until 25 Dec 2026 the
    toolbox believed it and ran the tool; now the whole log is checked first."""
    path, ran = new_log(tmp_path, limit=6), []
    waiting = box_with(path, ran).call("pay", 1, key="k", at=when(0))
    assert waiting["status"] == "waiting"
    fill(path, box_with(path, ran), 3, start=5)
    assert files(path) >= 2
    kit.forge(t._chain, path, lambda d: d["open"][0].update(status="allowed", approvals=["person:ana"]))
    cold = fresh("toolbox_roll_forged_approval")
    ran.clear()
    with pytest.raises((cold.ToolboxError, cold.keeper.KeeperError), match="the log does not check out, and nothing was run"):
        box_with(path, ran, mod=cold).call("pay", 1, key="k", at=when(60))
    assert ran == []
