"""Tests for the `toolbox` level 5 brick."""
import importlib.util
import os
import subprocess
import sys
import threading
import time

import pytest



def _read(path):
    """The text of a file, closed at once (until 29 Nov 2026 the tests left it to the collector)."""
    with open(path) as fh:
        return fh.read()


def _write(path, text):
    """Write a file and close it at once."""
    with open(path, "w") as fh:
        fh.write(text)

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("toolbox_module", os.path.join(HERE, "__init__.py"))
t = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(t)
k = t.keeper

# RFC 8032 test key 1: a published test key, not a secret.
SK, PK = "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60", "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
RULES = {"free": {"approval": False}, "money": {"approval": True, "approvers": ["person:ana"], "keys": {"person:ana": PK}}}


@pytest.fixture
def path(tmp_path):
    p = str(tmp_path / "log.json")
    k.init(p)
    return p


def box_with(path, ran, who="agent:a", fail_times=0, **extra):
    def note(args):
        ran.append(args)
        if len([a for a in ran if a == args]) <= fail_times:
            raise RuntimeError("not yet")
        return {"did": args}

    tools = {"note": {"fn": note, "rule": "free", **extra}, "pay": {"fn": note, "rule": "money"}}
    return t.toolbox(path, RULES, who, tools)


# ---- one request per key (toolbox_ask_twice_is_once, toolbox_keys_are_never_asked_twice) ----
def test_rule_asking_twice_with_one_key_is_one_request(path):
    box = box_with(path, [])
    first = box.ask("note", {"n": 1}, key="a")
    size = len(k.load(path))
    assert box.ask("note", {"n": 1}, key="a") == first and len(k.load(path)) == size
    other = box.ask("note", {"n": 2}, key="b")
    assert other != first and [s["key"] for s in box.history()] == ["a", "b"]
    assert box.ask("note", {"n": 1}) != box.ask("note", {"n": 1})  # without a key every ask is new


def test_a_call_made_again_with_a_tuple_in_its_args_is_the_same_call(path):
    # 24 Dec 2026: the log gives a tuple back as a list, and the two were compared with ==. The same
    # call made again under its key was refused as "already used for a different call".
    ran = []
    box = box_with(path, ran)
    first = box.call("note", {"size": (3, 4)}, key="a")
    size = len(k.load(path))
    for again in ({"size": (3, 4)}, {"size": [3, 4]}):
        assert box.call("note", again, key="a")["id"] == first["id"] and len(k.load(path)) == size
    assert len(ran) == 1
    # and True is not 1, as in the seals and in the other languages
    box.ask("note", {"n": 1}, key="b")
    with pytest.raises(t.ToolboxError, match="already used for a different call"):
        box.ask("note", {"n": True}, key="b")


def test_a_key_used_for_a_different_call_is_refused(path):
    box = box_with(path, [])
    box.ask("note", {"n": 1}, key="a")
    for tool, args in (("note", {"n": 2}), ("pay", {"n": 1})):
        with pytest.raises(t.ToolboxError, match="different call"):
            box.ask(tool, args, key="a")
    assert len(box.history()) == 1


def test_two_askers_may_use_the_same_key(path):
    a, b = box_with(path, [], "agent:a"), box_with(path, [], "agent:b")
    assert a.ask("note", 1, key="k") != b.ask("note", 1, key="k")
    assert len(a.history()) == 1 and len(b.history()) == 1


# ---- call: at most once, however often it is repeated (toolbox_call_again_runs_nothing_more) ----
def test_rule_a_call_repeated_runs_the_tool_once(path):
    ran = []
    box = box_with(path, ran)
    first = box.call("note", {"n": 1}, key="a")
    again = [box.call("note", {"n": 1}, key="a") for _ in range(3)]
    assert first["status"] == "done" and first["result"] == {"did": {"n": 1}}
    assert all(s == first for s in again) and ran == [{"n": 1}]


