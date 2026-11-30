"""Compare the keeper's slips (asking from another machine) with their Lean definition, on random cases.

One machine keeps the log; the others write request slips into a shared inbox folder, and the
keeper takes them in (`ingest`). The rules about that (proofs/lean/Uncode/Level4.lean: every slip
taken once, in order, only appended, the same slip again changes nothing) are about
`Uncode.L4.kIngest`. This runs that very definition, through Lean's interpreter
(proofs/lean/diff/SlipsDiff.lean), beside `submit` and `ingest` in Python, TypeScript and Go, on
real folders and log files, and checks that after every ingest the log holds the same slips in the
same order. Then a mixed run: each slip is written, and each ingest made, by a language picked at
random among Python and Go, on the same inbox and log, as machines in two languages would.
Not a proof that the code is right: a check that the code and the definition agree on every case tried.

    python3 scripts/slips_diff.py [cases] [seed]        needs lean on PATH; node and go when present

A case: up to twelve steps, each "write slip k" (k from 0 to 5; the same k is the same slip, so
it may be written again before or after it was taken in) or "ingest".
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

from diff_common import rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
RULES = {"free": {"approval": False}}
AT = "2026-11-29T10:00:00Z"


def keeper():
    import importlib.util
    spec = importlib.util.spec_from_file_location("keeper_slips", os.path.join(ROOT, "implementations", "python", "level-4", "keeper", "__init__.py"))
    k = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(k)
    return k


def run_models(lines, cases):
    """The Rust and lunna keepers touch no file: they are the model of taking slips in. Each is run
    on the same inboxes as the Lean definition (added 30 Nov 2026)."""
    out = {}

    def shaped(rows):
        return [row if "i" in c else [] for c, row in zip(cases, rows)]
    if shutil.which("cargo"):
        p_text = rust_example("uncode-level4", "slips_diff", "".join(l + "\n" for l in lines))
        out["rust (model)"] = shaped([l.split(" ") for l in p_text.split("\n")[:len(lines)]])
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_sl", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    k_ingest = lunna.lookup(lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-4", "keeper.lunna")).env, "k_ingest", 0)
    rows = []
    for line in lines:
        log, row = (), []
        for batch in line.split("|"):
            lunna.STEPS[0] = 0
            log = lunna.call(k_ingest, [log, tuple(int(x) for x in batch.split())])
            row.append(",".join(str(int(x)) for x in log) or "-")
        rows.append(row)
    out["lunna (model)"] = shaped(rows)
    return out


def slip_of(k):
    """Slip k, the same in every language."""
    return {"who": "agent:%d" % k, "what": "job %d" % k, "rule": "free", "data": {"k": k}, "asked_at": AT}


def some_case(rng):
    return ["i" if rng.random() < 0.3 else "s%d" % rng.randint(0, 5) for _ in range(rng.randint(1, 12))]


def lean_inputs(case, name_of):
    """What the inbox holds at each ingest, in the order the code reads it (by file name)."""
    batches, inbox = [], set()
    for op in case:
        if op == "i":
            batches.append(sorted(inbox, key=name_of))
            inbox = set()
        else:
            inbox.add(int(op[1:]))
    return " | ".join(" ".join(map(str, b)) for b in batches)


def run_lean(lines):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/SlipsDiff.lean"], cwd=LEAN,
                         input="".join(l + "\n" for l in lines), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(lines):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [r.split(" ") if r else [] for r in rows]


def taken(k, path, by_id):
    """The slips in the log, in order, as their numbers."""
    return ",".join(str(by_id[q["data"]["slip"]]) for q in k.requests(path, RULES)) or "-"


def run_python(k, cases, work, by_id):
    answers = []
    for n, case in enumerate(cases):
        path, inbox = os.path.join(work, "py-%d.json" % n), os.path.join(work, "py-%d-inbox" % n)
        k.init(path)
        out = []
        for op in case:
            if op == "i":
                k.ingest(path, RULES, inbox)
                out.append(taken(k, path, by_id))
            else:
                s = slip_of(int(op[1:]))
                k.submit(inbox, s["who"], s["what"], s["rule"], s["data"], at=AT)
        answers.append(out)
    return answers


def run_other(cmd, cwd, payload):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(payload), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261129
    rng = random.Random(seed)
    k = keeper()
    ids = {i: k._slip_id(slip_of(i)) for i in range(6)}
    by_id = {v: i for i, v in ids.items()}
    name_of = lambda i: ids[i][:16]
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean([lean_inputs(c, name_of) for c in cases])
    lean = [row if "i" in c else [] for c, row in zip(cases, lean)]  # a case with no ingest has nothing to compare
    work = tempfile.mkdtemp(prefix="slips-diff-")
    problems = []
    try:
        langs = {"python": run_python(k, cases, work, by_id)}
        payload = {"work": work, "cases": cases, "at": AT}
        gobin = None
        if shutil.which("go"):
            gobin = os.path.join(work, "slips-go")
            subprocess.run(["go", "build", "-o", gobin, "."], cwd=os.path.join(ROOT, "scripts", "slips_diff_go"), check=True)
            got = run_other([gobin], ROOT, payload)
            langs["go"] = [[",".join(str(by_id[s]) for s in row) or "-" for row in c] for c in got["logs"]]
            if got["ids"] != [ids[i] for i in range(6)]:
                problems.append("Go names slips differently from Python: %s" % got["ids"][:2])
        if shutil.which("node"):
            got = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "slips_diff_ts.ts")], ROOT, payload)
            langs["typescript"] = [[",".join(str(by_id[s]) for s in row) or "-" for row in c] for c in got["logs"]]
            if got["ids"] != [ids[i] for i in range(6)]:
                problems.append("TypeScript names slips differently from Python: %s" % got["ids"][:2])
        langs.update(run_models([lean_inputs(c, name_of) for c in cases], cases))
        events = sum(len(c) for c in cases)
        for lang, rows in langs.items():
            diffs = [i for i in range(n) if rows[i] != lean[i]]
            print("%-14s %d of %d cases agree with the Lean definition (%d steps)" % (lang, n - len(diffs), n, events))
            for i in diffs[:4]:
                print("   case:", " ".join(cases[i]))
                print("   lean:", " ".join(lean[i]))
                print("   %s:" % lang, " ".join(rows[i]))
            if diffs:
                problems.append("%s disagrees on %d cases" % (lang, len(diffs)))
        # mixed: Python and Go take turns at random, on the same inbox and log
        if gobin:
            mixed, agree = cases[: min(60, n)], 0
            for m, case in enumerate(mixed):
                path, inbox = os.path.join(work, "mix-%d.json" % m), os.path.join(work, "mix-%d-inbox" % m)
                k.init(path)
                row = []
                for op in case:
                    lang = rng.choice(["python", "go"])
                    if lang == "go":
                        subprocess.run([gobin, "op", path, inbox, op], check=True)
                    elif op == "i":
                        k.ingest(path, RULES, inbox)
                    else:
                        s = slip_of(int(op[1:]))
                        k.submit(inbox, s["who"], s["what"], s["rule"], s["data"], at=AT)
                    if op == "i":
                        row.append(taken(k, path, by_id))
                agree += row == lean[m]
            print("mixed      %d of %d cases agree: slips written and taken in by Python and Go in turn, on one inbox and log" % (agree, len(mixed)))
            if agree != len(mixed):
                problems.append("the mixed run disagrees")
    finally:
        shutil.rmtree(work, ignore_errors=True)
    for p in problems:
        print("PROBLEM:", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
