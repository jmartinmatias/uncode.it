"""Tests for the kept machine on a keeper log that goes on in new files (SPEC.md, "A log in several files").

Until 7 Dec 2026 the kept machine read the whole history from one file and refused a rolled log.
The rules these follow are proved in Lean on a model (`kept_roll_*` in
proofs/lean/Uncode/Level5.lean); the code is tested against them here.
"""
import importlib.util
import os
import signal
import subprocess
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))


def fresh(name="kept_machine_roll_module"):
    """The kept machine as a new process has it: nothing remembered of any file."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "__init__.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


km = fresh()
k = km.keeper
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"]}}
STATES = {
    "planning": {"on": {"PROPOSE": "acting", "FINISH": "done"}},
    "acting": {"on": {
        "OK": {"target": "acting", "action": lambda c, p: c.update(fails=0)},
        "FAIL": {"target": "acting", "guard": lambda c, p: c["fails"] < 2, "action": lambda c, p: c.update(fails=c["fails"] + 1)},
        "NEXT": {"target": "planning", "action": lambda c, p: c.update(step=c["step"] + 1, last=p)},
    }},
    "done": {},
}


def when(n):
    return "2026-12-07T%02d:%02d:%02dZ" % (10 + n // 3600, n // 60 % 60, n % 60)


def machine(path, who="agent:a", name="run", mod=None):
    return (mod or km).kept_machine(path, RULES, who, name, "planning", STATES, context={"step": 0, "fails": 0}, rule="free")


def new_log(tmp_path, limit=4, name="log.json"):
    p = str(tmp_path / name)
    k.init(p, limit=limit)
    return p


def notes(path, count, start=0):
    """Other work in the same log: `count` finished requests of three records each."""
    for n in range(start, start + count):
        rid = k.request(path, RULES, "agent:b", "note-%d" % n, "free", {"n": n}, at=when(n))
        assert k.act(path, RULES, rid, lambda q: q["data"]["n"], at=when(n))["ok"]


def files(path):
    return len(k.parts(path))


def plain(events):
    return [{name: value for name, value in e.items() if name != "id"} for e in events]


# ---- where it was (kept_roll_walk_back_finds_the_last_record, kept_roll_step_is_the_step_on_the_whole_log) ----
def test_a_machine_whose_last_step_is_two_files_back_is_where_it_was_after_a_restart(tmp_path):
    path = new_log(tmp_path)
    m = machine(path)
    assert m.send("PROPOSE", at=when(0)) and m.send("FAIL", at=when(1)) and m.send("NEXT", {"note": "x"}, at=when(2))
    made = files(path)
    notes(path, 3, start=3)
    assert files(path) >= made + 2  # its last step is at least two files back
    for mod in (km, fresh("kept_machine_roll_cold")):  # this process, and one that has read nothing yet
        again = machine(path, mod=mod)
        assert again.state() == "planning" and again.context() == {"step": 1, "fails": 1, "last": {"note": "x"}}
        assert again.can("PROPOSE") and not again.can("NEXT")
    again = machine(path)
    assert again.send("PROPOSE", at=when(20)) and machine(path).state() == "acting"
    assert [e["n"] for e in again.events()] == [0, 1, 2, 3] and [e["event"] for e in again.events()] == ["PROPOSE", "FAIL", "NEXT", "PROPOSE"]
    assert k.audit(path, RULES) == {"ok": True, "at": -1, "reason": ""}


def test_a_machine_that_never_moved_is_at_its_start_on_a_rolled_log(tmp_path):
    path = new_log(tmp_path)
    notes(path, 4)
    assert files(path) >= 3
    m = machine(path)
    assert m.state() == "planning" and m.context() == {"step": 0, "fails": 0} and m.events() == []
    assert not m.send("NEXT") and m.send("PROPOSE", at=when(30)) and machine(path).state() == "acting"


def test_a_refused_event_writes_nothing_on_a_rolled_log(tmp_path):
    path = new_log(tmp_path, limit=3)
    m = machine(path)
    assert m.send("PROPOSE", at=when(0))  # three records: the file is full
    def stored():
        out = {}
        for name in os.listdir(tmp_path):
            with open(os.path.join(tmp_path, name), "rb") as fh:
                out[name] = fh.read()
        return out

    before = stored()
    assert not m.send("PROPOSE", at=when(1))
    assert stored() == before and list(before) == ["log.json"]


# ---- a key ----
def test_an_event_recorded_under_a_key_in_the_first_file_is_not_sent_again_in_the_third(tmp_path):
    path = new_log(tmp_path)
    m = machine(path)
    assert m.send("PROPOSE", key="go", at=when(0)).value == "acting"
    assert m.send("NEXT", 1, key="next", at=when(1)).value == "planning"
    notes(path, 3, start=2)
    assert files(path) >= 3
    size = sum(len(part) for part in k.parts(path))
    for mod in (km, fresh("kept_machine_roll_key")):
        again = machine(path, mod=mod).send("PROPOSE", key="go", at=when(40))
        assert again and again.value == "planning"  # Ok(the state it is in): nothing was sent
    assert sum(len(part) for part in k.parts(path)) == size and len(m.events()) == 2
    with pytest.raises(km.KeptMachineError, match="already used for a different event"):
        m.send("FINISH", key="go")


def test_send_outcome_is_sent_once_across_files(tmp_path):
    path = new_log(tmp_path)
    m = machine(path)
    m.send("PROPOSE", at=when(0))
    story = {"id": "c" * 64, "status": "done"}
    assert m.send_outcome(story, {"done": "NEXT"}, at=when(1)).value == "planning"
    notes(path, 3, start=2)
    assert m.send_outcome(story, {"done": "NEXT"}, at=when(40)).value == "planning" and len(m.events()) == 2


# ---- the same answers as on one file ----
def _a_life(path):
    m, seen = machine(path), []
    other = machine(path, name="other")
    script = ["PROPOSE", "FAIL", "NOPE", "FAIL", "FAIL", "OK", "NEXT", "PROPOSE", "NEXT", "FINISH", "PROPOSE"]
    for n, event in enumerate(script):
        r = machine(path).send(event, {"n": n}, key="e-%d" % n if n % 2 else None, at=when(n))
        seen.append((bool(r), machine(path).state(), machine(path).context()))
        if n % 3 == 0:
            seen.append(bool(other.send("PROPOSE" if other.state() == "planning" else "NEXT", at=when(n))))
    for n, event in enumerate(script):  # the keyed ones again: nothing is sent twice
        if n % 2:
            r = machine(path).send(event, {"n": n}, key="e-%d" % n, at=when(100 + n))
            seen.append((bool(r), machine(path).state()))
    return seen, plain(m.events()), plain(other.events())


@pytest.mark.parametrize("limit", [2, 3, 4, 5, 7])
def test_every_event_is_answered_on_a_rolled_log_as_on_a_log_in_one_file(tmp_path, limit):
    one = str(tmp_path / "one.json")
    k.init(one)
    rolled = new_log(tmp_path, limit=limit, name="rolled.json")
    assert _a_life(rolled) == _a_life(one)
    assert files(rolled) >= 4 and files(one) == 1 and k.audit(rolled, RULES)["ok"]


def test_only_in_reads_a_rolled_log(tmp_path):
    path = new_log(tmp_path)
    m = machine(path)
    m.send("PROPOSE", at=when(0))
    notes(path, 3, start=1)
    assert m.only_in("acting")() is None and "is in 'acting'" in m.only_in("planning")()


# ---- what a call reads ----
def _counting(monkeypatch, mod):
    read, real = [], mod.keeper._read_file

    def counting(path):
        links, limit = real(path)
        read.append((os.path.basename(path), len(links)))
        return links, limit

    monkeypatch.setattr(mod.keeper, "_read_file", counting)
    return read


def test_a_step_reads_the_newest_file_and_no_more_however_long_the_history(tmp_path, monkeypatch):
    """Counted, not timed: once this process has read the older files, a step with a key and a
    look at the state read the newest file once each and no older file."""
    seen = {}
    for name, count in (("short", 4), ("long", 40)):
        path = new_log(tmp_path, limit=6, name=name + ".json")
        m = machine(path)
        m.send("PROPOSE", key="first", at=when(0))
        notes(path, count, start=1)
        m.state()
        read = _counting(monkeypatch, km)
        m.state()
        m.send("FAIL", key="new", at=when(300))
        m.send("PROPOSE", key="first", at=when(301))  # an old key
        monkeypatch.undo()
        assert {n for n, _ in read} == {name + ".json"} and all(size <= 8 for _, size in read)  # a step is three records at once
        seen[name] = len(read)
    assert files(str(tmp_path / "short.json")) >= 3 and files(str(tmp_path / "long.json")) >= 21
    # one read for each of the three, and one more when the step is the one that rolls the log over
    assert all(3 <= count <= 4 for count in seen.values())


def test_the_first_look_and_the_first_step_of_a_new_process_read_at_most_the_older_files_the_carry_record_names(tmp_path, monkeypatch):
    """Counted from a cold start, at 20 files. The carry record names, for each machine, its last
    step and the file that step is in, and counts its steps; and under each key the finished
    requests and their files. So a new process reads the newest file, the one older file of the
    last step, and for an old key the one older file of that key. Until 7 Dec 2026 the first
    step read every older file, and so did a look at a machine that never moved."""
    path = new_log(tmp_path, limit=6)
    m = machine(path)
    assert m.send("PROPOSE", key="first", at=when(0))
    n = 0
    while files(path) < 9:
        notes(path, 1, start=n)
        n += 1
    assert m.send("FAIL", key="second", at=when(n))
    while files(path) < 20:
        n += 1
        notes(path, 1, start=n)
    carry = k.gate.carried(k.load(path, rolled=True))
    held, keys = carry["machines"]["agent:a"]["run"], carry["keys"]["agent:a"]
    whole = sum(len(part) for part in k.parts(path))
    assert files(path) == 20 and whole > 110
    assert held["steps"] == 2 and 8 <= held["file"] <= 10 and keys["first"][0][1] == 1 and keys["second"] == [[held["last"], held["file"]]]
    last, first = "log.json.%d" % held["file"], "log.json.1"

    def cold(tag, use, name="run"):
        mod = fresh("kept_machine_roll_cold_" + tag)
        read = _counting(monkeypatch, mod)
        got = use(machine(path, name=name, mod=mod))
        monkeypatch.undo()
        assert len(read) <= 4 and all(size <= 8 for _, size in read)  # so at most 32 records read, of more than 110
        return got, {name for name, _ in read}

    assert cold("look", lambda m: (m.state(), m.context())) == (("acting", {"step": 0, "fails": 1}), {"log.json", last})
    assert cold("never", lambda m: m.state(), name="never") == ("planning", {"log.json"})  # a machine that never moved
    got, read = cold("old-key", lambda m: m.send("PROPOSE", key="first", at=when(900)))
    assert got and got.value == "acting" and read == {"log.json", last, first}  # where it is, and what the key was used for
    assert len(m.events()) == 2
    got, read = cold("refused", lambda m: m.send("PROPOSE", key="new", at=when(901)))
    assert not got and read == {"log.json", last}
    got, read = cold("step", lambda m: m.send("FAIL", key="third", at=when(902)))
    assert got and read == {"log.json", last}
    assert [(e["n"], e["event"], e["key"]) for e in m.events()] == [(0, "PROPOSE", "first"), (1, "FAIL", "second"), (2, "FAIL", "third")]
    other = fresh("kept_machine_roll_cold_other")
    with pytest.raises(other.KeptMachineError, match="the key 'second' was already used for a different event"):
        machine(path, mod=other).send("OK", key="second", at=when(903))
    assert k.audit(path, RULES)["ok"]


def test_a_key_of_a_tool_call_and_of_another_machine_is_not_this_machines(tmp_path):
    """The carry record names every finished request of an asker under a key, whatever it is: a
    tool call, a step of another machine. A machine takes for its own only its own steps."""
    path = new_log(tmp_path, limit=6)
    rid = k.request(path, RULES, "agent:a", "note", "free", {"tool": "note", "args": 1, "key": "k"}, at=when(0))
    assert k.act(path, RULES, rid, lambda q: 1, at=when(0))["ok"]
    assert machine(path, name="other").send("PROPOSE", key="k", at=when(1))
    notes(path, 6, start=2)
    assert files(path) >= 3
    named = k.gate.carried(k.load(path, rolled=True))["keys"]["agent:a"]["k"]
    assert len(named) == 2
    m = machine(path, mod=fresh("kept_machine_roll_shared"))
    assert m.state() == "planning"
    assert m.send("FINISH", key="k", at=when(50)).value == "done"  # the key is new to this machine
    assert [e["n"] for e in m.events()] == [0] and machine(path, name="other").state() == "acting"


def _forge(path, change):
    """Rewrite the carry record of the newest file and seal the file again."""
    import json
    with open(path, encoding="utf-8") as fh:
        stored = json.load(fh)
    change(stored["rolled"][0]["entry"]["detail"])
    links, now = (), {}
    for link in stored["rolled"]:  # a request of this file has a new id once the carry record has changed
        detail = link["entry"]["detail"]
        if isinstance(detail, dict) and detail.get("ref") in now:
            detail["ref"] = now[detail["ref"]]
        links = km._chain.append(links, link["entry"])
        now[link["seal"]] = links[-1]["seal"]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"rolled": list(links), "head": km._chain.head(links), "limit": stored["limit"]}, fh)


def test_a_carry_record_that_names_a_wrong_last_step_stops_the_machine(tmp_path):
    """The kept machine believes the carry record, as every writer does; `audit` does not."""
    path = new_log(tmp_path, limit=6)
    m = machine(path)
    assert m.send("PROPOSE", at=when(0))
    notes(path, 6, start=1)
    note = k.requests(path, RULES)[1]["id"]
    assert files(path) >= 3
    _forge(path, lambda d: d["machines"]["agent:a"]["run"].update(last=note))
    cold = fresh("kept_machine_roll_forged")
    with pytest.raises(cold.KeptMachineError, match="does not hold the step .* the carry record names as the last of a machine"):
        machine(path, mod=cold).state()
    verdict = k.audit(path, RULES)
    assert verdict["ok"] is False and "names a last step of a machine that is not its last" in verdict["reason"]


def test_a_log_rolled_over_in_the_first_form_of_the_carry_record_is_refused(tmp_path):
    path = new_log(tmp_path, limit=6)
    m = machine(path)
    assert m.send("PROPOSE", at=when(0))
    notes(path, 4, start=1)
    _forge(path, lambda d: (d.pop("keys"), d.pop("machines")))
    for use in (m.state, lambda: m.send("FAIL", at=when(60)), m.events):
        with pytest.raises(km.KeptMachineError, match="carry record of the first form"):
            use()


# ---- kills ----
# The child sends TICK under the keys tick-<n>. While it sends number `die`, which rolls the log
# over (a limit of 3: every step is three records), it kills itself at `moment` of the roll-over.
# The moments are those of specs/level-neg2/STORAGE.md, "A log that goes on in a new file".
KILLED = r"""
import importlib.util, os, signal, sys
spec = importlib.util.spec_from_file_location("kmod", sys.argv[1]); kmod = importlib.util.module_from_spec(spec); spec.loader.exec_module(kmod)
k = kmod.keeper
log, first, count, die, moment = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
now, syncs = [first], [0]
link, replace, fsync = os.link, os.replace, os.fsync

