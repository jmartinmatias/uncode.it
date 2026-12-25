#!/usr/bin/env python3
"""Self-test of nolo's effects, with a scripted model and an outbox file standing in for the world.
It checks that an effect needs permission to run, runs once, is never run by a replay, reports
failure and timeout, and is not run again after a crash between "start" and the outcome.
Run: python3 implementations/nolo/effects_selftest.py"""
import errno
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOLO = [sys.executable, os.path.join(HERE, "nolo.py")]
checks = []


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + str(detail).strip()[:700]))


def call(tool, *args):
    return json.dumps({"tool": tool, "args": list(args)})


# nolo started with a disk whose folder syncs answer an error (8 Dec 2026): argv is the error
# number, which folder syncs get it ("all", or their numbers from 1, with commas), then nolo's own.
FAULTY = r"""
import os, runpy, stat, sys
code, which, real, seen = int(sys.argv[1]), sys.argv[2], os.fsync, [0]

def fsync(fd):
    if stat.S_ISDIR(os.fstat(fd).st_mode):
        seen[0] += 1
        if which == "all" or str(seen[0]) in which.split(","):
            raise OSError(code, os.strerror(code))
    return real(fd)

os.fsync = fsync
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class World:
    """One copy of the example in a fresh folder, with its own key and outbox."""

    def __init__(self, tmp, change=None):
        self.f = os.path.join(tmp, "notify.nolo")
        self.lock, self.script, self.outbox = self.f + ".lock", os.path.join(tmp, "replies.json"), os.path.join(tmp, "outbox.jsonl")
        self.key = os.path.join(tmp, "ana.key")
        shutil.copytree(os.path.join(HERE, "examples", "effects"), os.path.join(tmp, "effects"))
        self.env = dict(os.environ, NOLO_OUTBOX=self.outbox)
        declared = json.loads(self.nolo("keygen", self.key, "--as", "person:ana", "--json")[1])["declare"]
        with open(os.path.join(HERE, "examples", "notify.nolo")) as fh:
            text = re.sub(r'key "person:ana" = "[0-9a-f]{64}"', declared, fh.read())
        with open(self.f, "w") as fh:
            fh.write(change(text) if change else text)

    def nolo(self, *args):
        r = subprocess.run(NOLO + list(args), capture_output=True, text=True, env=self.env)
        return r.returncode, r.stdout + r.stderr

    def live(self, replies, *flags, fault=None):
        with open(self.script, "w") as fh:
            json.dump(replies, fh)
        args = ["test", self.f, "--live", "--model-script", self.script, *flags]
        if fault is None:
            return self.nolo(*args)
        r = subprocess.run([sys.executable, "-c", FAULTY, str(fault[0]), fault[1]] + NOLO[1:] + args, capture_output=True, text=True, env=self.env)
        return r.returncode, r.stdout + r.stderr

    def sent(self):
        if not os.path.exists(self.outbox):
            return []
        with open(self.outbox) as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def kinds(self, agent):
        with open(self.lock) as fh:
            runs = json.load(fh)["agents"].values()
        return [l["entry"]["detail"]["kind"] for r in runs if r["agent"] == agent for l in r["gate"]]


LONG = "sorry " * 60
APOLOGY = "We are sorry your parcel was lost. A refund is on its way."

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    code, out = w.live([call("order", "A17"), call("send_message", "A17", LONG), call("send_message", "A17", APOLOGY),
                        call("order", "B80"), call("refund", "B80")])
    check("without --allow-effects nothing reaches the outside world", code == 1 and "would now act on the outside world" in out and w.sent() == [], out)
    check("the pure half refused the over-long message before any request was made", w.kinds("apologise").count("request") == 2, w.kinds("apologise"))
    code, out = w.live(['{"answer": "told"}'], "--allow-effects")
    check("with permission the message is sent, once", len(w.sent()) == 1 and w.sent()[0]["payload"] == {"text": APOLOGY, "to": "c-104"}, out)
    check("the log holds request, start, done for it", w.kinds("apologise")[-3:] == ["request", "start", "done"], w.kinds("apologise"))
    check("the refund has not moved: it waits for ana", "waits for an approval" in out and len(w.sent()) == 1, out)
    rid = [x for x in json.loads(w.nolo("pending", w.f, "--json")[1])["waiting"] if x["standing"] == "waiting"][0]["id"]
    w.nolo("approve", w.f, rid[:12], "--as", "person:ana", "--key", w.key)
    code, out = w.nolo("test", w.f)
    check("a replay never runs an effect, even an approved one", code == 1 and "would now act" in out and len(w.sent()) == 1, out)
    code, out = w.live(['{"answer": "refunded"}'], "--allow-effects")
    check("after ana signs, the refund is sent, once", code == 0 and len(w.sent()) == 2 and w.sent()[1]["payload"] == {"amount": 80, "order": "B80", "to": "c-220"}, out)
    check("the refund carries its request id, for the receiver to refuse duplicates", w.sent()[1]["request"] == rid)
    check("the refund's log: request, approval, start, done", w.kinds("repay")[-4:] == ["request", "approval", "start", "done"], w.kinds("repay"))
    for _ in range(3):
        code, out = w.nolo("test", w.f)
    check("three replays pass and send nothing more", code == 0 and "0 model call(s)" in out and len(w.sent()) == 2, out)
    code, out = w.nolo("audit", w.f)
    check("the audit passes", code == 0, out)
    with open(w.lock) as fh:
        good = fh.read()
    with open(w.lock, "w") as fh:
        fh.write(good.replace('"amount": 80', '"amount": 8000'))
    code, out = w.nolo("audit", w.f)
    check("a changed amount in the stored log fails the audit", code == 1 and "broken link" in out, out)

with tempfile.TemporaryDirectory() as tmp:
    # 6 Dec 2026: text with a lone surrogate (a JSON escape such as \ud800 gives one) cannot be sealed in
    # a record, because it hashes like another text. A reply holding it goes back to the model as a
    # mistake: nothing is sent, and the run goes on. (From 29 Nov to then such a message was sent.)
    w = World(tmp)
    odd = "We are sorry A1\ud800"
    code, out = w.live([call("order", "A17"), call("send_message", "A17", odd), call("send_message", "A17", APOLOGY), '{"answer": "told"}',
                        call("order", "B80"), '{"answer": "not refunded"}'], "--allow-effects")
    check("a message with a lone surrogate is not sent; the next, good one is", len(w.sent()) == 1 and w.sent()[0]["payload"]["text"] == APOLOGY, ascii(out))
    code, out = w.nolo("audit", w.f)
    check("and the log passes the audit", code == 0, ascii(out))

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp, lambda t: t.replace('runs "python3 effects/outbox.py" timeout 20', 'runs "python3 effects/outbox.py --fail" timeout 20', 1))
    code, out = w.live([call("send_message", "A17", APOLOGY), '{"answer": "not told"}', call("order", "B80"), '{"answer": "not refunded"}'], "--allow-effects")
    check("a command that fails: the agent is told and answers accordingly", "the customer is told" in out and w.sent() == [], out)
    check("the log holds request, start, failure", w.kinds("apologise") == ["request", "start", "failure"], w.kinds("apologise"))
    code, out = w.nolo("audit", w.f)
    check("a failed effect still passes the audit", code == 0, out)

with tempfile.TemporaryDirectory() as tmp:
    # 30 Nov 2026: tests for the nesting bound on what comes back from outside (added 29 Nov without one).
    # A result nested 1,900 deep is kept as the text the command printed, and the run goes on.
    deep = 'runs "python3 -c \\"print(chr(91) * 1900 + chr(93) * 1900)\\"" timeout 20'
    w = World(tmp, lambda t: t.replace('runs "python3 effects/outbox.py" timeout 20', deep, 1))
    code, out = w.live([call("send_message", "A17", APOLOGY), '{"answer": "told"}', call("order", "B80"), '{"answer": "not refunded"}'], "--allow-effects")
    with open(w.lock) as fh:
        done = [l["entry"]["detail"] for r in json.load(fh)["agents"].values() if r["agent"] == "apologise" for l in r["gate"]][-1]
    check("an effect result nested too deep is kept as text, and the run goes on",
          done.get("kind") == "done" and isinstance(done.get("result"), str) and done["result"].startswith("[[[") and "recursion" not in out, (ascii(out)[:300], str(done)[:120]))
    code, out = w.nolo("audit", w.f)
    check("and the log passes the audit", code == 0, out)

with tempfile.TemporaryDirectory() as tmp:
    crash = 'runs "python3 effects/outbox.py > /dev/null; kill -9 $PPID" timeout 20'
    w = World(tmp, lambda t: t.replace('runs "python3 effects/outbox.py" timeout 20', crash, 1))
    w.live([call("send_message", "A17", APOLOGY)], "--allow-effects")
    with open(w.lock) as fh:
        rid = [r["waiting"]["id"] for r in json.load(fh)["agents"].values() if r["agent"] == "apologise"][0]
    code, out = w.nolo("resolve", w.f, rid[:12], "--as", "person:ops", "--done", "[" * 1900 + "]" * 1900)
    check("resolve --done nested too deep is recorded as text", code == 0 and "recorded as done" in out, out)
    code, out = w.nolo("audit", w.f)
    check("and that log passes the audit too", code == 0, out)

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp, lambda t: t.replace('runs "python3 effects/outbox.py" timeout 20', 'runs "sleep 5" timeout 1', 1))
    code, out = w.live([call("send_message", "A17", APOLOGY), '{"answer": "not told"}'], "--allow-effects")
    with open(w.lock) as fh:
        text = fh.read()
    check("a command that hangs is cut off and recorded as outcome unknown", "no answer within 1 s: outcome unknown" in text and w.kinds("apologise")[-1] == "failure", out)

with tempfile.TemporaryDirectory() as tmp:
    # The command does its work, then nolo dies before it can write the outcome.
    crash = 'runs "python3 effects/outbox.py > /dev/null; kill -9 $PPID" timeout 20'
    w = World(tmp, lambda t: t.replace('runs "python3 effects/outbox.py" timeout 20', crash, 1))
    code, out = w.live([call("send_message", "A17", APOLOGY)], "--allow-effects")
    check("nolo is killed right after the message went out", code != 0 and len(w.sent()) == 1 and w.kinds("apologise") == ["request", "start"], (code, out, w.sent()))
    code, out = w.live(['{"answer": "told"}'], "--allow-effects")
    check("on the next run the message is not sent again", "will not be run again" in out and len(w.sent()) == 1, out)
    code, out = w.nolo("pending", w.f)
    check("pending shows the action with an unknown outcome", "outcome unknown" in out, out)
    code, out = w.nolo("resolve", w.f, "0", "--as", "person:ops", "--done", "x")
    check("resolve refuses an id shorter than 6 characters", code == 1 and "at least 6" in out and w.kinds("apologise") == ["request", "start"], out)
    code, out = w.nolo("resolve", w.f, "zzzzzz", "--as", "person:ops", "--done", "x")
    check("resolve needs the right request", code == 1 and w.kinds("apologise") == ["request", "start"], out)
    with open(w.lock) as fh:
        rid = [r["waiting"]["id"] for r in json.load(fh)["agents"].values() if r["agent"] == "apologise"][0]
    code, out = w.nolo("resolve", w.f, rid[:12], "--as", "person:ops", "--done", '{"seen_in_outbox": true}')
    check("a person records what they found", code == 0 and "recorded as done by person:ops" in out, out)
    code, out = w.live(['{"answer": "told"}', call("order", "B80"), '{"answer": "not refunded"}'], "--allow-effects")
    check("the run continues from there, still one message", "the customer is told" not in out and len(w.sent()) == 1, out)
    code, out = w.nolo("audit", w.f)
    check("the audit passes, with the person's finding in the log", code == 0 and w.kinds("apologise") == ["request", "start", "done"], out)

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp, lambda t: t.replace("needs effects\n", ""))
    code, out = w.nolo("test", w.f)
    check("a file with an effect must say: needs effects", code == 1 and "needs effects" in out, out)

# 8 Dec 2026: a sync of the lock file's folder that fails is an error (specs/level-neg2/STORAGE.md).
# Until then it was dropped, and the command ran with "started" not known to be on disk.
TOLD = [call("send_message", "A17", APOLOGY), '{"answer": "told"}', call("order", "B80"), '{"answer": "not refunded"}']
with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    code, out = w.live(TOLD, "--allow-effects", fault=(errno.EIO, "1"))
    check("with \"started\" not known to be on disk, the command is not run",
          code == 1 and "was not run" in out and "is in place" in out and "not known to survive" in out and w.sent() == [] and "Traceback" not in out, out)
    check("the lock file says started", w.kinds("apologise") == ["request", "start"], w.kinds("apologise"))
    code, out = w.live(TOLD, "--allow-effects")
    check("and the next run does not run it either: a person resolves it", "will not be run again" in out and w.sent() == [], out)

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    code, out = w.live(TOLD, "--allow-effects", fault=(errno.EIO, "2"))
    check("an outcome not known to be on disk is said so, and the message went out once",
          code == 1 and "ran and its outcome is in the lock file" in out and "not known to survive" in out and len(w.sent()) == 1 and "Traceback" not in out, out)
    check("the lock file holds the outcome", w.kinds("apologise") == ["request", "start", "done"], w.kinds("apologise"))
    code, out = w.live(TOLD[1:], "--allow-effects")
    check("and the next run goes on from it, still one message", len(w.sent()) == 1 and "will not be run again" not in out, out)

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    code, out = w.live(TOLD, "--allow-effects", fault=(errno.EINVAL, "all"))
    check("a system that cannot sync a folder is passed in silence", len(w.sent()) == 1 and "not known to survive" not in out and w.kinds("apologise") == ["request", "start", "done"], out)

# 25 Dec 2026: a change to what an effect sends gives the rebuilt request another id. The recorded start
# was then not found: a plain `nolo test` put a shorter log over the recorded one, and a run with
# --live --allow-effects sent the effect a second time, for a run that was over or had crashed.
def reword(w):
    with open(w.f) as fh:
        text = fh.read()
    with open(w.f, "w") as fh:
        fh.write(text.replace("{text: text, to: order(id).customer}", '{text: text + " (uncode)", to: order(id).customer}'))


with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    w.live(TOLD, "--allow-effects")
    with open(w.lock) as fh:
        before = fh.read()
    reword(w)
    code, out = w.nolo("test", w.f)
    with open(w.lock) as fh:
        after = fh.read()
    check("the program changed after an effect: a plain test fails and keeps the record",
          code == 1 and "no longer matches the recorded one" in out and 'send_message("A17"' in out and before == after, out)
    code, out = w.live(TOLD, "--allow-effects")
    with open(w.lock) as fh:
        after = fh.read()
    check("and a live run does not send it a second time", len(w.sent()) == 1 and before == after, out)

with tempfile.TemporaryDirectory() as tmp:
    crash = 'runs "python3 effects/outbox.py > /dev/null; kill -9 $PPID" timeout 20'
    w = World(tmp, lambda t: t.replace('runs "python3 effects/outbox.py" timeout 20', crash, 1))
    w.live([call("send_message", "A17", APOLOGY)], "--allow-effects")
    reword(w)
    code, out = w.live(['{"answer": "told"}'], "--allow-effects")
    check("nor after a crash with the outcome unknown", len(w.sent()) == 1 and w.kinds("apologise") == ["request", "start"], out)

with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    w.live([call("send_message", "A17", APOLOGY)])
    reword(w)
    code, out = w.live(['{"answer": "told"}', call("order", "B80"), '{"answer": "not refunded"}'], "--allow-effects")
    check("a run that stopped before anything was started goes on with the new text, once",
          len(w.sent()) == 1 and w.sent()[0]["payload"]["text"] == APOLOGY + " (uncode)", out)

# What was started before the point where the two logs part stays as recorded; the rest is asked anew.
with tempfile.TemporaryDirectory() as tmp:
    w = World(tmp)
    w.f = os.path.join(tmp, "two.nolo")
    w.lock = w.f + ".lock"
    with open(w.f, "w") as fh:
        fh.write('needs model\nneeds effects\nbudget 9\nrule "free" free\nrule "pay" approval by "person:ana"\n'
                 'fn note(id) = {order: id, text: "Sorry"}\neffect note = "Say sorry" under "free" runs "python3 effects/outbox.py"\n'
                 'fn pay(id) = {order: id, text: "Refund of it"}\neffect pay = "Pay" under "pay" runs "python3 effects/outbox.py"\n'
                 'agent repay(id) = "Pay back" uses note, pay returns ["paid"] steps 6\ntest "one" = repay("A17") == "paid"\n')
    w.live([call("note", "A17"), call("pay", "A17")], "--allow-effects")
    with open(w.f) as fh:
        text = fh.read()
    with open(w.f, "w") as fh:
        fh.write(text.replace("Refund of it", "Refund for it"))
    w.live([], "--allow-effects")
    rid = json.loads(w.nolo("pending", w.f, "--json")[1])["waiting"][0]["id"]
    w.nolo("approve", w.f, rid, "--as", "person:ana")
    code, out = w.live(['{"answer": "paid"}'], "--allow-effects")
    check("a changed second request is asked anew, and the first effect is not sent again",
          code == 0 and [s["payload"]["text"] for s in w.sent()] == ["Sorry", "Refund for it"], out)

print(f"{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
