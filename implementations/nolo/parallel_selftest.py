#!/usr/bin/env python3
"""Self-test of two nolo commands on one file at the same time (added 25 Dec 2026). A save used to
write the whole lock file as its own command knew it: an approval given while a run was busy was
lost, and two runs started after one approval both carried the effect out, under one request id.
Nothing here depends on timing: the model of the busy run is a command that itself runs the other
nolo command before it answers. Run: python3 implementations/nolo/parallel_selftest.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOLO = [sys.executable, "-B", os.path.join(HERE, "nolo.py")]
PROGRAM = """needs model
needs effects
budget 9
rule "free" free
rule "wires" approval by "person:ana"
fn look(id) = id
tool look = "Look" under "free"
fn wire(id) = {order: id}
effect wire = "Send a wire" under "wires" runs "cat >> sent.txt; echo >> sent.txt; echo ok"
agent slow(id) = "Slow" uses look returns ["ok"] steps 2
agent pay(id) = "Pay" uses wire returns ["paid"] steps 4
test "one" = slow("S") == "ok"
test "two" = pay("A") == "paid"
"""
# The model: while the agent slow is asked, it runs the command in MEANWHILE, once; then it answers.
MODEL = """import os, subprocess, sys
prompt, other = sys.stdin.read(), os.environ.pop("MEANWHILE", "")
if "agent slow" in prompt:
    if other:
        subprocess.run(other, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print('{"answer": "ok"}')
else:
    print('{"answer": "paid"}' if "returned" in prompt else '{"tool": "wire", "args": ["A"]}')
"""
checks = []


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + str(detail).strip()[:700]))


with tempfile.TemporaryDirectory() as tmp:
    path, model, sent = (os.path.join(tmp, x) for x in ("pay.nolo", "model.py", "sent.txt"))
    for name, text in ((path, PROGRAM), (model, MODEL)):
        with open(name, "w", encoding="utf-8") as fh:
            fh.write(text)
    say = f'"{sys.executable}" "{model}"'
    live = ["test", path, "--live", "--allow-effects", "--model-cmd", say]
    line = " ".join(f'"{x}"' for x in NOLO)

    def nolo(*args, meanwhile=""):
        r = subprocess.run(NOLO + list(args), capture_output=True, text=True, timeout=120, env=dict(os.environ, MEANWHILE=meanwhile))
        return r.returncode, r.stdout + r.stderr

    def forget_slow():
        with open(path + ".lock", encoding="utf-8") as fh:
            lock = json.load(fh)
        lock["agents"] = {k: r for k, r in lock["agents"].items() if r["agent"] != "slow"}
        with open(path + ".lock", "w", encoding="utf-8") as fh:
            json.dump(lock, fh)

    def waiting():
        return json.loads(nolo("pending", path, "--json")[1])["waiting"]

    nolo(*live)
    rid = waiting()[0]["id"]
    forget_slow()
    code, out = nolo(*live, meanwhile=f'{line} approve "{path}" {rid} --as person:ana')
    check("an approval given while a run is busy is kept", [w["standing"] for w in waiting()] == ["allowed"], (out, waiting()))

    if [w["standing"] for w in waiting()] == ["waiting"]:
        nolo("approve", path, rid, "--as", "person:ana")
    forget_slow()
    code, out = nolo(*live, meanwhile=f'{line} test "{path}" --live --allow-effects --model-cmd \'{say}\'')
    with open(sent, encoding="utf-8") as fh:
        lines = fh.read().split("\n")[:-1]
    check("two runs after one approval: the effect is carried out once", len(lines) == 1, lines)
    check("and the later run says why it stopped", code == 1 and "another nolo changed" in out, out)
    code, out = nolo("test", path)
    check("the record of the run that carried it out stands", code == 0, out)
    code, out = nolo("audit", path)
    check("and passes the audit", code == 0, out)

# The times in a record are whole seconds, so two runs started together write the same "started",
# letter for letter. Only the run that wrote it first may go on to the command.
with tempfile.TemporaryDirectory() as tmp:
    spec = importlib.util.spec_from_file_location("nolo", os.path.join(HERE, "nolo.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    path = os.path.join(tmp, "pay.nolo")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(PROGRAM)
    pair, said = [mod.Source(path), mod.Source(path)], []
    for src in pair:
        src.lock["agents"]["k"] = {"agent": "pay", "inputs": ["A"], "replies": [], "log": [], "status": "started",
                                   "waiting": {"id": "0" * 64, "what": "wire(\"A\")", "rule": "wires"}}
        try:
            src.save()
            said.append("written")
        except mod.LunnaError as err:
            said.append(str(err))
    check("two equal starts of one second: only the first is written", said[0] == "written" and "another nolo changed" in said[1], said)

print(f"parallel: {sum(checks)} of {len(checks)} hold")
sys.exit(0 if all(checks) else 1)
