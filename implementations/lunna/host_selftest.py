#!/usr/bin/env python3
"""A Python error inside a function a host program adds (nolo's ask and agents) is reported as a
fault of that program, not as "X cannot take ...", which blames the caller (added 30 Nov 2026: the
old message hid two faults in nolo). lunna's own built-ins keep "cannot take".
Run: python3 host_selftest.py (exit 0 when every check holds)."""
import importlib.util
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("lunna", os.path.join(HERE, "lunna.py"))
lunna = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lunna)


def said(f, args):
    try:
        lunna.call(f, args)
        return ""
    except lunna.LunnaError as err:
        return str(err)


def broken(x):
    return {}["missing"]


def refuses(x):
    raise lunna.LunnaError("agent a: no recorded run")


def while_loading():
    """nolo's agents find the names of their file in MODULES, also when a top-level `let` calls one."""
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "a.lunna")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("let one = 1\nlet two = plus(1)\n")
        lunna.BUILTINS["plus"] = lunna.Builtin(lambda x: lunna.MODULES[os.path.abspath(path)].env["one"] + x, 1, "plus", host=True)
        try:
            return f"two is {lunna.load(path).env['two']}"
        except lunna.LunnaError as err:
            return str(err)
        finally:
            del lunna.BUILTINS["plus"]


CHECKS = [
    ("a host function's Python error is an internal error", said(lunna.Builtin(broken, 1, "agent_a", host=True), [1]),
     "agent_a: internal error (KeyError"),
    ("a host function's own lunna error passes through", said(lunna.Builtin(refuses, 1, "agent_a", host=True), [1]), "agent a: no recorded run"),
    ("a built-in given the wrong kind still says so", said(lunna.BUILTINS["len"], [1.5]), "len cannot take number"),
    ("a host function sees the names of a file that is still being loaded", while_loading(), "two is 2"),
]
failed = 0
for name, got, want in CHECKS:
    good = got.startswith(want)
    failed += not good
    print(("ok  " if good else "FAIL") + f" {name}: {got[:90]}")
print(f"host: {len(CHECKS) - failed} of {len(CHECKS)} hold")
sys.exit(1 if failed else 0)
