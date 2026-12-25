#!/usr/bin/env python3
"""What the test runner says when a file cannot be run (added 25 Dec 2026). A bad escape or a file that
is not UTF-8 ended the whole run in a Python error, with no result for any file; after a law that
spent its step budget every later file failed for it; a file that broke while it was loaded was
reported as ok when another file had asked for it first; and two files that use each other gave
"unknown name". Run: python3 runner_selftest.py (exit 0 when every check holds)."""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FILES = {
    "endless": b"fn f(n) = f(n + 1)\nlaw ends(x: Int) = f(x) == 1\n",
    "after": b'let one = 1\ntest "one" = one == 1\n',
    "escape": b'test "bad" = "\\u{110000}" == "a"\n',
    "latin": b'test "caf\xe9" = true\n',
    "asks": b"use half\n",
    "half": b'let whole = 1\nlet bad = 1 / 0\ntest "never run" = 1 == 2\n',
    "left": b"use right\nfn l(x) = x\n",
    "right": b"use left\nfn r(x) = l(x)\n",
}
CHECKS = [
    (["endless", "after"], "after", None, "a file after one that spent its budget is run"),
    (["escape", "after"], "escape", "names no character", "a bad escape is an error of that file"),
    (["escape", "after"], "after", None, "and the next file is run"),
    (["latin", "after"], "latin", "utf-8", "a file that is not UTF-8 is an error of that file"),
    (["asks", "half"], "half", "division by zero", "a file that broke while another loaded it is not ok"),
    (["left"], "left", "used by a file it uses itself", "two files that use each other are told so"),
]
failed = 0
with tempfile.TemporaryDirectory() as tmp:
    for name, text in FILES.items():
        with open(os.path.join(tmp, name + ".lunna"), "wb") as fh:
            fh.write(text)
    for names, about, want, what in CHECKS:
        r = subprocess.run([sys.executable, "-B", os.path.join(HERE, "lunna.py"), "test", "--json"] + [os.path.join(tmp, n + ".lunna") for n in names],
                           capture_output=True, text=True, timeout=120)
        try:
            files = {os.path.basename(f["file"])[:-6]: f["failures"] for f in json.loads(r.stdout)["files"]}
            got = files[about]
        except (ValueError, KeyError):
            got = [{"message": (r.stdout + r.stderr).strip()[-120:]}]
        good = got == [] if want is None else len(got) == 1 and want in got[0]["message"]
        failed += not good
        print(("ok  " if good else "FAIL") + f" {what}: {got[0]['message'][:110] if got else 'no failure'}")
print(f"runner: {len(CHECKS) - failed} of {len(CHECKS)} hold")
sys.exit(1 if failed else 0)