def test_rule_a_tool_that_is_not_allowed_never_runs(path):
    # toolbox_not_allowed_never_runs: waiting and denied calls do not run, however often called
    ran = []
    box = box_with(path, ran)
    waiting = box.call("pay", {"to": "bob"}, key="p1")
    assert waiting["status"] == "waiting" and ran == []
    assert box.call("pay", {"to": "bob"}, key="p1")["status"] == "waiting" and ran == []
    k.answer(path, RULES, "deny", waiting["id"], "person:ana", SK)
    denied = box.call("pay", {"to": "bob"}, key="p1")
    assert denied["status"] == "denied" and denied["denied_by"] == "person:ana" and ran == []
    with pytest.raises(t.ToolboxError, match="not allowed"):
        box.run(waiting["id"])
    assert ran == []


def test_an_approved_call_runs_on_the_next_call(path):
    ran = []
    box = box_with(path, ran)
    rid = box.call("pay", {"to": "bob"}, key="p1")["id"]
    k.answer(path, RULES, "approve", rid, "person:ana", SK)
    done = box.call("pay", {"to": "bob"}, key="p1")
    assert done["status"] == "done" and done["approved_by"] == ["person:ana"] and ran == [{"to": "bob"}]


def test_the_tools_tries_come_from_the_keeper(path):
    ran = []
    box = box_with(path, ran, fail_times=2, attempts=3)
    story = box.call("note", "flaky", key="f")
    assert story["status"] == "done" and len(ran) == 3
    ran2 = []
    box2 = box_with(path, ran2, who="agent:b", fail_times=9, attempts=2)
    failed = box2.call("note", "broken", key="g")
    assert failed["status"] == "failed" and failed["reason"] == "not yet (after 2 attempts)" and len(ran2) == 2
    assert box2.call("note", "broken", key="g") == failed and len(ran2) == 2


# ---- a restart (toolbox_only_a_death_leaves_it_started) ----
def test_a_call_left_started_is_reported_and_not_run_again(path):
    ran = []

    def dies(args):
        ran.append(args)
        raise KeyboardInterrupt  # the process is stopped while the tool runs

    box = t.toolbox(path, RULES, "agent:a", {"pay": {"fn": dies, "rule": "free"}})
    with pytest.raises(KeyboardInterrupt):
        box.call("pay", 7, key="p")
    after = t.toolbox(path, RULES, "agent:a", {"pay": {"fn": dies, "rule": "free"}})  # the restart
    story = after.call("pay", 7, key="p")
    assert story["status"] == "started" and ran == [7] and after.stuck() == [story]
    k.resolve(path, RULES, story["id"], "person:ana", done="the money left")
    resolved = after.call("pay", 7, key="p")
    assert resolved["status"] == "done" and resolved["resolved_by"] == "person:ana" and ran == [7] and after.stuck() == []


def test_a_restart_in_another_process_repeats_nothing(tmp_path):
    work = str(tmp_path)
    program = """
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("tb", sys.argv[1]); tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
work = sys.argv[2]
log = os.path.join(work, "log.json")
if not os.path.exists(log):
    tb.keeper.init(log)
def append(args):
    with open(os.path.join(work, "out.txt"), "a") as fh:
        fh.write(str(args) + "\\n")
    if args == 2 and not os.path.exists(os.path.join(work, "died")):
        open(os.path.join(work, "died"), "w").close()
        os._exit(3)
    return args
box = tb.toolbox(log, {"free": {"approval": False}}, "agent:a", {"append": {"fn": append, "rule": "free"}})
for n in (1, 2, 3):
    if box.call("append", n, key="step-%d" % n)["status"] == "started":
        sys.exit(4)
"""
    run = lambda: subprocess.run([sys.executable, "-B", "-c", program, os.path.join(HERE, "__init__.py"), work]).returncode
    assert run() == 3      # killed in the middle of step 2
    assert run() == 4      # the restart: step 1 is not repeated, step 2 is left started
    assert _read(os.path.join(work, "out.txt")).split() == ["1", "2"]


