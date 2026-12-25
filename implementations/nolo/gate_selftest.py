#!/usr/bin/env python3
"""Self-test of nolo's gate, with a scripted model: wait, refuse wrong approvers and wrong keys,
sign an approval and a denial, resume, replay, audit, and four ways of tampering, including a
rewritten log with a forged approval. Then a rule that needs two approvers. The keys are made for the test and deleted with it.
Run: python3 implementations/nolo/gate_selftest.py"""
import errno
import importlib.util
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


def nolo(*args):
    r = subprocess.run(NOLO + list(args), capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + detail.strip()[:600]))


def call(tool, order):
    return json.dumps({"tool": tool, "args": [order]})


with tempfile.TemporaryDirectory() as tmp:
    # nolo finds lunna and the gate relative to itself, so only the program moves
    f = os.path.join(tmp, "refunds.nolo")
    shutil.copy(os.path.join(HERE, "examples", "refunds.nolo"), f)
    keyfile, declared = {}, {}
    for name in ("ana", "ben", "eve"):
        keyfile[name] = os.path.join(tmp, name + ".key")
        code, out = nolo("keygen", keyfile[name], "--as", "person:" + name, "--json")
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
        return nolo("test", f, "--live", "--model-script", script)

    code, out = run_live([call("order_total", "A17"), call("refund_small", "A17"), '{"answer": "refunded"}',
                          call("order_total", "B80"), call("refund_large", "B80"),
                          call("order_total", "C90"), call("refund_large", "C90")])
    check("the free calls run, the two large refunds stop and wait", code == 1 and out.count("waits for an approval") == 2, out)
    code, out = nolo("pending", f, "--json")
    waiting = {w["inputs"][0]: w["id"] for w in json.loads(out)["waiting"]}
    check("pending lists both requests", sorted(waiting) == ['"B80"', '"C90"'], out)
    b80, c90 = waiting['"B80"'], waiting['"C90"']

    code, out = nolo("approve", f, b80[:12], "--as", "agent:handle", "--key", keyfile["eve"])
    check("the agent cannot approve its own request", code == 1 and "self approval" in out, out)
    code, out = nolo("approve", f, b80[:12], "--as", "person:eve", "--key", keyfile["eve"])
    check("someone not on the list cannot approve, even with a key", code == 1 and "not an approver" in out, out)
    code, out = nolo("approve", f, b80[:12], "--as", "person:ana")
    check("ana's name without her key is refused", code == 1 and "needs a signed answer" in out, out)
    code, out = nolo("approve", f, b80[:12], "--as", "person:ana", "--key", keyfile["ben"])
    check("ana's name with ben's key is refused", code == 1 and "bad signature" in out, out)
    code, out = nolo("test", f)
    check("without an approval the run stays stopped", code == 1 and "waits for an approval" in out, out)
    with open(lock) as fh:
        before_answer = fh.read()
    code, out = nolo("approve", f, b80[:12], "--as", "person:ana", "--key", keyfile["ana"])
    check("ana approves with her key", code == 0 and "approved by person:ana, signed" in out, out)
    code, out = nolo("approve", f, b80[:12], "--as", "person:ben", "--key", keyfile["ben"])
    check("a request is answered once", code == 1, out)
    code, out = nolo("deny", f, c90[:12], "--as", "person:ben", "--key", keyfile["ben"])
    check("ben denies with his key", code == 0 and "denied by person:ben, signed" in out, out)

    code, out = run_live(['{"answer": "refunded"}', '{"answer": "escalated"}'])
    check("both runs continue from where they stopped and finish", code == 0, out)
    code, out = nolo("test", f)
    check("the finished runs replay with no model", code == 0 and "0 model call(s)" in out, out)
    code, out = nolo("audit", f, "--json")
    runs = json.loads(out)["files"][0]["runs"]
    check("the audit passes: 4, 5 and 4 gate records", code == 0 and sorted(r["records"] for r in runs) == [4, 4, 5], out)
    with open(lock) as fh:
        good = fh.read()
    order = [l["entry"]["what"] for r in json.loads(good)["agents"].values() if r["inputs"] == ['"B80"'] for l in r["gate"]]
    check("the log shows request, approval, done, in that order", order[2:] == ['refund_large("B80")', "approve", "done"], str(order))

    with open(lock, "w") as fh:
        fh.write(good.replace('"person:ana"', '"person:eve"'))
    code, out = nolo("audit", f)
    check("tamper 1: a changed approver fails the audit", code == 1 and "broken link" in out, out)
    code, out = nolo("test", f)
    check("tamper 1: and the test", code == 1, out)

    data = json.loads(good)
    for r in data["agents"].values():
        if r["inputs"] == ['"B80"']:
            r["gate"] = r["gate"][:-1]
    with open(lock, "w") as fh:
        json.dump(data, fh)
    code, out = nolo("audit", f)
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
                code, out = nolo("audit", f)
                check(f"tamper 3: a rewritten log with {'an unsigned' if sig is None else 'a made-up'} approval by ana fails the audit",
                      code == 1 and "bad signature" in out, out)

    with open(lock, "w") as fh:
        fh.write(good)
    with open(f) as fh:
        program = fh.read()
    with open(f, "w") as fh:
        fh.write(program.replace('approval by "person:ana", "person:ben"', 'approval by "person:ben"'))
    code, out = nolo("audit", f)
    check("stricter rules: the old approval by ana no longer passes", code == 1 and "not an approver" in out, out)

    with open(f, "w") as fh:
        fh.write(program.replace(' under "lookups"', ""))
    code, out = nolo("test", f)
    check("a tool with no rule is refused when the file declares rules", code == 1 and "must say which one it runs under" in out, out)

