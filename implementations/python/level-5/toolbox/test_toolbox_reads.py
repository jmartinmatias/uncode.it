"""How often one call of the toolbox reads a file of the log from disk, and how often it has the
gate check a file, counted (SPEC.md, "What one call reads"). Added 7 Dec 2026, evening.

Until then one call read and checked the newest file 4 to 6 times and had the gate check it 12
times, and each check hashes the whole carry record: on a log of 10 000 records a call cost
more than before the carry record held the keys. The bound now: the newest file is read once
for each locked operation of the call (ask: one; start and outcome of a run: two) and once more
only when the call has nothing in hand; an older file is read at most once. A call that runs a
tool reads every file once more, to check the whole log first (25 Dec 2026, the owner's decision).
"""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_kit_spec = importlib.util.spec_from_file_location("rolled_kit", os.path.join(HERE, "..", "..", "level-4", "keeper", "test_rolled_kit.py"))
kit = importlib.util.module_from_spec(_kit_spec)
_kit_spec.loader.exec_module(kit)
when = kit.when
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}


def fresh(name):
    """The toolbox as a new process has it: nothing remembered of any file."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


t = fresh("toolbox_reads_module")
k = t.keeper


def box_with(path, ran, mod=None, fails=()):
    def note(args):
        ran.append(args)
        if args in fails:
            raise RuntimeError("no")
        return {"did": args}

    return (mod or t).toolbox(path, RULES, "agent:a", {"note": {"fn": note, "rule": "free", "repeatable": True},
                                                       "pay": {"fn": note, "rule": "money"}})


def new_log(tmp_path, limit=6, name="log.json"):
    p = str(tmp_path / name)
    k.init(p, limit=limit)
    return p


def older(read):
    return [name for name in read if name != "log.json"]


def checked_first(read):
    """The reads of the check of the whole log that comes before a tool runs: the newest file and
    then every older one, down to the first; none while the log is in one file."""
    if "log.json.1" not in read:
        return []
    end = read.index("log.json.1") + 1
    start = next(i for i in range(end - 1, -1, -1) if read[i] == "log.json")
    assert read[start:end] == ["log.json"] + ["log.json.%d" % n for n in range(end - start - 1, 0, -1)], read
    return read[start:end]


def test_a_call_with_a_new_key_reads_the_newest_file_three_times_wherever_the_log_stands(tmp_path, monkeypatch):
    """One read for each locked operation: the ask, the start, the outcome. At every position in
    a file, also where one of the three rolls the log over. Six reads before, seven for a
    repeatable tool. And every file once, when there are several: the check of the whole log."""
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    for n in range(14):  # 14 calls of 3 records on files of 6: every position, several roll-overs
        read, _ = kit.counted(monkeypatch, t.keeper)
        story = box.call("note", n, key="key-%d" % n, at=when(n))
        monkeypatch.undo()
        assert story["status"] == "done" and story["result"] == {"did": n}
        checked = checked_first(read)
        assert read.count("log.json") - checked.count("log.json") == 3, (n, read)
        # the file before, once, when the call started in it and ended in the next
        assert len(older(read)) - len(older(checked)) <= 1, (n, read)
    assert len(k.parts(path)) > 5 and k.audit(path, RULES)["ok"] and ran == list(range(14))


def test_a_call_with_an_old_key_reads_the_newest_file_once_and_the_file_it_ended_in_once(tmp_path, monkeypatch):
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    first = box.call("note", "first", key="first", at=when(0))
    for n in range(1, 11):
        box.call("note", n, key="key-%d" % n, at=when(n))
    # (a newest file that is full is another matter: there every locked operation first works
    # out the carry record of the file that would go on from it, which costs three checks more)
    assert len(k.load(path, rolled=True)) < 6
    ended = k.gate.carried(k.load(path, rolled=True))["keys"]["agent:a"]["first"][0][1]
    cold = fresh("toolbox_reads_cold")
    again = box_with(path, ran, mod=cold)
    for turn in range(2):  # the first call of a new process, and the same call once more
        read, checks = kit.counted(monkeypatch, cold.keeper)
        assert again.call("note", "first", key="first", at=when(50)) == first
        monkeypatch.undo()
        assert sorted(read) == ["log.json", "log.json.%d" % ended], (turn, read)  # five reads before
        assert len(checks) == 2, checks  # each of the two files checked by the gate once (five checks before)
    assert ran.count("first") == 1


def test_a_new_process_that_calls_with_the_last_key_reads_no_file_twice_wherever_the_log_stands(tmp_path, monkeypatch):
    """Also where the newest file is full: the keeper then hands the toolbox the file that would
    go on from it, and the toolbox read the full file a second time, at the name of the log, for
    what the call was asked with. Now it takes the file the keeper has just read."""
    path, ran = new_log(tmp_path), []
    box = box_with(path, ran)
    full = 0
    for n in range(14):
        told = box.call("note", n, key="key-%d" % n, at=when(n))
        full += len(k.load(path, rolled=True)) == 6
        for key in ("key-%d" % n, "key-%d" % max(n - 2, 0)):
            cold = fresh("toolbox_reads_cold_%d_%s" % (n, key))
            read, _ = kit.counted(monkeypatch, cold.keeper)
            story = box_with(path, ran, mod=cold).call("note", int(key[4:]), key=key, at=when(90))
            monkeypatch.undo()
            assert story["status"] == "done" and (key != "key-%d" % n or story == told)
            assert read.count("log.json") == 1 and len(read) == len(set(read)) and len(read) <= 3, (n, key, read)  # a call begun in one file and ended in the next: both
    assert full >= 2 and ran == list(range(14))


def test_a_call_that_waits_reads_the_newest_file_once(tmp_path, monkeypatch):
    path = new_log(tmp_path, limit=50)
    box = box_with(path, [])
    for n in range(5):
        box.call("note", n, key="key-%d" % n, at=when(n))
    read, checks = kit.counted(monkeypatch, t.keeper)
    story = box.call("pay", 5, key="p", at=when(9))
    again = box.call("pay", 5, key="p", at=when(10))
    monkeypatch.undo()
    assert story == again and story["status"] == "waiting"
    assert read == ["log.json", "log.json"]  # one read for each of the two calls
    # the first call: the file as found, the same again as the gate adds the request, and the file
    # with the request in it; the second call: the file once
    assert len(checks) == 4, checks


def test_the_gate_checks_the_file_seven_times_for_a_call_that_asks_starts_and_ends(tmp_path, monkeypatch):
    """Twelve before, then nine while the gate checked the log twice for a start and an outcome
    (changed 7 Dec 2026 with the gate). What is left is the gate's own: each of its calls checks
    the log it is handed, and the toolbox cannot do that for them."""
    path = str(tmp_path / "one.json")
    k.init(path)
    box = box_with(path, [])
    box.call("note", 0, key="a", at=when(0))
    read, checks = kit.counted(monkeypatch, t.keeper)
    assert box.call("note", 1, key="b", at=when(1))["status"] == "done"
    new = (list(read), len(checks))
    del read[:], checks[:]
    assert box.call("note", 0, key="a", at=when(2))["status"] == "done"
    monkeypatch.undo()
    assert new == (["one.json"] * 3, 7)
    assert (read, len(checks)) == (["one.json"], 1)


def test_story_stuck_and_run_allowed_read_no_file_twice_without_a_write_between(tmp_path, monkeypatch):
    path, ran = new_log(tmp_path, limit=50), []
    box = box_with(path, ran)
    ids = [box.call("pay", n, key="p%d" % n, at=when(n))["id"] for n in range(3)]
    box.call("note", 9, key="n", at=when(5))
    read, _ = kit.counted(monkeypatch, t.keeper)
    assert box.story("p0")["status"] == "waiting" and box.story("n")["status"] == "done"
    assert read == ["log.json"] * 2  # one read for each
    del read[:]
    assert box.stuck() == []
    assert read == ["log.json"]
    for rid in ids:
        k.answer(path, RULES, "approve", rid, "person:ana", at=when(6))
    del read[:]
    stories = box.run_allowed(limit=1, at=when(7))
    monkeypatch.undo()
    assert [s["status"] for s in stories] == ["done"] * 3 and sorted(ran) == [0, 1, 2, 9]
    # one look for what is allowed, two locked operations for each of the three, one read for
    # the three stories (13 reads before: the look, three for each, one for each story)
    assert read == ["log.json"] * 8


def test_ask_run_and_retry_each_read_once_for_each_locked_operation(tmp_path, monkeypatch):
    path, ran = new_log(tmp_path, limit=50), []
    box = box_with(path, ran, fails=("bad",))
    read, _ = kit.counted(monkeypatch, t.keeper)
    rid = box.ask("note", 1, key="a", at=when(0))
    assert read == ["log.json"]
    del read[:]
    assert box.run(rid, at=when(1)) == {"ok": True, "result": {"did": 1}}
    assert read == ["log.json"] * 3  # the look that finds the request, the start, the outcome
    assert box.call("note", "bad", key="b", at=when(2))["status"] == "failed"
    del read[:]
    assert box.retry("b", at=when(3))["status"] == "allowed"
    monkeypatch.undo()
    assert read == ["log.json"] * 2  # the look before the lock, and the locked operation


def test_a_call_whose_run_another_process_took_tells_the_story_from_the_file_as_it_is_now(tmp_path):
    """What a call has in hand is dropped when its run is refused: the story must not be told
    from the file as it was before the other process wrote."""
    path, ran = new_log(tmp_path, limit=50), []

    def gone():  # stands for another process that ran the call between this one's look and its start
        other = fresh("toolbox_reads_other")
        box_with(path, ran, mod=other).call("note", 7, key="k", at=when(1))
        return None

    def note(args):
        ran.append(("mine", args))
        return {"did": args}

    box = t.toolbox(path, RULES, "agent:a", {"note": {"fn": note, "rule": "free", "only_if": gone}})
    story = box.call("note", 7, key="k", at=when(0))
    assert story["status"] == "done" and story["ended_at"] == when(1) and ran == [7]


def test_a_tool_that_writes_to_the_log_itself_is_seen_by_the_story_of_its_call(tmp_path):
    path = new_log(tmp_path, limit=50)
    box = None

    def outer(args):
        return box.call("inner", args, key="inner", at=when(1))["status"]

    box = t.toolbox(path, RULES, "agent:a", {"outer": {"fn": outer, "rule": "free"}, "inner": {"fn": lambda a: a, "rule": "free"}})
    story = box.call("outer", 3, key="outer", at=when(0))
    assert story["status"] == "done" and story["result"] == "done"
    assert [s["key"] for s in box.history()] == ["outer", "inner"] and k.audit(path, RULES)["ok"]