# ---- run_allowed (toolbox_never_more_than_the_limit_at_once) ----
def test_rule_run_allowed_runs_everything_allowed_and_never_more_than_the_limit(path):
    now, peak, lock = [0], [0], threading.Lock()

    def slow(args):
        with lock:
            now[0] += 1
            peak[0] = max(peak[0], now[0])
        time.sleep(0.3)  # longer than the keeper's wait for the lock, so two calls do overlap
        with lock:
            now[0] -= 1
        return args

    box = t.toolbox(path, RULES, "agent:a", {"slow": {"fn": slow, "rule": "free"}, "pay": {"fn": slow, "rule": "money"}})
    ids = [box.ask("slow", n, key="s%d" % n) for n in range(5)]
    waiting = box.ask("pay", 1, key="p")
    stories = box.run_allowed(limit=2)
    assert [s["id"] for s in stories] == ids and all(s["status"] == "done" for s in stories)
    assert 1 <= peak[0] <= 2 and box._status(waiting) == "waiting"
    assert peak[0] == 2  # and the limit is used, not only kept
    assert box.run_allowed(limit=2) == []  # nothing is left to run, and nothing runs twice


# ---- history ----
def test_history_tells_the_whole_story(path):
    box = box_with(path, [], fail_times=9)
    box.call("note", "x", key="fails")
    rid = box.call("pay", 5, key="money")["id"]
    k.answer(path, RULES, "approve", rid, "person:ana", SK)
    box2 = box_with(path, [])
    box2.call("pay", 5, key="money")
    by_key = {s["key"]: s for s in box2.history()}
    assert by_key["fails"]["status"] == "failed" and by_key["fails"]["reason"] == "not yet"
    assert by_key["fails"]["started_at"] and by_key["fails"]["ended_at"]
    money = by_key["money"]
    assert money["status"] == "done" and money["approved_by"] == ["person:ana"] and money["result"] == {"did": 5}
    assert money["rule"] == "money"  # added 25 Nov 2026, at the owner's word: a story says which rule its call falls under
    assert set(money) == {"id", "who", "key", "tool", "rule", "args", "status", "asked_at", "approved_by", "denied_by", "started_at",
                          "ended_at", "result", "reason", "resolved_by"}
    assert k.audit(path, RULES)["ok"]


def test_history_holds_only_this_toolboxs_calls(path):
    a, b = box_with(path, [], "agent:a"), box_with(path, [], "agent:b")
    a.call("note", 1, key="x")
    b.call("note", 2, key="x")
    k.request(path, RULES, "agent:a", "something else", "free", {"not": "a tool call"})
    assert [s["args"] for s in a.history()] == [1] and [s["args"] for s in b.history()] == [2]
    foreign = k.requests(path, RULES)[-1]["id"]
    with pytest.raises(t.ToolboxError, match="not one of this toolbox"):
        a.run(foreign)


# ---- refusals ----
def test_what_a_toolbox_refuses(path, tmp_path):
    with pytest.raises(t.ToolboxError, match="needs a function"):
        t.toolbox(path, RULES, "agent:a", {"x": {"rule": "free"}})
    with pytest.raises(t.ToolboxError, match="rules do not have"):
        t.toolbox(path, RULES, "agent:a", {"x": {"fn": print, "rule": "nope"}})
    with pytest.raises(t.ToolboxError, match="asker"):
        t.toolbox(path, RULES, "", {})
    box = box_with(path, [])
    with pytest.raises(t.ToolboxError, match="no tool"):
        box.ask("fly")
    with pytest.raises(t.ToolboxError, match="key"):
        box.ask("note", 1, key="")
    with pytest.raises(t.ToolboxError, match="cannot read a log"):
        box_with(str(tmp_path / "missing.json"), []).ask("note", 1)
    with pytest.raises(t.ToolboxError, match="plain data|canonical"):
        box.ask("note", {1, 2})


def test_two_toolboxes_at_once_lose_nothing(path):
    ran = []
    boxes = [box_with(path, ran, "agent:%d" % n) for n in range(4)]
    threads = [threading.Thread(target=lambda b=b: [b.call("note", i, key="k%d" % i) for i in range(5)]) for b in boxes]
    [th.start() for th in threads]
    [th.join() for th in threads]
    assert len(ran) == 20 and all(len(b.history()) == 5 and all(s["status"] == "done" for s in b.history()) for b in boxes)
    assert k.audit(path, RULES)["ok"]