# ---- two approvers
with tempfile.TemporaryDirectory() as tmp:
    f = os.path.join(tmp, "wires.nolo")
    shutil.copy(os.path.join(HERE, "examples", "wires.nolo"), f)
    lock, script, keyfile = f + ".lock", os.path.join(tmp, "replies.json"), {}
    with open(f) as fh:
        text = fh.read()
    for name in ("ana", "ben", "cho"):
        keyfile[name] = os.path.join(tmp, name + ".key")
        code, out = nolo("keygen", keyfile[name], "--as", "person:" + name, "--json")
        text = re.sub(rf'key "person:{name}" = "[0-9a-f]{{64}}"', json.loads(out)["declare"], text)
    with open(f, "w") as fh:
        fh.write(text)

    def run_live(replies):
        with open(script, "w") as fh:
            json.dump(replies, fh)
        return nolo("test", f, "--live", "--model-script", script)

    code, out = run_live([call("invoice", "INV-7"), call("wire", "INV-7")])
    check("two approvers: the wire stops and waits, 0 of 2", code == 1 and "(0 of 2 given)" in out, out)
    wire = json.loads(nolo("pending", f, "--json")[1])["waiting"][0]["id"]
    code, out = nolo("approve", f, wire[:12], "--as", "person:ana", "--key", keyfile["ana"])
    check("two approvers: after ana it still waits, 1 of 2", code == 0 and "1 of 2 approvals given; it still waits" in out, out)
    code, out = run_live([])
    check("two approvers: one signature does not let the run continue", code == 1 and "(1 of 2 given)" in out, out)
    code, out = nolo("approve", f, wire[:12], "--as", "person:ana", "--key", keyfile["ana"])
    check("two approvers: ana cannot be both", code == 1 and "already approved by this person" in out, out)
    with open(lock) as fh:
        one_signature = fh.read()
    code, out = nolo("approve", f, wire[:12], "--as", "person:ben", "--key", keyfile["ben"])
    check("two approvers: ben is the second", code == 0 and "Continue the run" in out, out)
    code, out = nolo("approve", f, wire[:12], "--as", "person:cho", "--key", keyfile["cho"])
    check("two approvers: a third is not needed", code == 1 and "already allowed" in out, out)
    code, out = run_live(['{"answer": "paid"}'])
    check("two approvers: the run continues and finishes", code == 0, out)
    code, out = nolo("test", f)
    check("two approvers: it replays with no model", code == 0 and "0 model call(s)" in out, out)
    code, out = nolo("audit", f)
    check("two approvers: the audit passes, 6 gate records", code == 0 and "6 gate record(s)" in out, out)
    with open(lock) as fh:
        good = fh.read()

    # A forger with the whole lock file and one real signature: copy ana's signed approval as the second one.
    spec = importlib.util.spec_from_file_location("gate_for_selftest_2", os.path.join(HERE, "..", "python", "level-3", "gate", "__init__.py"))
    g = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g)
    data = json.loads(one_signature)
    run = next(iter(data["agents"].values()))
    log = tuple(run["gate"])
    anas = log[-1]["entry"]
    forged = g._record.add(log, g._record.make("person:ben", "approve", anas["rule"], anas["when"], dict(anas["detail"])))
    run["gate"], run["head"] = list(forged), g._chain.head(forged)
    with open(lock, "w") as fh:
        json.dump(data, fh)
    code, out = nolo("audit", f)
    check("two approvers: ana's signature reused under ben's name fails the audit", code == 1 and "bad signature" in out, out)

    with open(lock, "w") as fh:
        fh.write(good)
    with open(f, "w") as fh:
        fh.write(text.replace("needs 2", "needs 3"))
    code, out = nolo("audit", f)
    check("two approvers: if the rule later wants three, the audit shows two were not enough", code == 1 and "not allowed" in out, out)
    with open(f, "w") as fh:
        fh.write(text.replace('"person:ana", "person:ben", "person:cho" needs 2', '"person:ana" needs 2'))
    code, out = nolo("test", f)
    check("a rule that asks for more approvers than it lists is refused", code == 1 and "needs 2 approvers and lists 1" in out, out)

