"""Shows the errand runner's promises, and a crash. Run: python3 examples/errand-runner/test_errands.py

It works in a new temporary folder and makes its own test key there."""
import json
import os
import shutil
import subprocess
import sys

import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(HERE, "..", "..", "implementations", "python"))
from bricks import brick  # noqa: E402

keeper = brick(4, "keeper")
WORK = os.path.join(tempfile.mkdtemp(prefix="errands-"), "work")
LOG, INBOX, FX = (os.path.join(WORK, n) for n in ("log.json", "inbox", "effects.txt"))


def run():
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "errands.py"), WORK], capture_output=True, text=True)
    print("".join("    | " + line + "\n" for line in (p.stdout + p.stderr).splitlines()), end="")
    return p


def lines():
    return open(FX).read().splitlines() if os.path.exists(FX) else []


def status(slip):
    return next(r["status"] for r in keeper.requests(LOG, RULES) if r["data"]["slip"] == slip)


def rid(slip):
    return next(r["id"] for r in keeper.requests(LOG, RULES) if r["data"]["slip"] == slip)


def check(label, ok):
    print("%s  %s" % ("PASS" if ok else "FAIL", label))
    FAILED.append(label) if not ok else None


FAILED = []
shutil.rmtree(WORK, ignore_errors=True)
os.makedirs(INBOX)
KEYFILE = os.path.join(WORK, "ana.key")            # a test key, made here, never leaves this folder
PUBLIC = keeper.keygen(KEYFILE)
SECRET = keeper.read_key(KEYFILE)
RULES = {"small": {"approval": False},
         "big": {"approval": True, "approvers": ["person:ana"], "needs": 1, "keys": {"person:ana": PUBLIC}}}
json.dump(RULES, open(os.path.join(WORK, "rules.json"), "w"), indent=1)

print("== run 1: one small, two big (one to approve, one to deny), one flaky small")
small = keeper.submit(INBOX, "agent:a", "buy stamps", "small")
big = keeper.submit(INBOX, "agent:a", "book the venue", "big", {"cost": 9000})
bad = keeper.submit(INBOX, "agent:a", "sell the office", "big")
flaky = keeper.submit(INBOX, "agent:a", "send the fax", "small", {"fail_times": 2})
run()
check("a small errand runs", status(small) == "done" and any("buy stamps" in l for l in lines()))
check("a big errand waits", status(big) == "waiting" and not any("book the venue" in l for l in lines()))
check("an effect that fails twice then succeeds ends done, with one line",
      status(flaky) == "done" and sum("send the fax" in l for l in lines()) == 1)

print("== ana approves one big errand and denies the other, both signed; run 2")
keeper.answer(LOG, RULES, "approve", rid(big), "person:ana", SECRET)
for who, secret, label in (("person:eve", SECRET, "someone who is not the named approver cannot approve"),
                           ("person:ana", None, "an unsigned approval is refused"),
                           ("agent:a", SECRET, "the requester cannot approve")):
    try:
        keeper.answer(LOG, RULES, "approve", rid(bad), who, secret)
        check(label, False)
    except keeper.KeeperError as e:
        check("%s (%s)" % (label, e), status(bad) == "waiting")
keeper.answer(LOG, RULES, "deny", rid(bad), "person:ana", SECRET)
run()
check("the approved big errand runs", status(big) == "done" and sum("book the venue" in l for l in lines()) == 1)
check("the denied errand never runs", status(bad) == "denied" and not any("sell the office" in l for l in lines()))

print("== run 3: nothing new; no effect is repeated")
before = lines()
run()
check("running again repeats no effect", lines() == before and len(before) == 3)

print("== run 3b: five slow errands, at most 2 at a time")
for i in range(5):
    keeper.submit(INBOX, "agent:a", "slow errand %d" % i, "small", {"sleep_ms": 150})
p = run()
check("five slow errands ran, never more than 2 at once", "ran this time: 5 (at most 2 at once)" in p.stdout)

print("== run 4: the program dies after an effect, before 'done' is written; run 5 must not redo it")
crash = keeper.submit(INBOX, "agent:a", "pay the plumber", "small", {"crash": True})
p = run()
check("the process died (exit 3)", p.returncode == 3)
check("the errand is left started", status(crash) == "started")
run()
check("after a restart the effect is not repeated", sum("pay the plumber" in l for l in lines()) == 1)
keeper.resolve(LOG, RULES, rid(crash), "person:ana", done={"seen": "line is in effects.txt"})
check("a person resolves it to done", status(crash) == "done")
check("the log audits clean", keeper.audit(LOG, RULES)["ok"])

print("\neffects.txt:\n" + "".join("    " + l + "\n" for l in lines()))
print("ALL PASS" if not FAILED else "FAILED: %s" % FAILED)
sys.exit(1 if FAILED else 0)
