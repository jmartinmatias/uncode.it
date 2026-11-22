#!/usr/bin/env python3
"""Self-test of nova's gate, with a scripted model: wait, refuse wrong approvers, approve, deny,
resume, replay, audit, and three ways of tampering. Run: python3 implementations/nova/gate_selftest.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOVA = [sys.executable, os.path.join(HERE, "nova.py")]
checks = []


def nova(*args):
    r = subprocess.run(NOVA + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + detail.strip()[:600]))


def call(tool, order):
    return json.dumps({"tool": tool, "args": [order]})


with tempfile.TemporaryDirectory() as tmp:
    # nova finds clai and the gate relative to itself, so only the program moves
    f = os.path.join(tmp, "refunds.nova")
    shutil.copy(os.path.join(HERE, "examples", "refunds.nova"), f)
    lock = f + ".lock"
    script = os.path.join(tmp, "replies.json")

    def run_live(replies):
        with open(script, "w") as fh:
            json.dump(replies, fh)
        return nova("test", f, "--live", "--model-script", script)

    code, out = run_live([call("order_total", "A17"), call("refund_small", "A17"), '{"answer": "refunded"}',
                          call("order_total", "B80"), call("refund_large", "B80"),
                          call("order_total", "C90"), call("refund_large", "C90")])
    check("the free calls run, the two large refunds stop and wait", code == 1 and out.count("waits for an approval") == 2, out)
    code, out = nova("pending", f, "--json")
    waiting = {w["inputs"][0]: w["id"] for w in json.loads(out)["waiting"]}
    check("pending lists both requests", sorted(waiting) == ['"B80"', '"C90"'], out)
    b80, c90 = waiting['"B80"'], waiting['"C90"']

    code, out = nova("approve", f, b80[:12], "--as", "agent:handle")
    check("the agent cannot approve its own request", code == 1 and "self approval" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:eve")
    check("someone not on the list cannot approve", code == 1 and "not an approver" in out, out)
    code, out = nova("test", f)
    check("without an approval the run stays stopped", code == 1 and "waits for an approval" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:ana")
    check("ana approves", code == 0 and "approved by person:ana" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:ben")
    check("a request is answered once", code == 1, out)
    code, out = nova("deny", f, c90[:12], "--as", "person:ben")
    check("ben denies", code == 0 and "denied by person:ben" in out, out)

    code, out = run_live(['{"answer": "refunded"}', '{"answer": "escalated"}'])
    check("both runs continue from where they stopped and finish", code == 0, out)
    code, out = nova("test", f)
    check("the finished runs replay with no model", code == 0 and "0 model call(s)" in out, out)
    code, out = nova("audit", f, "--json")
    runs = json.loads(out)["files"][0]["runs"]
    check("the audit passes: 4, 5 and 4 gate records", code == 0 and sorted(r["records"] for r in runs) == [4, 4, 5], out)
    with open(lock) as fh:
        good = fh.read()
    order = [l["entry"]["what"] for r in json.loads(good)["agents"].values() if r["inputs"] == ['"B80"'] for l in r["gate"]]
    check("the log shows request, approval, done, in that order", order[2:] == ['refund_large("B80")', "approve", "done"], str(order))

    with open(lock, "w") as fh:
        fh.write(good.replace('"person:ana"', '"person:eve"'))
    code, out = nova("audit", f)
    check("tamper 1: a changed approver fails the audit", code == 1 and "broken link" in out, out)
    code, out = nova("test", f)
    check("tamper 1: and the test", code == 1, out)

    data = json.loads(good)
    for r in data["agents"].values():
        if r["inputs"] == ['"B80"']:
            r["gate"] = r["gate"][:-1]
    with open(lock, "w") as fh:
        json.dump(data, fh)
    code, out = nova("audit", f)
    check("tamper 2: a cut log fails the audit", code == 1 and "cut" in out, out)

    with open(lock, "w") as fh:
        fh.write(good)
    with open(f) as fh:
        program = fh.read()
    with open(f, "w") as fh:
        fh.write(program.replace('approval by "person:ana", "person:ben"', 'approval by "person:ben"'))
    code, out = nova("audit", f)
    check("stricter rules: the old approval by ana no longer passes", code == 1 and "not an approver" in out, out)

    with open(f, "w") as fh:
        fh.write(program.replace(' under "lookups"', ""))
    code, out = nova("test", f)
    check("a tool with no rule is refused when the file declares rules", code == 1 and "must say which one it runs under" in out, out)

print(f"{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
