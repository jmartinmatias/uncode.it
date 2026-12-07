"""Compare the governor with its Lean definitions, on random cases: the cascade check on random
graphs and, since 7 Dec 2026, the life of a rule, conflicts, the rule audit and the counts.

The rules (proofs/lean/Uncode/Level8.lean: what a change reaches in at most k steps is exactly what
a path of at most k steps along "is composed from by" reaches; a primitive is in the cascade
exactly when it is not the changed one and such a path of at most `cascadeDepth` steps reaches it,
with the fewest steps as its distance; the changed primitive is never in its own cascade, even when
the graph loops back; a deeper look loses nothing) are about `Uncode.L8.gvCascade`. This runs that
definition, through Lean's interpreter (proofs/lean/diff/GovernorDiff.lean), beside the governor in
Python, TypeScript and Go, on random graphs (loops, diamonds, primitives that compose from
themselves, dependencies on names that are not primitives), and compares every answer. Not a proof
that the code is right: a check that they agree.

The second half of every case is a new governor asked a random run of operations (add, evolve and
deprecate a rule; register and resolve a conflict; audit), good and bad: blank names, checks that
are not functions, rules and conflicts that do not exist or are no longer active or unresolved,
conflicts of one primitive with itself, checks that fail to run or give no verdict. The rules
(a rule that is deprecated or superseded never changes again and no audit applies it; evolving
makes a new rule with the next version; resolving is final; an audit finds exactly the active rules
a primitive breaks; the counts add up; a refused operation changes nothing and announces nothing)
are about `Uncode.L8.gvTry`, `gvFindings` and `gvHeard`. What every operation answered and announced,
and every rule, conflict and count at the end, must agree. Ids are compared as the order of making
(the first rule made is 1), since the code counts them for the whole process. One thing the Lean
definition has no say in: a depth that is not a whole number of steps is the default 3, which
this script tells Lean itself.

The Rust and lunna governors are models (pure functions; names are numbers, as in the Lean model):
they answer both halves of every case, the cascades and the life of a rule. A check is given to
them as its kind (fails under a score, always, never; one that fails to run or gives no verdict
counts as always), where the other three are given a function; what is announced is what the
model says an operation announces, no listener is called; and the depth that is not a whole
number of steps is told to them as 3, as it is to Lean.

    python3 scripts/governor_diff.py [cases] [seed]   needs lean on PATH; node, go and cargo when present
"""
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")


def some_case(rng):
    n = rng.randint(1, 9)
    names = rng.sample(range(1, 12), n)
    prims = [{"name": k, "deps": [rng.randrange(1, 13) for _ in range(rng.choice([0, 1, 1, 2, 3]))]} for k in names]
    return {"depth": rng.choice([-1, 0, 1, 2, 3, 3, 5]), "prims": prims,
            "roots": [rng.randrange(1, 13) for _ in range(rng.randint(1, 4))], "ops": some_ops(rng)}


CHECKS = ["lt.2", "lt.4", "lt.6", "all", "none", "none", "throw", "junk"]


def some_ops(rng):
    """A run of operations on a new governor, as the words of the Lean runner (GovernorDiff.lean)."""
    ops, rules, conflicts = [], [], 0  # rules: the state of each rule made, so that most operations name a real one

    def which(n):  # mostly something made, sometimes something that was never made
        return rng.randint(1, n) if n and rng.random() < 0.85 else n + rng.randint(1, 3)

    for _ in range(rng.randint(0, 14)):
        kind = rng.choice("aaaeeedddrrsssuu")
        if kind == "a":
            flag, check = rng.choice("nnnnnb"), rng.choice(CHECKS + ["x"])
            ops.append("a %s %s" % (flag, check))
            if flag == "n" and check != "x":
                rules.append("a")
        elif kind == "e":
            i, check = which(len(rules)), rng.choice(CHECKS + ["x"])
            ops.append("e %d %s" % (i, check))
            if i <= len(rules) and rules[i - 1] == "a" and check != "x":
                rules[i - 1] = "s"
                rules.append("a")
        elif kind == "d":
            i = which(len(rules))
            ops.append("d %d" % i)
            if i <= len(rules) and rules[i - 1] == "a":
                rules[i - 1] = "d"
        elif kind == "r":
            names = [rng.randint(1, 3) for _ in range(rng.choice([1, 2, 2, 2, 3]))]
            flag = rng.choice("ggggbv")
            ops.append("r %s %s" % (fmt(names), flag))
            conflicts += flag == "g" and len(set(names)) > 1
        elif kind == "s":
            ops.append("s %d %s" % (which(conflicts), rng.choice("ggggb")))
        else:
            prims = ["%d:%d" % (rng.randint(1, 5), rng.randint(0, 7)) for _ in range(rng.randint(0, 4))]
            ops.append("u %s" % (",".join(prims) or "-"))
    return ops


def fmt(xs):
    return ".".join(map(str, xs)) or "-"


