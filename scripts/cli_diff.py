"""Compare the cli-tool's command line parser with its Lean definition, on random command lines.

The cli-tool's rules (proofs/lean/Uncode/Level5.lean: after `--` every token is an argument; an
unknown option is a usage error; `--name=value` is `--name value`; the command is the longest path;
the handler runs only with options that belong to the path and every required one; exit 2 is a
usage error and nothing else, 1 a handler that failed, 0 one that succeeded or the help) are about
`Uncode.L5.cRun`. This runs that definition, through Lean's interpreter (proofs/lean/diff/CliDiff.lean),
beside the cli-tool in Python, TypeScript and Go, with the same command tree and options, on random
command lines, and compares what each made of the line: the help, a usage error, or the command it
ran, with which options and arguments, and its exit code. The models of the rules in Rust and lunna
answer the same lines (they run no handler: the exit code is the model's, the handler failing on
`boom`). The Rust model takes the line as it is. The lunna model works on tokens already told
apart, because lunna cannot cut a text into a name and a value: this script tells each token apart
(`classify`, after Lean's `cClassify`) and the lunna model does the rest, so for lunna the telling
apart itself is not compared. Not a proof that the code is right: a check that they agree.

    python3 scripts/cli_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import asyncio
import os
import random
import shutil
import subprocess
import sys

from diff_common import run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
WORDS = ["q", "z", "boom", "-", "7", "a", "b", "c", "d"]
GLOBAL = ["--v", "-v", "--o", "-o", "--o=k", "--o="]
SCOPED = {"a": ["--x", "-x"], "b": ["--y", "-y", "--y=2", "--w=1"], "d": ["--r", "-r", "--r=3"]}
ODD = ["--o=a=b", "--y=2=3", "--v=1", "--x=1", "--q", "-q", "-abc", "--", "--help", "-h", "--r", "--y", "-x"]


def some_case(rng):
    path = rng.choice([["a"], ["a", "b"], ["a", "b", "c"], ["d"], ["d"], ["b"], []])
    line = list(path)
    usable = GLOBAL + [o for cmd in path for o in SCOPED.get(cmd, [])]
    if "d" in path and rng.random() < 0.7:
        line += [rng.choice(["--r", "-r"]), rng.choice(WORDS[:5])]
    if "b" in path and rng.random() < 0.7:
        line += [rng.choice(["--w", "-w"]), rng.choice(WORDS[:5])]
    for _ in range(rng.randint(0, 5)):
        r = rng.random()
        if r < 0.4:
            line.append(rng.choice(WORDS))
        elif r < 0.88:
            o = rng.choice(usable)
            line.append(o)
            if o in ("--o", "-o", "--y", "-y", "--r", "-r", "--w", "-w") and rng.random() < 0.85:
                line.append(rng.choice(WORDS[:5]))
        else:
            line.append(rng.choice(ODD))
    if rng.random() < 0.25:
        rng.shuffle(line)
    return line


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/CliDiff.lean"], cwd=LEAN,
                         input="".join(" ".join(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def said(exit_code, path, opts, args):
    # The options in the order of the table: v, o, x, y, r, w.
    return "%d %s [%s] [%s]" % (exit_code, ".".join(path), ",".join("%s=%s" % (k, opts[k]) for k in "voxyrw" if k in opts), ",".join(args))


def run_python(cases, cm=None):
    if cm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("cli_for_diff", os.path.join(ROOT, "implementations", "python", "level-5", "cli-tool", "__init__.py"))
        cm = importlib.util.module_from_spec(spec)
        sys.modules["cli_for_diff"] = cm
        spec.loader.exec_module(cm)
    O = cm.OptionConfig
    seen = {}

    def handler(path):
        def h(args, ctx):
            opts = {}
            for k in ("v", "o", "x", "y", "r", "w"):
                v = getattr(args, k, None)
                if v is True:
                    opts[k] = "true"
                elif v not in (None, False):
                    opts[k] = v
            seen["ran"] = (path, opts, list(ctx.arguments))
            if "boom" in ctx.arguments:
                raise RuntimeError("boom")
            return "done"
        return h
    c_cmd = cm.CommandConfig(name="c", handler=handler(["a", "b", "c"]))
    b_cmd = cm.CommandConfig(name="b", handler=handler(["a", "b"]), options=[O(name="--y", short="-y"), O(name="--w", short="-w", required=True)], subcommands=[c_cmd])
    a_cmd = cm.CommandConfig(name="a", handler=handler(["a"]), options=[O(name="--x", short="-x", action="store_true")], subcommands=[b_cmd])
    d_cmd = cm.CommandConfig(name="d", handler=handler(["d"]), options=[O(name="--r", short="-r", required=True)])
    cli = cm.cli_tool(cm.CLIConfig(name="t", commands=[a_cmd, d_cmd],
                                   global_options=[O(name="--v", short="-v", action="store_true"), O(name="--o", short="-o")]))
    out = []
    for argv in cases:
        seen.clear()
        r = asyncio.run(cli.run(list(argv)))
        if "ran" in seen:
            out.append(said(r["exit_code"], *seen["ran"]))
        elif r["exit_code"] == 0:
            out.append("help")
        elif r["exit_code"] == 2:
            out.append("usage")
        else:
            out.append("? exit %d: %s" % (r["exit_code"], r["output"]))
    return out


def lunna_model(level, name):
    """The lunna interpreter and a way to call the functions of one lunna model by name."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_for_diff", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    sys.setrecursionlimit(100000)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", level, name + ".lunna")).env

    def fn(f):
        def go(*args):
            lunna.STEPS[0] = 0
            return lunna.call(lunna.lookup(env, f, 0), list(args))
        return go
    return fn


