"""What the comparison scripts (scripts/*_diff.py) share: running a Lean driver, a TypeScript or Go
driver that speaks JSON, and a Rust example driver. Until 30 Nov 2026 each script carried its own
copy (26 identical copies of one function, 20 of another).
"""
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
RUST = os.path.join(ROOT, "implementations", "rust")


def lean_rows(driver, lines, keep_empty=True):
    """Run proofs/lean/diff/<driver>.lean on one case per line; its answer lines, one per case.
    Exits when Lean fails or does not answer every case."""
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/%s.lean" % driver], cwd=LEAN,
                         input="".join(l + "\n" for l in lines), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if (keep_empty or l) and not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(lines):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def run_json(cmd, cwd, payload):
    """Run a driver that reads JSON on standard input and writes JSON; exits when it fails."""
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(payload), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    for said in out.stderr.splitlines():
        if said.startswith("diff_clock_go:"):  # how sure the Go clock is of its answers
            print("   " + said)
    return json.loads(out.stdout)


def rust_example(crate, example, text, release=False):
    """Build the example driver `example` of the Rust crate `crate` and run it on `text`; what it printed.
    release: build it optimised, for a driver that checks signatures (about 2 s a case otherwise)."""
    build = subprocess.run(["cargo", "build", "-q", "--example", example, "-p", crate] + (["--release"] if release else []), cwd=RUST,
                           capture_output=True, text=True, timeout=1800)
    if build.returncode != 0:
        sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
    out = subprocess.run([os.path.join(RUST, "target", "release" if release else "debug", "examples", example)], input=text,
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("the Rust driver failed:\n" + out.stderr[-2000:])
    return out.stdout


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m  # a dataclass looks its module up by name
    spec.loader.exec_module(m)
    return m


def fresh_python(level, name):
    """The Python brick as a module of its own, not shared with anything that imported it: a clock
    can be put into it (scripts/diff_clock.py) without the rest of the program noticing."""
    return _load("uncode_diff_l%d_%s" % (level, name.replace("-", "_")),
                 os.path.join(ROOT, "implementations", "python", "level-%d" % level, name, "__init__.py"))


def lunna_model(level, name):
    """The functions of implementations/lunna/level-<level>/<name>.lunna: `lunna_model(1, "debounce")("run")`
    gives the lunna function `run`, callable from here. Lists are tuples, records are dicts."""
    lunna = _load("uncode_diff_lunna", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-%d" % level, name + ".lunna")).env

    def fn(function):
        def call(*args):
            lunna.STEPS[0] = 0
            return lunna.call(lunna.lookup(env, function, 0), list(args))
        return call
    return fn


def report(want, langs, lines, events, notes=None):
    """Say how many cases each language agrees on, show the first that differ, and exit 1 if any does.
    want: Lean's answers; langs: {language: its answers}; lines: the cases as Lean read them.
    An answer of None means the language was not given that case; the number left out is printed."""
    bad = 0
    for lang, got in langs.items():
        if len(got) != len(want):
            sys.exit("%s answered %d of %d cases" % (lang, len(got), len(want)))
        asked = [i for i in range(len(want)) if got[i] is not None]
        diffs = [i for i in asked if got[i] != want[i]]
        bad += len(diffs)
        left = len(want) - len(asked)
        extra = [x for x in ("%d events" % events if events else "", (notes or {}).get(lang, ""), "%d cases not given to it" % left if left else "") if x]
        print("%-14s %d of %d cases agree with the Lean definition%s" % (lang, len(asked) - len(diffs), len(asked), " (%s)" % "; ".join(extra) if extra else ""))
        for i in diffs[:4]:
            print("   case:", lines[i])
            print("   lean:", want[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)