def test_a_reader_without_the_tools_reads_everyones_story(path):
    a, b = box_with(path, [], "agent:a"), box_with(path, [], "agent:b")
    a.call("note", 1, key="x")
    b.call("pay", 2, key="y")
    k.request(path, RULES, "agent:a", "something else", "free", {"not": "a tool call"})
    everyone = t.history(path, RULES)
    assert [(c["who"], c["tool"], c["status"]) for c in everyone] == [("agent:a", "note", "done"), ("agent:b", "pay", "waiting")]
    assert t.history(path, RULES, "agent:b") == [everyone[1]] and b.history() == [everyone[1]]


# ---- the log is the same in every language ----
FIXTURE = os.path.join(HERE, "..", "..", "..", "..", "specs", "level-5", "toolbox")
T = ["2026-11-25T10:00:0%dZ" % i for i in range(10)]


def test_shared_head_the_same_steps_give_the_same_log_in_every_language(path):
    import json
    with open(os.path.join(FIXTURE, "fixture-rules.json")) as fh:
        rules = json.load(fh)
    box = t.toolbox(path, rules, "agent:a", {"note": {"fn": lambda a: {"did": a}, "rule": "free"},
                                             "pay": {"fn": lambda a: {"did": a}, "rule": "money"}})
    assert box.call("note", {"n": 1}, "a", T[0])["status"] == "done"
    rid = box.ask("pay", {"to": "bob"}, "p1", T[1])
    k.answer(path, rules, "approve", rid, "person:ana", SK, at=T[2])
    assert box.call("pay", {"to": "bob"}, "p1", T[3])["status"] == "done"
    head = k._chain.head(k.load(path))
    assert head == _read(os.path.join(FIXTURE, "fixture-head.txt")).strip()


def test_an_unknown_tool_option_is_refused(path):
    """Until 25 Nov 2026 it was dropped: "wait" for "wait_ms" gave three tries with no wait between them."""
    with pytest.raises(t.ToolboxError, match="unknown option 'wait'.*wait_ms"):
        t.toolbox(path, RULES, "agent:a", {"note": {"fn": lambda a: a, "rule": "free", "attempts": 3, "wait": 200}})
    assert t.toolbox(path, RULES, "agent:a", {"note": {"fn": lambda a: a, "rule": "free", "attempts": 3, "wait_ms": 1}})


# ---- a tool declared repeatable (toolbox_again_*) ----
def _leave_started(path, box, tool, args, key):
    rid = box.ask(tool, args, key=key)
    k.update(path, lambda log: k.gate.start(RULES, log, rid, k.now(log)))  # what a death during the tool leaves
    return rid


def test_rule_a_repeatable_call_left_started_is_asked_again_and_runs(path):
    ran = []
    box = box_with(path, ran, repeatable=True)
    old = _leave_started(path, box, "note", {"n": 7}, "k")
    story = box.call("note", {"n": 7}, key="k")
    assert story["status"] == "done" and story["id"] != old and ran == [{"n": 7}]
    stories = box.history()
    assert [(s["key"], s["status"]) for s in stories] == [("k", "failed"), ("k", "done")]
    assert stories[0]["reason"] == t.LEFT_STARTED and box.stuck() == []
    size = len(k.load(path))
    assert box.call("note", {"n": 7}, key="k")["id"] == story["id"] and ran == [{"n": 7}] and len(k.load(path)) == size
    assert k.audit(path, RULES)["ok"]