NAMES = "voxyrw"  # the options, in the order of the Lean driver's table; long and short names are the same
CMDS = ["a", "b", "c", "d"]


def classify(s):
    """What a token is where an option may stand (Lean cClassify), for the lunna model, which takes tokens told apart."""
    if s == "--":
        return {"kind": "dd", "text": s}
    if s in ("--help", "-h"):
        return {"kind": "help", "text": s}
    if s.startswith("--"):
        name, eq, value = s[2:].partition("=")
        if name in NAMES and len(name) == 1:
            return {"kind": "opt", "o": NAMES.index(name), "text": s, "v": value if eq else None}
        return {"kind": "unknown", "text": s}
    if s.startswith("-") and s != "-":
        if s[1:] in NAMES and len(s) == 2:
            return {"kind": "opt", "o": NAMES.index(s[1:]), "text": s, "v": None}
        return {"kind": "unknown", "text": s}
    return {"kind": "word", "text": s}


def run_models(cases):
    """The Rust and lunna cli-tools are the model of the rules: no handler is run."""
    out = {}
    if shutil.which("cargo"):
        out["rust (model)"] = rust_example("uncode-level5", "cli_diff", "".join(" ".join(c) + "\n" for c in cases)).split("\n")[:len(cases)]
    fn = lunna_model("level-5", "cli_tool")
    run, exit_of = fn("run"), fn("exit_of")
    opt = lambda flag, scope, required: {"flag": flag, "scope": scope, "required": required}
    cfg = {"opts": (opt(True, None, False), opt(False, None, False), opt(True, 0, False), opt(False, 1, False),
                    opt(False, 3, True), opt(False, 1, True)),
           "cmds": ({"name": "a", "parent": None}, {"name": "b", "parent": 0}, {"name": "c", "parent": 1}, {"name": "d", "parent": None})}
    rows = []
    for argv in cases:
        r = run(cfg, tuple(classify(s) for s in argv))
        if r["out"] != "ran":
            rows.append(r["out"])
            continue
        opts = {NAMES[g["o"]]: g["v"] for g in r["given"]}  # the last value given wins
        rows.append(said(exit_of(r), [CMDS[k] for k in r["path"]], opts, r["args"]))
    out["lunna (model)"] = rows
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "cli_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "cli_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    kinds = {}
    for r in lean:
        k = r if r in ("help", "usage") else "exit " + r[0]
        kinds[k] = kinds.get(k, 0) + 1
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        note = "; tokens told apart by this script, not by the model" if lang == "lunna (model)" else ""
        print("%-14s %d of %d command lines agree with the Lean definition (%s%s)" % (lang, n - len(diffs), n, ", ".join("%s %d" % kv for kv in sorted(kinds.items())), note))
        for i in diffs[:4]:
            print("   line:", " ".join(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
