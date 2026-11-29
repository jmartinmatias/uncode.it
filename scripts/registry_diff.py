"""Compare the registry with its Lean definition, on random cases.

The registry's rules (proofs/lean/Uncode/Level7.lean: an invalid primitive changes nothing; a search
gives no deprecated entry, only entries that match and at most `max`, ranked by how many words match;
resolve gives a live entry of that name, in that language when asked; the dependents of a name are
exactly the live entries that compose from it, whatever order they were published in; a breaking
change is reported to each dependent, only when something is removed; deprecate is true exactly
when the name was there) are about `Uncode.L7`'s `rgPublish`, `rgFind`, `rgResolve`,
`rgDependents`, `rgBreaking` and `rgDeprecate`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/RegistryDiff.lean), beside the registry in Python, TypeScript and Go,
on random series of operations, and compares every answer. Not a proof that the code is right: a
check that they agree.

    python3 scripts/registry_diff.py [cases] [seed]   needs lean on PATH; node and go when present
"""
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    ops = []
    names = [1, 2, 3, 4, 5]
    tags = [7, 8, 9, 70, 80]  # w7 is part of w70: a search must match whole words
    asked = []  # searches asked before, asked again so that a stale cached answer shows
    for _ in range(rng.randint(2, 14)):
        r = rng.random()
        if r < 0.4:
            n = rng.choice(names + [0, 95]) if rng.random() < 0.1 else rng.choice(names)
            ops.append(["p", n, rng.randrange(2), rng.choice([0, 3, 7, 8, 9]) if rng.random() < 0.1 else rng.randrange(8),
                        rng.choices(names, k=rng.randint(0, 3)), rng.sample(tags, rng.randint(0, 2))])
        elif r < 0.58:
            if asked and rng.random() < 0.5:
                ops.append(rng.choice(asked))
            else:
                ops.append(["f"] + [rng.choice(["n%d" % rng.choice(names), "w%d" % rng.choice(tags)]) for _ in range(rng.randint(1, 3))])
                asked.append(ops[-1])
        elif r < 0.68:
            ops.append(["r", rng.choice(names), rng.choice(["-", 0, 1])])
        elif r < 0.76:
            gone = rng.choice(names)
            ops.append(["x", gone])
            if rng.random() < 0.6:  # what a deprecate must change: a search asked before, and resolve
                if asked:
                    ops.append(rng.choice(asked))
                ops.append(["r", gone, rng.choice(["-", 0, 1])])
        elif r < 0.84:
            ops.append(["k", rng.choice(names), rng.sample(names, rng.randint(0, 2))])
        elif r < 0.92:
            ops.append(["e", rng.choice(names)])
        else:
            ops.append([rng.choice(["l", "s"])])
    return {"max": rng.choice([1, 2, 3, 10]), "ops": ops}


def fmt_list(xs):
    return ".".join(map(str, xs)) or "-"


def lean_op(op):
    if op[0] == "p":
        return "p %d %d %d %s %s" % (op[1], op[2], op[3], fmt_list(op[4]), fmt_list(op[5]))
    if op[0] == "k":
        return "k %d %s" % (op[1], fmt_list(op[2]))
    return " ".join(map(str, op))


def lean_line(c):
    return "%d ; %s" % (c["max"], " ; ".join(lean_op(o) for o in c["ops"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/RegistryDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def name_of(n):
    """The name a test number stands for: 0 is empty, 90 and above have a ':'."""
    return "" if n == 0 else ("c:%d" % n if n >= 90 else "n%d" % n)


def num_of(name):
    return int(name[1:])


def run_python(cases, rm=None):
    if rm is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("registry_for_diff", os.path.join(ROOT, "implementations", "python", "level-7", "registry", "__init__.py"))
        rm = importlib.util.module_from_spec(spec)
        sys.modules["registry_for_diff"] = rm
        spec.loader.exec_module(rm)
    show = lambda e: "%d/%s" % (num_of(e.primitive.name), e.primitive.lang[1:])
    show_all = lambda es: ",".join(show(e) for e in es) or "-"
    show_nums = lambda xs: ",".join(str(num_of(x)) for x in xs) or "-"
    out = []
    for c in cases:
        reg = rm.registry(rm.RegistryConfig(max_results=c["max"]))
        said = []
        for op in c["ops"]:
            k = op[0]
            if k == "p":
                try:
                    reg.publish(rm.PrimitiveMetadata(name=name_of(op[1]), level=op[3], lang="L%d" % op[2],
                                                     composes_from=[name_of(d) for d in op[4]], tags=["w%d" % t for t in op[5]]))
                    said.append("ok")
                except ValueError:
                    said.append("bad")
            elif k == "f":
                said.append(show_all(reg.find(" ".join(op[1:]))))
            elif k == "r":
                e = reg.resolve(name_of(op[1]), None if op[2] == "-" else "L%d" % op[2])
                said.append(show(e) if e else "-")
            elif k == "x":
                said.append("true" if reg.deprecate(name_of(op[1])) else "false")
            elif k == "k":
                said.append(show_nums([b.dependent for b in reg.check_breaking(name_of(op[1]), [name_of(d) for d in op[2]])]))
            elif k == "e":
                said.append(show_nums(reg.dependents(name_of(op[1]))))
            elif k == "l":
                said.append(show_all(reg.list()))
            else:
                s = reg.status()
                said.append("%d %d %d" % (s.total_primitives, s.deprecated, s.total_dependencies))
        out.append(" ; ".join(said))
    return out


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "registry_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "registry_diff_go"), cases)
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d operations)" % (lang, n - len(diffs), n, ops))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
