"""Compare the registry with its Lean definition, on random cases.

The registry's rules (proofs/lean/Uncode/Level7.lean: an invalid primitive changes nothing; a search
gives no deprecated entry, only entries that score and at most `max`, best first with ties in the
order of publishing, where a word weighs by how rare it is and twice in a name, and matches a word
that is equal or has the same first five characters;
resolve gives a live entry of that name, in that language when asked; the dependents of a name are
exactly the live entries that compose from it, whatever order they were published in; a breaking
change is reported to each dependent, only when something is removed; deprecate is true exactly
when the name was there) are about `Uncode.L7`'s `rgPublish`, `rgFind`, `rgResolve`,
`rgDependents`, `rgBreaking` and `rgDeprecate`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/RegistryDiff.lean), beside the registry in Python, TypeScript and Go,
on random series of operations, and compares every answer. The Rust and lunna registries are models
of the catalog (pure functions; names, languages and words are numbers, as in the Lean model): they
answer every operation of every case. A word is a number and its characters are its decimal digits:
in Python, TypeScript and Go the name 1234561 is the text "1234561", so the code's own cutting and
matching of words is what is compared. Not a proof that the code is right: a check that they agree.

    python3 scripts/registry_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


# Names and tags are words, and a word's characters are its digits. 1234561, 1234562 and 1234571 have
# the same first five characters and match each other; 1234611 has four in common with them and
# matches none; 3 is the start of 31 and too short to match it. Among the tags: 7 is part of 70
# (short words match whole words only), 12345 has five characters and matches the three names, 1234
# has four and matches nothing else, 1234699 matches the name 1234611, 1234561 is a name (a word in
# a name counts twice), 88888 and 888889 match each other and 8888 neither.
NAMES = [1234561, 1234562, 1234571, 1234611, 31, 3]
TAGS = [7, 70, 12345, 1234, 1234699, 1234561, 88888, 888889, 8888]


def some_case(rng):
    ops = []
    names, tags, asks = NAMES, TAGS, NAMES + TAGS + [123456, 99]
    asked = []  # searches asked before, asked again so that a stale cached answer shows

    def fresh():
        words = [rng.choice(asks) for _ in range(rng.randint(1, 4))]
        if rng.random() < 0.25:  # a word asked twice counts once
            words.insert(rng.randrange(len(words) + 1), rng.choice(words))
        return ["f"] + words
    for _ in range(rng.randint(2, 18)):
        r = rng.random()
        if r < 0.4:
            n = rng.choice(names + [0, 95]) if rng.random() < 0.1 else rng.choice(names)
            ops.append(["p", n, rng.randrange(2), rng.choice([0, 7, 8, 10, 11, 12]) if rng.random() < 0.15 else rng.randrange(11),
                        rng.choices(names, k=rng.randint(0, 3)), rng.sample(tags, rng.randint(0, 2))])
        elif r < 0.58:
            if asked and rng.random() < 0.5:
                ops.append(rng.choice(asked))
            else:
                ops.append(fresh())
                asked.append(ops[-1])
        elif r < 0.68:
            ops.append(["r", rng.choice(names), rng.choice(["-", 0, 1])])
        elif r < 0.76:
            gone = rng.choice(names)
            ops.append(["x", gone])
            if rng.random() < 0.6:  # what a deprecate must change: a search asked before, and resolve
                if asked:
                    ops.append(rng.choice(asked))
                # the deprecated entry no longer counts among the live ones, so the weights change
                ops.append(fresh())
                asked.append(ops[-1])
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
    return lean_rows("RegistryDiff", [lean_line(c) for c in cases])


def name_of(n):
    """The name a test number stands for: 0 is empty, 90 to 99 have a ':'."""
    return "" if n == 0 else ("c:%d" % n if 90 <= n < 100 else str(n))


def num_of(name):
    return int(name)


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
                                                     composes_from=[name_of(d) for d in op[4]], tags=[str(t) for t in op[5]]))
                    said.append("ok")
                except ValueError:
                    said.append("bad")
            elif k == "f":
                said.append(show_all(reg.find(" ".join(map(str, op[1:])))))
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
    return run_json(cmd, cwd, cases)


def run_models(cases):
    """The Rust and lunna registries are models of the catalog: names, languages and words are
    numbers (a tag k and a name k are the word k, as the Lean driver has it), the catalog is a value."""
    out = {}
    if shutil.which("cargo"):
        text = rust_example("uncode-level7", "registry_diff", "".join(lean_line(c) + "\n" for c in cases))
        out["rust (model)"] = text.split("\n")[:len(cases)]
    import importlib.util
    spec = importlib.util.spec_from_file_location("lunna_registry", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-7", "registry.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    show = lambda e: "%d/%d" % (e["name"], e["lang"])
    show_all = lambda es: ",".join(show(e) for e in es) or "-"
    show_nums = lambda xs: ",".join(map(str, xs)) or "-"
    rows = []
    for c in cases:
        cat, said = (), []
        for op in c["ops"]:
            k = op[0]
            if k == "p":
                e = {"name": op[1], "lang": op[2], "level": op[3], "deps": tuple(op[4]),
                     "words": tuple(op[5]) + (op[1],) + tuple(op[4]), "name_words": (op[1],), "deprecated": False}
                cat = fn("publish", cat, e)
                said.append("ok" if fn("valid", e) is True else "bad")
            elif k == "f":
                said.append(show_all(fn("find", c["max"], tuple(op[1:]), cat)))
            elif k == "r":
                e = fn("resolve", cat, op[1], None if op[2] == "-" else op[2])
                said.append(show(e) if e is not None else "-")
            elif k == "x":
                d = fn("deprecate", cat, op[1])
                cat = d["cat"]
                said.append("true" if d["found"] is True else "false")
            elif k == "k":
                said.append(show_nums(fn("breaking", cat, op[1], tuple(op[2]))))
            elif k == "e":
                said.append(show_nums(fn("dependents", cat, op[1])))
            elif k == "l":
                said.append(show_all(e for e in cat if not e["deprecated"]))
            else:  # status: every entry, the deprecated ones, the distinct dependencies of the live ones
                live = [e for e in cat if not e["deprecated"]]
                said.append("%d %d %d" % (len(cat), len(cat) - len(live), sum(len(set(e["deps"])) for e in live)))
        rows.append(" ; ".join(said))
    out["lunna (model)"] = rows
    return out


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
    langs.update(run_models(cases))
    bad = 0
    ops = sum(len(c["ops"]) for c in cases)
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definition (%d operations)" % (lang, n - len(diffs), n, ops))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