def lean_line(c):
    depth = c["depth"] if c["depth"] >= 0 else 3  # not a whole number of steps: the default
    return "%d ; %s" % (depth, " ; ".join(["p %d %s" % (p["name"], fmt(p["deps"])) for p in c["prims"]] +
                                          ["c %d" % r for r in c["roots"]]))


def life_line(c):
    return " ; ".join(["L"] + c["ops"])


def run_lean(cases):
    rows = lean_rows("GovernorDiff", [lean_line(c) for c in cases] + [life_line(c) for c in cases])
    return ["%s | %s" % (rows[i], rows[len(cases) + i]) for i in range(len(cases))]


def show(pairs):
    return ",".join("%s:%d" % (n[1:], d) for n, d in pairs) or "-"


def load_python():
    path = os.path.join(ROOT, "implementations", "python", "level-8", "governor", "__init__.py")
    spec = importlib.util.spec_from_file_location("governor_diff_mod", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["governor_diff_mod"] = mod
    spec.loader.exec_module(mod)
    return mod


def run_python(cases, gm=None):
    gm = gm or load_python()
    out = []
    for c in cases:
        g = gm.Governor(gm.GovernorConfig(cascade_depth=c["depth"]))
        prims = [gm.PrimitiveView(name="p%d" % p["name"], level=1, lang="python",
                                  composes_from=tuple("p%d" % d for d in p["deps"])) for p in c["prims"]]
        said = []
        for r in c["roots"]:
            try:
                said.append(show(g.detect_cascades(prims, "p%d" % r).distances))
            except ValueError:
                said.append("bad")
        cascade = " ; ".join(said) + " # %d" % g.status().cascades_detected
        out.append("%s | %s" % (cascade, python_life(gm, c["ops"])))
    return out


EVENTS = ["rule:added", "rule:evolved", "rule:deprecated", "conflict:registered", "conflict:resolved",
          "audit:completed", "audit:finding"]


def python_check(gm, word):
    """The check a word of the Lean runner names; `x` is not a function at all."""
    def fails(prim):
        return gm.RuleViolation("", "", prim.name, "no", gm.AuditSeverity.WARNING)
    if word.startswith("lt."):
        return lambda prim: fails(prim) if prim.score < int(word[3:]) else None
    if word == "throw":
        def throws(prim):
            raise RuntimeError("the check is broken")
        return throws
    return {"all": fails, "none": lambda prim: None, "junk": lambda prim: 42, "x": "not a function"}[word]


def python_life(gm, ops):
    g = gm.Governor()
    heard, rules, conflicts, out = [], [], [], []
    for e in EVENTS:
        g.on(e, lambda data, e=e: heard.append(e))

    def number(ids, i, kind):  # the id of the i-th made, or one that was never made
        return ids[i - 1] if i <= len(ids) else "%s-never-%d" % (kind, i)

    for op in ops:
        w = op.split()
        del heard[:]
        try:
            if w[0] == "a":
                rules.append(g.add_rule("rule" if w[1] == "n" else "  ", "d", python_check(gm, w[2])).id)
                said = "+%d" % len(rules)
            elif w[0] == "e":
                new = g.evolve_rule(number(rules, int(w[1]), "rule"), python_check(gm, w[2]))
                rules.append(new.id)
                said = "+%dv%d" % (len(rules), new.version)
            elif w[0] == "d":
                g.deprecate_rule(number(rules, int(w[1]), "rule"))
                said = "ok"
            elif w[0] == "r":
                names = ["p%s" % n for n in w[1].split(".")]
                bad = {"g": {}, "b": {"description": " "}, "v": {"severity": "bogus"}}[w[2]]
                conflicts.append(g.register_conflict(names, **{"description": "d", **bad}).id)
                said = "+%d" % len(conflicts)
            elif w[0] == "s":
                g.resolve_conflict(number(conflicts, int(w[1]), "conflict"), "merged" if w[2] == "g" else " ")
                said = "ok"
            else:
                prims = [gm.PrimitiveView(name="p" + x.split(":")[0], level=0, lang="python", score=float(x.split(":")[1]))
                         for x in w[1].split(",") if x != "-"]
                r = g.audit(prims)
                found = ",".join("%d@%s" % (rules.index(f.rule_id) + 1, f.primitive[1:]) for f in r.findings) or "-"
                said = "%s p%d f%d" % (found, r.passed, r.failed)
        except KeyError:
            said = "missing"
        except ValueError:
            said = "refused"
        out.append("%s %s" % (said, ",".join(heard) or "-"))
    state = {gm.RuleStatus.ACTIVE: "a", gm.RuleStatus.DEPRECATED: "d", gm.RuleStatus.SUPERSEDED: "s"}
    st = g.status()
    out.append("S %s %s %d,%d,%d,%d,%d" % (
        ",".join("%d:%d:%s" % (rules.index(r.id) + 1, r.version, state[r.status]) for r in g.rules()) or "-",
        ",".join("%d:%s" % (conflicts.index(c.id) + 1, "r" if c.resolved else "u") for c in g.conflicts()) or "-",
        st.rules_active, st.rules_total, st.conflicts_total, st.conflicts_resolved, st.audits_run))
    return " ; ".join(out)


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def run_models(cases):
    """The Rust and lunna governors are models: the cascade on a graph of numbers, and the life of a
    rule as a state given and returned (a check is its kind, an announcement a value)."""
    out = {}
    if shutil.which("cargo"):
        rows = rust_example("uncode-level8", "governor_diff", "".join(l + "\n" for l in [lean_line(c) for c in cases] + [life_line(c) for c in cases])).split("\n")
        out["rust (model)"] = ["%s | %s" % (rows[i], rows[len(cases) + i]) for i in range(len(cases))]
    spec = importlib.util.spec_from_file_location("lunna_governor", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-8", "governor.lunna")).env

    def fn(name, *args):
        lunna.STEPS[0] = 0
        return lunna.call(lunna.lookup(env, name, 0), list(args))
    dash = lambda xs: ",".join(xs) or "-"

    def cascades(c):
        depth = c["depth"] if c["depth"] >= 0 else 3  # not a whole number of steps: the default, as Lean is told
        g = tuple({"name": p["name"], "deps": tuple(p["deps"])} for p in c["prims"])
        said, reached = [], 0
        for r in c["roots"]:
            if not any(p["name"] == r for p in g):
                said.append("bad")
                continue
            # by distance, then by name as text, as the code orders names
            found = sorted(fn("cascade", g, r, depth), key=lambda e: (e["d"], str(e["m"])))
            reached += bool(found)
            said.append(dash("%d:%d" % (e["m"], e["d"]) for e in found))
        return " ; ".join(said) + " # %d" % reached

    def check(word):
        """The check a word names, as the Lean driver reads it; None when it is not a function."""
        if word.startswith("lt."):
            return {"kind": "below", "t": int(word[3:])}
        return {"all": {"kind": "always", "t": 0}, "throw": {"kind": "always", "t": 0}, "junk": {"kind": "always", "t": 0},
                "none": {"kind": "never", "t": 0}}.get(word)

    def life(ops):
        s, said = fn("run", ()), []
        for text in ops:
            w = text.split()
            missing = False
            if w[0] == "a":
                op = {"kind": "add", "ok": w[1] == "n" and check(w[2]) is not None, "check": check(w[2]) or {"kind": "never", "t": 0}}
            elif w[0] == "e":
                op = {"kind": "evolve", "id": int(w[1]), "ok": check(w[2]) is not None, "check": check(w[2]) or {"kind": "never", "t": 0}}
                missing = fn("find", s, int(w[1])) is None
            elif w[0] == "d":
                op = {"kind": "deprecate", "id": int(w[1])}
                missing = fn("find", s, int(w[1])) is None
            elif w[0] == "r":
                op = {"kind": "register", "prims": tuple(int(x) for x in w[1].split(".")), "ok": w[2] == "g"}
            elif w[0] == "s":
                op = {"kind": "resolve", "id": int(w[1]), "ok": w[2] == "g"}
                missing = not any(x["id"] == int(w[1]) for x in s["conflicts"])
            else:
                op = {"kind": "audit", "prims": tuple({"name": int(x.split(":")[0]), "score": int(x.split(":")[1])} for x in w[1].split(",") if x != "-")}
            announced = dash(fn("heard", s, op))
            t = fn("attempt", s, op)
            if t is None:
                said.append("%s %s" % ("missing" if missing else "refused", announced))
                continue
            if w[0] == "a":
                answer = "+%d" % len(t["rules"])
            elif w[0] == "e":
                answer = "+%dv%d" % (len(t["rules"]), t["rules"][-1]["version"])
            elif w[0] == "r":
                answer = "+%d" % len(t["conflicts"])
            elif w[0] in "ds":
                answer = "ok"
            else:
                found = fn("findings", s, op["prims"])
                answer = "%s p%d f%d" % (dash("%d@%d" % (f["id"], f["p"]["name"]) for f in found), fn("passed", s, op["prims"]), len(found))
            said.append("%s %s" % (answer, announced))
            s = t
        said.append("S %s %s %d,%d,%d,%d,%d" % (
            dash("%d:%d:%s" % (r["id"], r["version"], r["status"][0]) for r in s["rules"]),
            dash("%d:%s" % (x["id"], "r" if x["resolved"] else "u") for x in s["conflicts"]),
            fn("count", s, "active"), len(s["rules"]), len(s["conflicts"]), sum(1 for x in s["conflicts"] if x["resolved"]), s["audits"]))
        return " ; ".join(said)

    out["lunna (model)"] = ["%s | %s" % (cascades(c), life(c["ops"])) for c in cases]
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 800
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "governor_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "governor_diff_go"), cases)
    langs.update(run_models(cases))
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-14s %d of %d cases agree with the Lean definitions (%d cascades, %d operations on rules, conflicts and audits)" % (
            lang, n - len(diffs), n, sum(len(c["roots"]) for c in cases), sum(len(c["ops"]) for c in cases)))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]), "|", life_line(cases[i]))
            print("   lean:", lean[i])
            print("   %s:" % lang, got[i])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
