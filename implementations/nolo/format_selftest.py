#!/usr/bin/env python3
"""`nolo format` and `nolo edit` leave a program meaning what it meant (added 25 Dec 2026). Each case
failed before: a carriage return written as an escape became a line end, a small decimal number made
the file impossible to format or edit, a rename rewrote words of an agent's goal, operations of a
wrong shape ended in a Python error, and formatting made every frozen body count as changed.
Run: python3 implementations/nolo/format_selftest.py (exit 0 when every check holds)."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NOLO = [sys.executable, "-B", os.path.join(HERE, "nolo.py")]
checks = []


def check(name, ok, detail=""):
    checks.append(ok)
    print(("ok   " if ok else "FAIL ") + name + ("" if ok else "\n     " + ascii(str(detail).strip()[-400:])))


def nolo(*args):
    r = subprocess.run(NOLO + list(args), capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def put(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def get(path):
    with open(path, encoding="utf-8", newline="") as fh:
        return fh.read()


with tempfile.TemporaryDirectory() as tmp:
    p = os.path.join(tmp, "a.lunna")
    put(p, 'let marks = "\\u{D}\\u{0}\\u{85}\\u{2028}\\u{202E}\\u{200B}é😀"\ntest  "marks" = codepoints(marks) == [13, 0, 133, 8232, 8238, 8203, 233, 128512]\n')
    nolo("format", p)
    code, out = nolo("test", p)
    check("a carriage return and other unseen characters keep their value", code == 0, out)
    check("they stay written as escapes, and visible ones as they are", '"\\u{D}\\u{0}\\u{85}\\u{2028}\\u{202E}\\u{200B}é😀"' in get(p), get(p))

    small = ["0.0000001", "0.000000123456789", "0.00001234567", "0.00000000000000000001", "0.1", "2.0", "1000000000000000000000000.0"]
    put(p, f"let xs  = [{', '.join(small)}]\n")
    code, out = nolo("format", p)
    check("a small decimal number can be formatted, and is written in full", code == 0 and all(x in get(p) for x in small[:6]), out)
    plain = "let xs = [2.1, 1234.56, 0.1, 1.7976931348623157, 0.00012, 99.99]\n"
    put(p, plain)
    code, out = nolo("format", p)
    check("an ordinary decimal number is left as it was typed", code == 0 and get(p) == plain, get(p))
    check("a file that is formatted is in the standard layout", nolo("format", "--check", p)[0] == 0)

    p = os.path.join(tmp, "b.nolo")
    put(p, 'needs model\nbudget 3\nfn look(id) = "ok"\ntool look = "Look"\n'
           'agent decide(id) = "Say what it uses and returns in one word" uses look returns ["x", "a\\rb"] steps 3\n')
    code, out = nolo("edit", p, '{"op": "rename", "from": "look", "to": "find"}')
    check("a rename leaves the goal of an agent as it was", code == 0 and '= "Say what it uses and returns in one word" uses find returns ["x", "a\\rb"] steps 3' in get(p), out + get(p))
    before = get(p)
    odd = ["[1]", "null", '"x"', '{"op": "add", "text": 5}', '{"op": "rename", "from": ["a"], "to": "b"}', '{"op": 1}', '{"op": "remove", "kind": {}, "name": "a"}']
    outs = [nolo("edit", p, o) for o in odd]
    check("operations of a wrong shape are an error that says so", all(c == 1 and o.startswith("error: operation 1:") for c, o in outs) and get(p) == before, outs)

    p, script = os.path.join(tmp, "c.nolo"), os.path.join(tmp, "r.json")
    put(p, 'needs model\nintent add(a,b) = "a and  b"\nexample add(1,2)==3\n')
    put(script, json.dumps(["fn add(a, b) = a + b"]))
    nolo("build", p, "--model-script", script)
    nolo("format", p)
    code, out = nolo("test", p)
    check("formatting a file keeps its frozen bodies", code == 0 and "add(a, b)" in get(p) and "1 tests" in out, out)
    put(p, get(p).replace("add(1, 2) == 3", "add(1, 2) == 4"))
    code, out = nolo("test", p)
    check("a changed example still asks for a new build", code == 1 and "run nolo build" in out, out)

print(f"format: {sum(checks)} of {len(checks)} hold")
sys.exit(0 if all(checks) else 1)
