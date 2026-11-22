#!/usr/bin/env python3
"""Self-test of nova's gate, with a scripted model: wait, refuse wrong approvers and wrong keys,
sign an approval and a denial, resume, replay, audit, and four ways of tampering, including a
rewritten log with a forged approval. The keys are made for the test and deleted with it.
Run: python3 implementations/nova/gate_selftest.py"""
import importlib.util
import json
import os
import re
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
    keyfile, declared = {}, {}
    for name in ("ana", "ben", "eve"):
        keyfile[name] = os.path.join(tmp, name + ".key")
        code, out = nova("keygen", keyfile[name], "--as", "person:" + name, "--json")
        declared[name] = json.loads(out)["declare"]
    with open(keyfile["ana"]) as fh:
        secret = fh.read().strip()
    check("keygen keeps the secret out of its output and locks the file", secret not in out and oct(os.stat(keyfile["ana"]).st_mode)[-3:] == "600")
    with open(f) as fh:
        text = fh.read()
    text = re.sub(r'key "person:ana" = "[0-9a-f]{64}"', declared["ana"], text)
    text = re.sub(r'key "person:ben" = "[0-9a-f]{64}"', declared["ben"], text)
    check("the test program declares the test keys", declared["ana"] in text and declared["ben"] in text)
    with open(f, "w") as fh:
        fh.write(text)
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

    code, out = nova("approve", f, b80[:12], "--as", "agent:handle", "--key", keyfile["eve"])
    check("the agent cannot approve its own request", code == 1 and "self approval" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:eve", "--key", keyfile["eve"])
    check("someone not on the list cannot approve, even with a key", code == 1 and "not an approver" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:ana")
    check("ana's name without her key is refused", code == 1 and "needs a signed answer" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:ana", "--key", keyfile["ben"])
    check("ana's name with ben's key is refused", code == 1 and "bad signature" in out, out)
    code, out = nova("test", f)
    check("without an approval the run stays stopped", code == 1 and "waits for an approval" in out, out)
    with open(lock) as fh:
        before_answer = fh.read()
    code, out = nova("approve", f, b80[:12], "--as", "person:ana", "--key", keyfile["ana"])
    check("ana approves with her key", code == 0 and "approved by person:ana, signed" in out, out)
    code, out = nova("approve", f, b80[:12], "--as", "person:ben", "--key", keyfile["ben"])
    check("a request is answered once", code == 1, out)
    code, out = nova("deny", f, c90[:12], "--as", "person:ben", "--key", keyfile["ben"])
    check("ben denies with his key", code == 0 and "denied by person:ben, signed" in out, out)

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

    # The strongest forger: can rewrite the whole lock file and recompute every seal, but has no key.
    spec = importlib.util.spec_from_file_location("gate_for_selftest", os.path.join(HERE, "..", "python", "level-3", "gate", "__init__.py"))
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    data = json.loads(before_answer)
    for r in data["agents"].values():
        if r["inputs"] == ['"B80"']:
            log = tuple(r["gate"])
            when = log[-1]["entry"]["when"]
            for sig in (None, "00" * 64):
                detail = {"kind": "approval", "ref": b80} if sig is None else {"kind": "approval", "ref": b80, "sig": sig}
                forged = g._record.add(log, g._record.make("person:ana", "approve", "refunds-over-50", when, detail))
                r["gate"], r["head"] = list(forged), g._chain.head(forged)
                with open(lock, "w") as fh:
                    json.dump(data, fh)
                code, out = nova("audit", f)
                check(f"tamper 3: a rewritten log with {'an unsigned' if sig is None else 'a made-up'} approval by ana fails the audit",
                      code == 1 and "bad signature" in out, out)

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