def test_rule_only_a_call_left_started_is_asked_again(path):
    """Done, failed, denied and waiting calls of a repeatable tool stay as they are."""
    ran = []
    box = t.toolbox(path, RULES, "agent:a", {
        "note": {"fn": lambda a: ran.append(a) or {"did": a}, "rule": "free", "repeatable": True},
        "bad": {"fn": lambda a: 1 / 0, "rule": "free", "repeatable": True},
        "pay": {"fn": lambda a: ran.append(a), "rule": "money", "repeatable": True}})
    done = box.call("note", 1, key="d")
    failed = box.call("bad", 1, key="f")
    waiting = box.call("pay", 1, key="w")
    denied_id = box.ask("pay", 2, key="x")
    k.answer(path, RULES, "deny", denied_id, "person:ana", SK)
    size = len(k.load(path))
    again = [box.call("note", 1, key="d"), box.call("bad", 1, key="f"), box.call("pay", 1, key="w"), box.call("pay", 2, key="x")]
    assert [s["id"] for s in again] == [done["id"], failed["id"], waiting["id"], denied_id]
    assert [s["status"] for s in again] == ["done", "failed", "waiting", "denied"]
    assert len(k.load(path)) == size and ran == [1]


def test_rule_at_most_one_request_of_a_key_is_open_and_it_is_the_newest(path):
    ran = []
    box = box_with(path, ran, repeatable=True)
    for deaths in range(1, 5):  # four deaths in a row, each found by the next start
        rid = box.ask("note", 1, key="k")
        k.update(path, lambda log: k.gate.start(RULES, log, rid, k.now(log)))
        box._ask_again(rid, "note", 1, "k", None)
        assert [s["status"] for s in box.history()] == ["failed"] * deaths + ["allowed"]
    assert box.call("note", 1, key="k")["status"] == "done" and ran == [1]
    assert [s["status"] for s in box.history()] == ["failed"] * 4 + ["done"]


def test_a_tool_not_declared_repeatable_still_needs_a_person(path):
    ran = []
    box = box_with(path, ran)
    old = _leave_started(path, box, "note", 1, "k")
    story = box.call("note", 1, key="k")
    assert story["id"] == old and story["status"] == "started" and ran == [] and box.stuck() == [story]


def test_a_repeatable_tool_under_an_approval_rule_needs_a_new_approval(path):
    ran = []
    box = t.toolbox(path, RULES, "agent:a", {"pay": {"fn": lambda a: ran.append(a), "rule": "money", "repeatable": True}})
    rid = box.ask("pay", 9, key="p")
    k.answer(path, RULES, "approve", rid, "person:ana", SK)
    k.update(path, lambda log: k.gate.start(RULES, log, rid, k.now(log)))
    story = box.call("pay", 9, key="p")
    assert story["status"] == "waiting" and story["id"] != rid and ran == [] and story["approved_by"] == []


def test_two_callers_finding_one_call_left_started_ask_again_once(path):
    ran, lock = [], threading.Lock()

    def note(args):
        with lock:
            ran.append(args)
        time.sleep(0.05)
        return {"did": args}

    boxes = [t.toolbox(path, RULES, "agent:a", {"note": {"fn": note, "rule": "free", "repeatable": True}}) for _ in range(4)]
    _leave_started(path, boxes[0], "note", 1, "k")
    threads = [threading.Thread(target=lambda b=b: b.call("note", 1, key="k")) for b in boxes]
    [th.start() for th in threads]
    [th.join() for th in threads]
    assert [s["status"] for s in boxes[0].history()] == ["failed", "done"] and ran == [1]


def test_a_restart_in_another_process_finishes_a_repeatable_step_by_itself(tmp_path):
    """The case the third outside user met: a kill inside a harmless step ended the whole job until a person looked."""
    work = str(tmp_path)
    program = """
import importlib.util, os, sys
spec = importlib.util.spec_from_file_location("tb", sys.argv[1]); tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
work = sys.argv[2]
log = os.path.join(work, "log.json")
tb.keeper.open_log(log)
def append(args):
    if args == 2 and not os.path.exists(os.path.join(work, "died")):
        open(os.path.join(work, "died"), "w").close()
        os._exit(3)
    with open(os.path.join(work, "out.txt"), "a") as fh:
        fh.write(str(args) + "\\n")
    return args
box = tb.toolbox(log, {"free": {"approval": False}}, "agent:a", {"append": {"fn": append, "rule": "free", "repeatable": True}})
for n in (1, 2, 3):
    if box.call("append", n, key="step-%d" % n)["status"] != "done":
        sys.exit(4)
"""
    run = lambda: subprocess.run([sys.executable, "-B", "-c", program, os.path.join(HERE, "__init__.py"), work]).returncode
    assert run() == 3      # killed in the middle of step 2
    assert run() == 0      # the restart: step 1 is not repeated, step 2 is asked again and runs, step 3 follows
    assert _read(os.path.join(work, "out.txt")).split() == ["1", "2", "3"]
    log = os.path.join(work, "log.json")
    assert [(s["key"], s["status"]) for s in t.history(log, {"free": {"approval": False}})] == [
        ("step-1", "done"), ("step-2", "failed"), ("step-2", "done"), ("step-3", "done")]
    assert run() == 0 and _read(os.path.join(work, "out.txt")).split() == ["1", "2", "3"]  # a third run changes nothing


