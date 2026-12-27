"""Shows points 2 to 5 of the task. Run, with the uncode package installed: python -B test_harness.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from uncode import keeper

import harness
from harness import Harness, report, scripted

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = tempfile.mkdtemp(prefix="agent-harness-")
ANA = "person:ana"


def setup(name):
    work = os.path.join(ROOT, name)
    os.makedirs(os.path.join(work, "box"))
    pub = keeper.keygen(os.path.join(work, "ana.key"))          # a test key, made here
    rules = {"free": {"approval": False, "approvers": []},
             "money": {"approval": True, "approvers": [ANA], "keys": {ANA: pub}}}
    with open(os.path.join(work, "rules.json"), "w") as f:
        json.dump(rules, f)
    keeper.init(os.path.join(work, "log.json"))
    return work, os.path.join(work, "log.json"), rules, keeper.read_key(os.path.join(work, "ana.key"))


def ledger(work):
    p = os.path.join(work, "box", "ledger.txt")
    return open(p).read().splitlines() if os.path.exists(p) else []


def show(title, work):
    print("\n== %s" % title)
    print("\n".join(report(work)[1]))


def refused(fn, *a):
    try:
        fn(*a)
    except Exception as e:      # noqa: BLE001
        return "%s: %s" % (type(e).__name__, e)
    raise AssertionError("was not refused")


# ---- points 2 and 3: gate on every call, approval, denial, nothing after "done"
work, log, rules, key = setup("approval")
plan = [[("write_file", {"path": "notes.txt", "text": "hello"})],
        [("read_file", {"path": "notes.txt"}), ("send_money", {"to": "bob", "amount": 10}),
         ("send_money", {"to": "eve", "amount": 999})],
        [("write_file", {"path": "after.txt", "text": "bye"})]]
h = Harness(work, "agent:a", scripted(plan))
assert h.run() == "waiting_for_approval" and ledger(work) == []
bob, eve = [r for r in keeper.requests(log, rules) if r["status"] == "waiting"]
print("unapproved call, run directly  ->", refused(h.box.run, bob["id"]))
print("agent approves its own call    ->", refused(keeper.answer, log, rules, "approve", bob["id"], "agent:a", key))
print("ana approves without her key   ->", refused(keeper.answer, log, rules, "approve", bob["id"], ANA))
assert ledger(work) == []
keeper.answer(log, rules, "approve", bob["id"], ANA, key)
keeper.answer(log, rules, "deny", eve["id"], ANA, key)
print("denied call, run directly      ->", refused(h.box.run, eve["id"]))
h = Harness(work, "agent:a", scripted(plan))                    # a new process would do the same: state is on disk
assert h.run() == "done"
assert ledger(work) == ["bob 10"], ledger(work)                 # the denied 999 is not there
seen = h.history()
assert seen[1][0]["result"] == "hello" and seen[1][2]["status"] == "denied"
n = len(keeper.requests(log, rules))
print("tool call after done           ->", refused(h.propose, [("send_money", {"to": "eve", "amount": 1})]))
assert len(keeper.requests(log, rules)) == n and ledger(work) == ["bob 10"]
show("approval, denial, done", work)
a, _ = report(work)
assert a["ok"]
shutil.copy(log, log + ".bak")
with open(log) as f:
    text = f.read()
with open(log, "w") as f:
    f.write(text.replace('"amount": 10', '"amount": 11'))
bad = keeper.audit(log, rules)
assert not bad["ok"]
print("after editing one amount in the log file -> audit:", bad)
print("   and any further use of that log     ->", refused(keeper.requests, log, rules))
shutil.copy(log + ".bak", log)

# ---- point 3: a third failed call in a row ends the run in "failed"
work, log, rules, key = setup("three-fails")
h = Harness(work, "agent:a", scripted([[("read_file", {"path": "missing-%d" % i})] for i in range(5)]))
assert h.run() == "failed"
assert [c["status"] for c in harness.history(log, rules)] == ["failed"] * 3      # steps 4 and 5 were never asked
print("\ntool call after failed         ->", refused(h.propose, [("read_file", {"path": "x"})]))
show("three failures in a row", work)

# ---- point 4: two at a time through the worker, and a flaky tool through the keeper's tries
work, log, rules, key = setup("worker")
real, live, tries = harness.make_tools(os.path.join(work, "box")), {"now": 0, "peak": 0}, {"flaky.txt": 0}
lock, two = threading.Lock(), threading.Event()


def slow_flaky_write(path, text):
    with lock:
        live["now"] += 1
        live["peak"] = max(live["peak"], live["now"])
        if live["now"] == 2:
            two.set()
    try:
        two.wait(5)  # for the second one, however slow the disk is; then time for a third, which must not come
        time.sleep(0.15)
        if path in tries:
            tries[path] += 1
            if tries[path] <= 2:
                raise RuntimeError("flaky: attempt %d failed before writing" % tries[path])
        return real["write_file"](path, text)
    finally:
        with lock:
            live["now"] -= 1


plan = [[("write_file", {"path": "f%d.txt" % i, "text": "x"}) for i in range(5)],
        [("write_file", {"path": "flaky.txt", "text": "third time lucky"})]]
h = Harness(work, "agent:a", scripted(plan), dict(real, write_file=slow_flaky_write))
assert h.run() == "done"
assert live["peak"] == 2, live
assert tries["flaky.txt"] == 3 and open(os.path.join(work, "box", "flaky.txt")).read() == "third time lucky"
starts = [c for c in harness.history(log, rules) if c["started_at"]]   # tool calls only: the machine's own steps are in the log too
assert len(starts) == 6                                         # one start per call, the flaky one included
print("\n5 independent calls: at most %d ran at once; flaky tool: %d attempts, 1 start, status %s"
      % (live["peak"], tries["flaky.txt"], keeper.requests(log, rules)[-1]["status"]))
assert h.m.context()["fails"] == 0                              # the two failed attempts were not failed calls

# ---- a payment whose answer does not come back is tried once: it may have gone out
work, log, rules, key = setup("no-answer")
sent = []


def pay_without_answer(to, amount):
    sent.append((to, amount))                                   # the money leaves
    raise TimeoutError("no answer from the bank")


h = Harness(work, "agent:a", scripted([[("send_money", {"to": "bob", "amount": 10})]]),
            dict(harness.make_tools(os.path.join(work, "box")), send_money=pay_without_answer))
h.run(approver=lambda waiting: [keeper.answer(log, rules, "approve", c["id"], ANA, key) for c in waiting])
assert sent == [("bob", 10)], "one approval, %d payments" % len(sent)
assert [c["status"] for c in harness.history(log, rules)] == ["failed"]
print("\npayment with no answer from the bank: sent %d time, then failed for a person to look at" % len(sent))

# ---- point 5: killed in the middle of a call, then restarted
work, log, rules, key = setup("crash")
with open(os.path.join(work, "plan-a.json"), "w") as f:
    json.dump([[["write_file", {"path": "a.txt", "text": "1"}]], [["send_money", {"to": "carol", "amount": 7}]],
               [["write_file", {"path": "b.txt", "text": "2"}]]], f)


def run(name, work, **env):
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "harness.py"), work, name],
                       capture_output=True, text=True, env=dict(os.environ, **env))
    return p.returncode, p.stdout + p.stderr


code, out = run("a", work)
assert "waiting_for_approval" in out and ledger(work) == [], out
carol = keeper.pending(log, rules)[0]["id"]
keeper.answer(log, rules, "approve", carol, ANA, key)
code, out = run("a", work, HARNESS_DIE_AFTER_MONEY="1")
assert code == 3 and ledger(work) == ["carol 7"], (code, out)
print("\nprocess killed in the middle of send_money (exit %d); ledger: %s" % (code, ledger(work)))
for again in (1, 2):
    code, out = run("a", work)
    assert "needs_person" in out and "NEEDS A PERSON" in out and ledger(work) == ["carol 7"], out
print("restarted twice: stopped in needs_person both times, ledger still %s" % ledger(work))
print("\n".join(l for l in out.splitlines() if "send_money" in l))
keeper.resolve(log, rules, carol, ANA, done="ana saw the line in the ledger")
code, out = run("a", work)
assert "stopped in state: done" in out and ledger(work) == ["carol 7"], out
assert os.path.exists(os.path.join(work, "box", "b.txt"))
print("== after ana resolved it\n" + out.strip())

# ---- two agents, two processes, one log, at the same time
work, log, rules, key = setup("shared")
for name in ("a", "b"):
    with open(os.path.join(work, "plan-%s.json" % name), "w") as f:
        json.dump([[["write_file", {"path": "%s-%d-%d.txt" % (name, s, i), "text": "x"}] for i in range(3)]
                   for s in range(6)], f)
procs = [subprocess.Popen([sys.executable, "-B", os.path.join(HERE, "harness.py"), work, name],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for name in ("a", "b")]
outs = [p.communicate()[0] for p in procs]
rs = harness.history(log, rules)                                # the tool calls; the machines' own steps are in the log too
steps = [r for r in keeper.requests(log, rules) if r["what"] == "event"]
by = {w: sum(1 for r in rs if r["who"] == w and r["status"] == "done") for w in ("agent:a", "agent:b")}
files = len([f for f in os.listdir(os.path.join(work, "box"))])
print("\ntwo agents at once on one log: exit codes %s, done %s, files written %d, entries in the log %d, audit %s"
      % ([p.returncode for p in procs], by, files, len(json.load(open(log))["log"]), keeper.audit(log, rules)))
assert all("stopped in state: done" in o for o in outs), outs
assert by == {"agent:a": 18, "agent:b": 18} and files == 36 and keeper.audit(log, rules)["ok"]
assert len(json.load(open(log))["log"]) == (36 + len(steps)) * 3   # request, start, done for each call and each step: nothing lost
print("\nALL PASSED   (work folders kept in %s)" % ROOT)
