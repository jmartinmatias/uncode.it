"""Compare the level 2 record brick in Python, TypeScript and Go on random logs.

Each case is a list of entries put in a level 1 chain directly (so some are not records, and
times can go backwards), then perhaps one entry replaced without resealing (a broken link). Every
language reads the same log and answers check, receipt, a few by queries and adding one more
record; the answers must be the same. Until 29 Nov 2026 levels 0 to 2 were checked only by each language's own tests.

    python3 scripts/record_diff.py [cases] [seed]        node and go when present
"""
import importlib.util
import json
import os
import random
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIELDS = ["who", "what", "rule", "when", "detail"]


def load(name, *parts):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "implementations", "python", *parts, "__init__.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def stamp(s):
    return "2026-11-29T%02d:%02d:%02dZ" % (s // 3600 % 24, s // 60 % 60, s % 60)


def entry(rng, t):
    r = rng.random()
    rec = {"who": rng.choice(["agent:a", "person:ana", "x"]), "what": rng.choice(["note", "pay", "send"]),
           "rule": rng.choice(["free", "refunds"]), "when": stamp(t), "detail": rng.choice([None, 1, "a", [1, 2], {"k": "v"}, True])}
    if r < .75:
        return rec
    if r < .85:  # almost a record
        k = rng.choice(FIELDS)
        rec = dict(rec)
        choice = rng.random()
        if choice < .3:
            del rec[k]
        elif choice < .5:
            rec["extra"] = 1
        else:
            rec[k] = rng.choice(["", 5, None, "2026-11-29 10:00:00Z", "2026-11-29T10:00:00z", ["a"]]) if k != "detail" else rec[k]
        return rec
    return rng.choice([None, 0, 7, "text", "", [], [1], {}, {"who": "a"}, ["who"], False])


def case(rng):
    t, entries = rng.randint(0, 80000), []
    for _ in range(rng.randint(0, 7)):
        t = max(0, t + rng.choice([rng.randint(0, 100), 0, -rng.randint(1, 300)]))
        entries.append(entry(rng, t))
    tamper = None
    if entries and rng.random() < .25:
        tamper = [rng.randrange(len(entries)), entry(rng, t)]
    pool = [e for e in entries if isinstance(e, dict)]
    queries = []
    for _ in range(3):
        field = rng.choice(FIELDS + ["extra", "0"])
        src = rng.choice(pool) if pool else {}
        queries.append([field, src.get(field, rng.choice(["agent:a", 1, None]))])
    late = stamp(max(0, t + rng.choice([-400, -50, 0, 30])))
    return {"entries": entries, "tamper": tamper, "queries": queries,
            "add": {"who": "agent:z", "what": "note", "rule": "free", "when": late, "detail": None}}


def add(record, log, r):
    """The head after adding r, or the reason it was refused."""
    try:
        return record._chain.head(record.add(log, r))
    except ValueError as err:
        return str(err)


def run_python(cases):
    chain = load("chain_rd", "level-1", "chain")
    record = load("record_rd", "level-2", "record")
    out = []
    for c in cases:
        log = chain.build(c["entries"])
        if c["tamper"]:
            log = [dict(l) for l in log]
            log[c["tamper"][0]]["entry"] = c["tamper"][1]
        res = {}
        for name, fn in (("check", lambda: record.check(log)), ("receipt", lambda: record.receipt(log)),
                         ("by", lambda: [record.by(log, f, v) for f, v in c["queries"]]),
                         ("add", lambda: add(record, chain.build(c["entries"]), c["add"]))):
            try:
                res[name] = fn()
            except Exception as err:
                res[name] = "error"
        out.append(res)
    return out


def run_other(cmd, cwd, cases):
    p = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (p.stdout + p.stderr)[-2000:]))
    return json.loads(p.stdout)


def canon(x):
    return json.dumps(x, sort_keys=True)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [case(rng) for _ in range(n)]
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "record_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "record_diff_go"), cases)
    names = list(langs)
    bad = 0
    for part in ("check", "receipt", "by", "add"):
        diffs = [i for i in range(n) if len({canon(langs[l][i][part]) for l in names}) > 1]
        bad += len(diffs)
        print("%-8s %d of %d cases give the same answer in %s" % (part, n - len(diffs), n, ", ".join(names)))
        for i in diffs[:3]:
            print("   case:", canon(cases[i])[:300])
            for l in names:
                print("   %-10s %s" % (l, canon(langs[l][i][part])[:300]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
