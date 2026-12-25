"""What the comparison scripts (scripts/*_diff.py) share: reading [cases] [seed], loading a Python
brick or a lunna model, running a Lean driver, the TypeScript and Go drivers that speak JSON and a
Rust example driver, and saying where the answers differ. Until 30 Nov 2026 each script carried its
own copy (26 identical copies of one function, 20 of another).
"""
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
RUST = os.path.join(ROOT, "implementations", "rust")
LUNNA = os.path.join(ROOT, "implementations", "lunna")


def arguments(cases, seed):
    """[cases] [seed] of the command line, words that start with -- left out: how many cases to make
    and the random source to make them with."""
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    return int(words[0]) if words else cases, random.Random(int(words[1]) if len(words) > 1 else seed)


def load_file(path):
    """A fresh copy of the Python module in the file `path`."""
    name = "diff_" + "".join(c if c.isalnum() else "_" for c in os.path.relpath(path, ROOT))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look themselves up by module name
    spec.loader.exec_module(module)
    return module


def python_brick(level, name):
    """A fresh copy of the Python brick `name` of that level."""
    return load_file(os.path.join(ROOT, "implementations", "python", "level-%d" % level, name, "__init__.py"))


def lunna_interpreter():
    return load_file(os.path.join(LUNNA, "lunna.py"))


def lunna_model(level, name):
    """The functions of one lunna model by name: lunna_model(3, "store")("s_undo")(history). Each
    call has the whole step budget."""
    lunna = lunna_interpreter()
    env = lunna.load(os.path.join(LUNNA, "level-%d" % level, name + ".lunna")).env

    def fn(f):
        def go(*args):
            lunna.STEPS[0] = 0
            limit = sys.getrecursionlimit()
            sys.setrecursionlimit(100000)  # for lunna only: a Python brick that recurses too deep must still fail
            try:
                return lunna.call(lunna.lookup(env, f, 0), list(args))
            finally:
                sys.setrecursionlimit(limit)
        return go
    fn.lunna, fn.env = lunna, env  # for a script that needs the interpreter itself, or its LunnaError
    return fn


def lean_rows(driver, lines):
    """Run proofs/lean/diff/<driver>.lean on one case per line; its answer lines, one per case.
    Exits when Lean fails or does not answer every case."""
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/%s.lean" % driver], cwd=LEAN,
                         input="".join(l + "\n" for l in lines), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(lines):
        sys.exit("lean did not answer every case:\n" + (out.stdout + out.stderr)[-2000:])
    return rows


def run_json(cmd, cwd, payload, env=None):
    """Run a driver that reads JSON on standard input and writes JSON; exits when it fails.
    env: variables to set beside the ones there are."""
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(payload), capture_output=True, text=True, timeout=1800,
                         env={**os.environ, **(env or {})})
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    for said in out.stderr.splitlines():
        if said.startswith("diff_clock_go:"):  # how sure the Go clock is of its answers
            print("   " + said)
    return json.loads(out.stdout)


def run_ts(driver, payload, env=None):
    return run_json(["npx", "tsx", os.path.join(ROOT, "scripts", driver + "_ts.ts")], ROOT, payload, env)


def run_go(driver, payload, env=None, words=()):
    return run_json(["go", "run", ".", *words], os.path.join(ROOT, "scripts", driver + "_go"), payload, env)


def other_languages(name, payload, env=None):
    """What scripts/<name>_diff_ts.ts and scripts/<name>_diff_go answer to `payload`, by language.
    A language whose tool is not on this machine is left out."""
    out = {}
    if shutil.which("node"):
        out["typescript"] = run_ts(name + "_diff", payload, env)
    if shutil.which("go"):
        out["go"] = run_go(name + "_diff", payload, env)
    return out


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


def rust_rows(level, name, lines, release=False):
    """The answers of the Rust driver <name>_diff of that level, one line per case; None without cargo."""
    if not shutil.which("cargo"):
        return None
    rows = rust_example("uncode-level%d" % level, name + "_diff", "".join(l + "\n" for l in lines), release).split("\n")[:-1]
    if len(rows) != len(lines):
        sys.exit("the Rust driver %s_diff did not answer every case" % name)
    return rows


def report(langs, lean, case, note="", first=4, of="cases", label="case:", skipped=False):
    """Say for each language how many answers are the Lean definition's, show the first that are not,
    and return how many are not. langs: {language: answers}; case(i): case i as text. lean and note
    may be functions of the language, for one that is compared on less or on more than the others.
    skipped: an answer of None says that the language was not given that case; how many is printed."""
    words = lambda row: row if isinstance(row, str) else " ".join(row)
    bad = 0
    for lang, got in langs.items():
        want = lean(lang) if callable(lean) else lean
        said = note(lang) if callable(note) else note
        if len(got) != len(want):
            sys.exit("%s gave %d answers for %d %s" % (lang, len(got), len(want), of))
        asked = [i for i in range(len(want)) if not (skipped and got[i] is None)]
        if len(asked) < len(want):
            said = "; ".join(filter(None, [said, "%d %s not given to it" % (len(want) - len(asked), of)]))
        diffs = [i for i in asked if got[i] != want[i]]
        bad += len(diffs)
        print("%-14s %d of %d %s agree with the Lean definition%s" % (lang, len(asked) - len(diffs), len(asked), of, " (%s)" % said if said else ""))
        for i in diffs[:first]:
            print("   " + label, case(i))
            print("   lean:", words(want[i]))
            print("   %s:" % lang, words(got[i]))
    return bad
