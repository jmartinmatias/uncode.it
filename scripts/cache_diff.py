"""Compare the cache with its Lean definition, on random cases.

The cache's rules (proofs/lean/Uncode/Level3.lean: never more than its size, an expired value never
given, a value just set is there while good, a deleted key misses, each key held once) are about
`Uncode.L3.cGet`, `cSet`, `cHas` and `cDelete`. This runs those definitions, through Lean's
interpreter (proofs/lean/diff/CacheDiff.lean), beside the cache in Python, TypeScript and Go, each
on a clock the test sets, and checks after every operation what it answered and which keys are
held, least recently used first. Not a proof that the code is right: a check that they agree.

    python3 scripts/cache_diff.py [cases] [seed]        needs lean on PATH; node and go when present

A case: a size of 1 to 4, then up to 16 operations on keys 0 to 5 at times that only go forward:
get, has, set (with no expiry, or good for 0 to 4 time units), delete, clear.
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
    now, ops = 0, []
    for _ in range(rng.randint(1, 16)):
        now += rng.choice([0, 0, 1, 1, 2, 3])
        k = rng.randint(0, 5)
        kind = rng.choice("gggsssshdc") if rng.random() > 0.05 else "c"
        if kind == "g":
            ops.append("g%d@%d" % (k, now))
        elif kind == "h":
            ops.append("h%d@%d" % (k, now))
        elif kind == "s":
            v = rng.randint(0, 99)
            ops.append(("s%d=%d@%d" % (k, v, now)) if rng.random() < 0.4 else ("s%d=%d+%d@%d" % (k, v, rng.randint(1, 4), now)))
        elif kind == "d":
            ops.append("d%d" % k)
        else:
            ops.append("c")
    return {"cap": rng.randint(1, 4), "ops": ops}


def lean_line(c):
    return "%d ; %s" % (c["cap"], " ".join(c["ops"]))


def run_lean(cases):
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/CacheDiff.lean"], cwd=LEAN,
                         input="".join(lean_line(c) + "\n" for c in cases), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if l and not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(cases):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return [r.split(" ") for r in rows]


def parse(op):
    """op -> (kind, key, value, ttl, now)"""
    if op == "c":
        return "c", None, None, None, None
    body, _, now = op[1:].partition("@")
    if op[0] == "s":
        k, _, rest = body.partition("=")
        v, _, ttl = rest.partition("+")
        return "s", int(k), int(v), int(ttl) if ttl else None, int(now)
    return op[0], int(body), None, None, int(now) if now else None


def run_python(cases):
    import importlib.util
    spec = importlib.util.spec_from_file_location("cache_for_diff", os.path.join(ROOT, "implementations", "python", "level-3", "cache", "__init__.py"))
    cm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cm)
    clock = {"now": 0}

    class FakeTime:  # the cache reads time.monotonic(); the test's time units are its seconds
        @staticmethod
        def monotonic():
            return float(clock["now"])
    cm.time = FakeTime
    rows = []
    for c in cases:
        cache = cm.Cache(max_size=c["cap"])
        row = []
        for op in c["ops"]:
            kind, k, v, ttl, now = parse(op)
            if now is not None:
                clock["now"] = now
            if kind == "g":
                got = cache.get(k)
                said = ("v%d" % got.value) if got else "miss"
            elif kind == "h":
                said = "yes" if cache.has(k) else "no"
            elif kind == "s":
                cache.set(k, v, ttl * 1000 if ttl else None)
                said = "-"
            elif kind == "d":
                said = "yes" if cache.delete(k) else "no"
            else:
                cache.clear()
                said = "-"
            keys = list(reversed(_order(cache)))
            row.append("%s/%s" % (said, ",".join(map(str, keys)) or "-"))
        rows.append(row)
    return rows


def _order(cache):
    """Keys from the most recently used to the least (the Python cache keeps a linked list)."""
    out, node = [], cache._head
    while node is not None:
        out.append(node.key)
        node = node.next
    return out


def run_other(cmd, cwd, cases):
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 600
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [some_case(rng) for _ in range(n)]
    lean = run_lean(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "cache_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "cache_diff_go"), cases)
    ops = sum(len(c["ops"]) for c in cases)
    bad = 0
    for lang, got in langs.items():
        diffs = [i for i in range(n) if got[i] != lean[i]]
        bad += len(diffs)
        print("%-10s %d of %d cases agree with the Lean definition (%d operations)" % (lang, n - len(diffs), n, ops))
        for i in diffs[:4]:
            print("   case:", lean_line(cases[i]))
            print("   lean:", " ".join(lean[i]))
            print("   %s:" % lang, " ".join(got[i]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