def test_shared_head_asking_again_gives_the_same_log_in_every_language(path):
    import json
    with open(os.path.join(FIXTURE, "fixture-rules.json")) as fh:
        rules = json.load(fh)
    box = t.toolbox(path, rules, "agent:a", {"note": {"fn": lambda a: {"did": a}, "rule": "free", "repeatable": True}})
    rid = box.ask("note", {"n": 1}, "a", T[0])
    k.update(path, lambda log: k.gate.start(rules, log, rid, T[1]))  # the death
    assert box.call("note", {"n": 1}, "a", T[2])["status"] == "done"
    head = k._chain.head(k.load(path))
    fixture = os.path.join(FIXTURE, "fixture-head-again.txt")
    if not os.path.exists(fixture) and os.environ.get("UNCODE_WRITE_FIXTURE"):
        _write(fixture, head + "\n")
    assert head == _read(fixture).strip()


def test_story_gives_one_call_by_key_or_id_and_asks_nothing(path):
    ran = []
    box = box_with(path, ran)
    rid = box.ask("pay", 5, key="p")
    other = box.ask("note", 1)
    size = len(k.load(path))
    assert box.story("p")["id"] == rid and box.story("p")["status"] == "waiting"
    assert box.story(other[:12])["id"] == other
    for missing in ("nothing", ""):
        with pytest.raises(t.ToolboxError, match="no call"):
            box.story(missing)
    assert len(k.load(path)) == size and ran == []
    again = box_with(path, ran, repeatable=True)  # after asking again, the key names the newest request
    first = again.ask("note", 2, key="k")
    k.update(path, lambda log: k.gate.start(RULES, log, first, k.now(log)))
    done = again.call("note", 2, key="k")
    assert again.story("k")["id"] == done["id"] != first and again.story(first)["status"] == "failed"


# ---- a tool that may be used only now and then (toolbox_refused_now_*) ----
def test_rule_a_tool_refused_now_runs_nothing_and_asking_is_not_its_business(path):
    ran, stage = [], {"now": "preparing"}
    only_publishing = lambda: None if stage["now"] == "publishing" else "the release is in %s, not publishing" % stage["now"]
    box = t.toolbox(path, RULES, "agent:a", {
        "publish": {"fn": lambda a: ran.append(a) or "out", "rule": "money", "only_if": only_publishing},
        "note": {"fn": lambda a: ran.append(a) or "ok", "rule": "free", "only_if": lambda: False}})
    # asking early is allowed: that is how an approval is collected before the tool's stage
    rid = box.ask("publish", 1, key="p")
    assert box.call("publish", 1, key="p")["status"] == "waiting" and ran == []
    k.answer(path, RULES, "approve", rid, "person:ana", SK)
    size = len(k.load(path))
    with pytest.raises(t.ToolboxError, match="'publish' is refused now: the release is in preparing, not publishing"):
        box.call("publish", 1, key="p")
    with pytest.raises(t.ToolboxError, match="'note' is refused now: its only_if says no"):
        box.call("note", 1, key="n")
    assert ran == [] and len(k.load(path)) == size + 1  # only the note's request was written; nothing was started
    assert [(s["tool"], s["status"]) for s in box.history()] == [("publish", "allowed"), ("note", "allowed")]