def stop(at):
    if now[0] == die and moment == at:
        os.kill(os.getpid(), signal.SIGKILL)

def my_link(src, dst, **kw):
    if src == log:
        stop(0)
    link(src, dst, **kw)
    if src == log:
        stop(1)

def my_replace(src, dst):
    replace(src, dst)
    if dst.startswith(log + ".") and dst[len(log) + 1:].isdigit():
        stop(2)
    if dst == log:
        stop(5)

def my_fsync(fd):
    fsync(fd)
    if now[0] == die:
        syncs[0] += 1
        stop({1: 3, 2: 4, 3: 6}.get(syncs[0], -1))

counter = {"count": {"on": {"TICK": {"target": "count", "action": lambda c, p: c.update(n=c["n"] + 1)}}}}
m = kmod.kept_machine(log, {"free": {"approval": False}}, "agent:a", "counter", "count", counter, context={"n": 0}, rule="free")
k.os.link, k.os.replace, k.os.fsync = my_link, my_replace, my_fsync
for n in range(first, first + count):
    now[0] = n
    print("TRY", n, flush=True)
    m.send("TICK", key="tick-%d" % n)
    print("ACK", n, m.context()["n"], flush=True)
"""
FREE = {"free": {"approval": False}}


def _child(log, first, count, die=-1, moment=-1):
    return subprocess.Popen([sys.executable, "-B", "-c", KILLED, os.path.join(HERE, "__init__.py"), log, str(first), str(count),
                             str(die), str(moment)], stdout=subprocess.PIPE, text=True)


def _counter(log, mod=None):
    counter = {"count": {"on": {"TICK": {"target": "count", "action": lambda c, p: c.update(n=c["n"] + 1)}}}}
    return (mod or km).kept_machine(log, FREE, "agent:a", "counter", "count", counter, context={"n": 0}, rule="free")


@pytest.mark.parametrize("moment", range(7))
def test_a_step_killed_at_each_moment_of_a_roll_over_is_recorded_whole_or_not_at_all(tmp_path, moment):
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    child = _child(log, 0, 2)
    assert child.communicate(timeout=60)[0].split() == ["TRY", "0", "ACK", "0", "1", "TRY", "1", "ACK", "1", "2"]
    child = _child(log, 2, 1, die=2, moment=moment)
    out = child.communicate(timeout=60)[0]
    assert child.returncode == -signal.SIGKILL and out.split() == ["TRY", "2"]
    k.clear_dead_lock(log)
    assert k.audit(log, FREE) == {"ok": True, "at": -1, "reason": ""}
    recorded = moment >= 5  # from the rename of the new file on, the step is in the log
    m = _counter(log, fresh("kept_machine_roll_after_kill_%d" % moment))
    assert m.context() == {"n": 3 if recorded else 2} and len(m.events()) == (3 if recorded else 2)
    # the next process sends the same step again under its key: it is in the log once
    child = _child(log, 2, 2)
    assert child.communicate(timeout=60)[0].split() == ["TRY", "2", "ACK", "2", "3", "TRY", "3", "ACK", "3", "4"]
    assert [e["key"] for e in m.events()] == ["tick-%d" % n for n in range(4)] and [e["n"] for e in m.events()] == [0, 1, 2, 3]
    assert [e["context"] for e in m.events()] == [{"n": n} for n in range(1, 5)]
    assert k.audit(log, FREE)["ok"] and files(log) >= 3


def test_steps_killed_from_outside_while_the_log_rolls_over_again_and_again(tmp_path):
    import random
    import time
    log = str(tmp_path / "log.json")
    k.init(log, limit=3)
    rng, at = random.Random(20261207), 0
    for _ in range(8):
        child = _child(log, at, 400)
        first = child.stdout.readline()
        time.sleep(rng.uniform(0.0, 0.08))
        child.kill()
        out = first + child.communicate(timeout=60)[0]
        assert child.returncode == -signal.SIGKILL
        # only whole lines count: a kill can land in the middle of the child's print, and a step is
        # sent after its line is out, so a line cut short is a step that was never sent
        tried = [int(line.split()[1]) for line in out.split("\n")[:-1] if line.startswith("TRY ") and len(line.split()) == 2]
        k.clear_dead_lock(log)
        assert k.audit(log, FREE) == {"ok": True, "at": -1, "reason": ""}
        at = tried[-1]  # the next process sends again the step the kill cut short
        m = _counter(log)
        events = m.events()
        assert [e["key"] for e in events] in (["tick-%d" % n for n in range(at)], ["tick-%d" % n for n in range(at + 1)])
        assert m.context() == {"n": len(events)}  # every step counted once
    assert files(log) > 3