# ---- the key file is written in the four steps (8 Dec 2026): a new file, synced, linked to the
# name, the folder synced. Until then the secret went straight into the key file, with no sync.
# nolo is started with a disk that is watched: each sync is written down, with whether the key
# file was there at that moment. No check here reads, compares or shows the key.
WATCHED = r"""
import os, runpy, stat, sys
keyfile, trace, code, real = sys.argv[1], sys.argv[2], int(sys.argv[3]), os.fsync

def fsync(fd):
    st, there = os.fstat(fd), os.path.exists(keyfile)
    with open(trace, "a") as fh:
        if stat.S_ISDIR(st.st_mode):
            fh.write("folder %s\n" % there)
        else:
            fh.write("file %s %o %d\n" % (there, stat.S_IMODE(st.st_mode), st.st_size))
    if code and stat.S_ISDIR(st.st_mode):
        raise OSError(code, os.strerror(code))
    return real(fd)

os.fsync = fsync
sys.argv = sys.argv[4:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def watched_keygen(folder, code=0):
    keyfile, trace = os.path.join(folder, "ana.key"), os.path.join(folder, "trace")
    r = subprocess.run([sys.executable, "-c", WATCHED, keyfile, trace, str(code)] + NOLO[1:] + ["keygen", keyfile, "--as", "person:ana"],
                       capture_output=True, text=True, timeout=60)
    seen = []
    if os.path.exists(trace):
        with open(trace) as fh:
            seen = fh.read().splitlines()
        os.remove(trace)
    return r.returncode, r.stdout + r.stderr, seen, keyfile


def key_shape(keyfile):
    with open(keyfile, "rb") as fh:
        raw = fh.read()
    return len(raw) == 65 and raw.endswith(b"\n") and all(c in b"0123456789abcdef" for c in raw[:64])


with tempfile.TemporaryDirectory() as tmp:
    code, out, seen, keyfile = watched_keygen(tmp)
    check("keygen syncs a new file of mode 600 holding the whole key before the key file is there, then the folder",
          code == 0 and seen == ["file False 600 65", "folder True"], f"{code} {seen}")
    check("the key file is whole, of mode 600, and alone in its folder",
          key_shape(keyfile) and oct(os.stat(keyfile).st_mode)[-3:] == "600" and os.listdir(tmp) == ["ana.key"], str(os.listdir(tmp)))
    before = os.stat(keyfile).st_ino, os.stat(keyfile).st_mtime_ns
    code, out, seen, keyfile = watched_keygen(tmp)
    check("a key file that exists is never replaced", code == 1 and "never overwritten" in out and seen == []
          and (os.stat(keyfile).st_ino, os.stat(keyfile).st_mtime_ns) == before and os.listdir(tmp) == ["ana.key"], out)

with tempfile.TemporaryDirectory() as tmp:
    code, out, seen, keyfile = watched_keygen(tmp, errno.EIO)
    check("when the folder sync fails no key is made, and nothing is left", code == 1 and "cannot make a key" in out
          and "the key file was removed" in out and "Traceback" not in out and os.listdir(tmp) == [], out + str(os.listdir(tmp)))
    code, out, seen, keyfile = watched_keygen(tmp, errno.EINVAL)
    check("a system that cannot sync a folder is passed in silence", code == 0 and key_shape(keyfile) and os.listdir(tmp) == ["ana.key"], str(code))

# A keygen that was killed leaves its own file, which holds the secret (7 Dec 2026: nothing removed
# it). The next keygen in that folder removes it, when its name says it was made on this host and
# pid namespace by a process that is gone. No check here reads or shows a key file.
KILLED = r"""
import os, runpy, signal, sys, threading, time
real = os.fsync