def test_rule_refused_at_the_run_leaves_the_request_allowed_and_its_approval_unused(path):
    """What the third outside user met: an approved publish called in the wrong stage was recorded as failed, for good."""
    ran, stage = [], {"now": "publishing"}
    box = t.toolbox(path, RULES, "agent:a", {"publish": {
        "fn": lambda a: ran.append(a) or "out", "rule": "money", "only_if": lambda: stage["now"] == "publishing"}})
    rid = box.ask("publish", 1, key="p")
    k.answer(path, RULES, "approve", rid, "person:ana", SK)
    stage["now"] = "preparing"  # the workflow moved away before the run
    size = len(k.load(path))
    for use in (lambda: box.call("publish", 1, key="p"), lambda: box.run(rid)):
        with pytest.raises(t.ToolboxError, match="is refused now"):
            use()
    assert box.run_allowed() == [box.story("p")]  # skipped, not failed
    story = box.story("p")
    assert story["status"] == "allowed" and story["approved_by"] == ["person:ana"] and ran == [] and len(k.load(path)) == size
    stage["now"] = "publishing"
    assert box.call("publish", 1, key="p")["status"] == "done" and ran == [1]
    stage["now"] = "announcing"  # a finished call is only read: its story is given in any stage
    assert box.call("publish", 1, key="p")["status"] == "done" and ran == [1]


def test_only_if_must_be_a_function_and_a_repeatable_call_is_not_asked_again_when_refused(path):
    with pytest.raises(t.ToolboxError, match="only_if is a function"):
        t.toolbox(path, RULES, "agent:a", {"note": {"fn": lambda a: a, "rule": "free", "only_if": "publishing"}})
    ran, ok = [], {"now": True}
    box = t.toolbox(path, RULES, "agent:a", {"note": {"fn": lambda a: ran.append(a), "rule": "free", "repeatable": True, "only_if": lambda: ok["now"]}})
    rid = box.ask("note", 1, key="k")
    k.update(path, lambda log: k.gate.start(RULES, log, rid, k.now(log)))
    ok["now"], size = False, len(k.load(path))
    with pytest.raises(t.ToolboxError, match="is refused now"):
        box.call("note", 1, key="k")
    assert len(k.load(path)) == size and box.story("k")["status"] == "started" and ran == []


def test_a_call_another_live_program_is_running_is_busy_not_stuck(path):
    """Until 29 Nov 2026 stuck() listed every started call, also one another live program was running
    right now, and two programs on one log raised false "a person has to look" alarms (found by the
    fourth outside user). A repeatable call of another live program was also asked again under it."""
    import signal
    program = """
import importlib.util, sys, time
spec = importlib.util.spec_from_file_location("tb", sys.argv[1]); tb = importlib.util.module_from_spec(spec); spec.loader.exec_module(tb)
box = tb.toolbox(sys.argv[2], {"free": {"approval": False}}, "agent:a", {"slow": {"fn": lambda a: time.sleep(30), "rule": "free", "repeatable": True}})
box.call("slow", None, key="k")
"""
    child = subprocess.Popen([sys.executable, "-B", "-c", program, os.path.join(HERE, "__init__.py"), path])
    try:
        box = t.toolbox(path, RULES, "agent:a", {"slow": {"fn": lambda a: "ran here", "rule": "free", "repeatable": True}})
        for _ in range(600):  # up to 30 s: under a heavy load the other program is slow to start
            if [s["status"] for s in box.history()] == ["started"]:
                break
            time.sleep(0.05)
        story = box.history()[0]
        assert story["status"] == "started" and k.running(path, story["id"]) is True
        assert box.stuck() == []  # busy, not stuck
        assert box.call("slow", None, key="k")["status"] == "started" and len(box.history()) == 1  # not asked again under it
        child.send_signal(signal.SIGKILL)
        child.wait()
        assert k.running(path, story["id"]) is False and [s["id"] for s in box.stuck()] == [story["id"]]
        assert box.call("slow", None, key="k")["status"] == "done"  # now it is left by a dead program: asked again
        assert sorted(os.listdir(os.path.dirname(path))) == ["log.json"]
    finally:
        if child.poll() is None:
            child.kill()
            child.wait()