def fsync(fd):
    real(fd)
    # nolo runs its work in a thread of its own. A kill sent to the whole process (os.kill) let that thread go on
    # a step or two on macOS, so keygen linked the key file before it died (19 Dec 2026). The kill is sent to this
    # thread, and the thread waits for it, so nothing more runs.
    signal.pthread_kill(threading.get_ident(), signal.SIGKILL)
    while True:
        time.sleep(1)

os.fsync = fsync
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""

with tempfile.TemporaryDirectory() as tmp:
    r = subprocess.run([sys.executable, "-c", KILLED] + NOLO[1:] + ["keygen", os.path.join(tmp, "ana.key"), "--as", "person:ana"],
                       capture_output=True, text=True, timeout=60)
    left = os.listdir(tmp)
    parts = left[0].split(".") if len(left) == 1 else []
    check("a keygen killed after it synced its own file leaves that file, named <key file>.new.<pid>.<8 hex>.<tag>, of mode 600",
          r.returncode == -9 and r.stdout + r.stderr == "" and len(parts) == 6 and parts[:3] == ["ana", "key", "new"] and parts[3].isdigit()
          and len(parts[4]) == 8 and len(parts[5]) == 8 and oct(os.stat(os.path.join(tmp, left[0])).st_mode)[-3:] == "600"
          and os.path.getsize(os.path.join(tmp, left[0])) == 65, f"{r.returncode} {left}")
    dead, tag = (parts[3], parts[5]) if len(parts) == 6 else ("1", "0" * 8)
    kept = [f"bob.key.new.{os.getpid()}.abcdef12.{tag}",                              # of a process that is running (this one)
            f"ana.key.new.{dead}.abcdef12.{'0' * 8 if tag != '0' * 8 else '1' * 8}",  # made on another host or pid namespace
            f"ana.key.new.{dead}.abcdef12",                                           # named in the old way, with no tag
            f"ana.key.new.{'9' * 30}.abcdef12.{tag}",                                 # no pid of this system
            "notes.new.txt"]
    for name in kept:
        with open(os.path.join(tmp, name), "w") as fh:
            fh.write("not a key\n")
    folder = f"dir.new.{dead}.abcdef12.{tag}"
    os.mkdir(os.path.join(tmp, folder))
    code, out = nolo("keygen", os.path.join(tmp, "bob.key"), "--as", "person:bob", "--json")
    check("the next keygen in that folder removes it, and nothing else", code == 0 and key_shape(os.path.join(tmp, "bob.key"))
          and sorted(os.listdir(tmp)) == sorted(["bob.key", folder] + kept), f"{code} {sorted(os.listdir(tmp))}")
    stale = os.path.join(tmp, f"bob.key.new.{dead}.12345678.{tag}")
    os.link(os.path.join(tmp, "bob.key"), stale)
    code, out = nolo("keygen", os.path.join(tmp, "bob.key"), "--as", "person:bob")
    check("a keygen refused because the key file exists removes the leftovers all the same", code == 1 and "never overwritten" in out
          and not os.path.exists(stale) and key_shape(os.path.join(tmp, "bob.key")) and os.stat(os.path.join(tmp, "bob.key")).st_nlink == 1, out)

# What the approver reads is what the model asked for (25 Dec 2026: the arguments were printed as they
# were, so a call could take back its own line on the screen and write another payee there).
with tempfile.TemporaryDirectory() as tmp:
    path = os.path.join(tmp, "pay.nolo")
    with open(path, "w") as fh:
        fh.write('needs model\nbudget 9\nrule "wires" approval by "person:ana"\nfn wire(to, amount) = "sent"\n'
                 'tool wire = "Send a wire: payee, amount" under "wires"\n'
                 'agent pay(id) = "Pay" uses wire returns ["paid"] steps 4\ntest "one" = pay("INV-7") == "paid"\n')
    with open(os.path.join(tmp, "r.json"), "w") as fh:
        json.dump([json.dumps({"tool": "wire", "args": ["mallory\r\x1b[2Kwire(\"ACME", 25]})], fh)
    nolo("test", path, "--live", "--model-script", os.path.join(tmp, "r.json"))
    r = subprocess.run(NOLO + ["pending", path], capture_output=True)
    text = r.stdout.decode("utf-8")
    check("pending shows control characters in a call as escapes", "mallory\\u{D}\\u{1B}[2K" in text and "\r" not in text and "\x1b" not in text, repr(text))

print(f"{sum(checks)}/{len(checks)} checks passed")
sys.exit(0 if all(checks) else 1)