def test_timeline_is_tool_calls_and_machine_moves_in_order_the_same_in_every_language():
    import json
    with open(os.path.join(FIXTURE, "fixture-rules.json")) as fh:
        rules = json.load(fh)
    got = t.timeline(os.path.join(FIXTURE, "fixture-timeline-log.json"), rules)
    with open(os.path.join(FIXTURE, "fixture-timeline.json")) as fh:
        assert got == json.load(fh)
    assert [i["kind"] for i in got] == ["asked", "started", "done", "moved", "asked", "approved", "started", "done",
                                       "asked", "started", "failed", "asked", "denied", "asked", "started", "resolved",
                                       "request", "moved"]


def test_retry_asks_once_more_after_a_real_failure_of_a_repeatable_tool(path):
    """Until 29 Nov 2026 a failed call was final for its key even for a repeatable tool: the fourth
    outside user's ticket stayed in 'notifying' for ever after its email failed."""
    sent, tries = [], {"n": 0}

    def email(args):
        tries["n"] += 1
        if tries["n"] <= 2:
            raise RuntimeError("mail server down")
        sent.append(args)
        return "sent"

    box = t.toolbox(path, RULES, "agent:a", {"email": {"fn": email, "rule": "free", "repeatable": True},
                                             "pay": {"fn": lambda a: a, "rule": "free"}})
    assert box.call("email", "hi", key="e")["status"] == "failed"
    again = box.retry("e")
    assert again["status"] == "allowed" and again["key"] == "e" and again["args"] == "hi"
    assert box.call("email", "hi", key="e")["status"] == "failed"   # the second try fails too
    box.retry("e")
    assert box.call("email", "hi", key="e")["status"] == "done" and sent == ["hi"]
    assert [s["status"] for s in box.history() if s["key"] == "e"] == ["failed", "failed", "done"]
    for refused, match in ((lambda: box.retry("e"), "is done, not failed"), (lambda: box.retry("nothing"), "no call"),
                           (lambda: (box.call("pay", 1, key="p"), box.retry("p")), "not repeatable")):
        with pytest.raises(t.ToolboxError, match=match):
            refused()


# ---- a yes that ends, and a no that takes a yes back (27 Dec 2026) ----
AT = ["2026-11-25T10:00:0%dZ" % i for i in range(10)]


def test_a_call_whose_approval_ran_out_waits_again_and_runs_nothing(path):
    ran = []
    box = box_with(path, ran)
    rid = box.call("pay", {"to": "bob"}, key="p1", at=AT[0])["id"]
    k.answer(path, RULES, "approve", rid, "person:ana", SK, at=AT[1], until=AT[2])
    assert box.call("pay", {"to": "bob"}, key="p1", at=AT[3])["status"] == "waiting" and box.run_allowed(at=AT[3]) == [] and ran == []
    assert [s["status"] for s in box.history()] == [box.story("p1")["status"]] == ["waiting"]  # as of now, long after the end
    with pytest.raises(t.ToolboxError, match="not allowed"):
        box.run(rid, at=AT[3])
    k.answer(path, RULES, "approve", rid, "person:ana", SK, at=AT[4], until=AT[5])
    assert box.call("pay", {"to": "bob"}, key="p1", at=AT[5])["status"] == "done" and ran == [{"to": "bob"}]
    assert box.call("pay", {"to": "bob"}, key="p1")["status"] == "done" and ran == [{"to": "bob"}]


def test_a_no_after_the_yes_stops_the_call(path):
    ran = []
    box = box_with(path, ran)
    rid = box.call("pay", {"to": "bob"}, key="p1")["id"]
    k.answer(path, RULES, "approve", rid, "person:ana", SK)
    k.answer(path, RULES, "deny", rid, "person:ana", SK)
    assert box.call("pay", {"to": "bob"}, key="p1")["status"] == "denied" and box.run_allowed() == [] and ran == []
