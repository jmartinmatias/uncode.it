"""Compare the level 2 record brick in Python, TypeScript, Go, Rust and lunna on random logs.

Each case is a list of entries put in a level 1 chain directly (so some are not records, and
times can go backwards), then perhaps one entry replaced without resealing (a broken link). Every
language reads the same log and answers check, receipt, a few by queries and adding one more
record; the answers must be the same. Until 29 Nov 2026 levels 0 to 2 were checked only by each language's own tests.

Rust and lunna have the whole brick (record and chain touch no file), so they answer every part.

After the random logs come logs whose records hold detail nested 197, 198 (the limit), 199, 200,
201, 600 and 1001 lists or objects deep (7 Dec 2026): as the record to add, as an entry replaced
without resealing, and, up to the limit, as an entry sealed in the chain. lunna is run inside this
script, where it cannot go that deep, so it does not answer these; its own tests hold the limit.

    python3 scripts/record_diff.py [cases] [seed]        node, go and cargo when present
"""
import importlib.util
import json
import os
import random
import shutil
import struct
import sys

from diff_common import run_json, rust_example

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


def nested(depth, objects):
    v = "a"
    for _ in range(depth):
        v = {"k": v} if objects else [v]
    return v


def deep_cases():
    """Logs whose records hold detail nested around the limit of 198 and far beyond it."""
    rec = lambda t, detail: {"who": "agent:a", "what": "note", "rule": "free", "when": stamp(t), "detail": detail}
    plain = [rec(10, None), rec(20, {"k": "v"}), rec(30, [1, 2])]
    queries = [["who", "agent:a"], ["detail", None], ["rule", "free"]]
    out = []
    for depth in (197, 198, 199, 200, 201, 600, 1001):
        for objects in (False, True):
            deep = rec(40, nested(depth, objects))
            out.append({"entries": plain, "tamper": None, "queries": queries, "add": deep, "deep": True})
            out.append({"entries": plain, "tamper": [1, deep], "queries": queries, "add": rec(50, None), "deep": True})
            out.append({"entries": plain, "tamper": [2, dict(deep, when=stamp(5))], "queries": queries, "add": rec(50, None), "deep": True})
            if depth <= 198:
                out.append({"entries": plain + [deep], "tamper": None, "queries": [["detail", nested(depth, objects)]] + queries[:2],
                            "add": rec(60, nested(depth - 1, not objects)), "deep": True})
    return out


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
            except Exception:
                res[name] = "error"
        out.append(res)
    return out


def run_other(cmd, cwd, cases):
    return run_json(cmd, cwd, cases)


def tokens(v):
    """A JSON value in the prefix tokens the Rust drivers read (see the level 0 hash driver). Written
    without recursion: some values here are nested deeper than Python goes."""
    out, todo = [], [v]
    while todo:
        v = todo.pop()
        if v is None:
            out.append("n")
        elif isinstance(v, bool):
            out.append("t" if v else "f")
        elif isinstance(v, (int, float)):
            out.append("d" + struct.pack(">d", float(v)).hex())
        elif isinstance(v, str):
            out.append("s" + v.encode("utf-8").hex())
        elif isinstance(v, list):
            out.append("l%d" % len(v))
            todo.extend(reversed(v))
        else:
            out.append("o%d" % len(v))
            todo.extend(reversed([x for pair in v.items() for x in pair]))
    return out


def untoken(ts):
    """The next value of an iterator of such tokens; a whole number comes back as an int, as JSON has it."""
    t = next(ts)
    tag, rest = t[0], t[1:]
    if tag in "ntf":
        return {"n": None, "t": True, "f": False}[tag]
    if tag == "d":
        x = struct.unpack(">d", bytes.fromhex(rest))[0]
        return int(x) if x == int(x) else x
    if tag == "s":
        return bytes.fromhex(rest).decode("utf-8")
    if tag == "l":
        return [untoken(ts) for _ in range(int(rest))]
    return {untoken(ts): untoken(ts) for _ in range(int(rest))}


def run_rust(cases):
    lines = []
    for c in cases:
        parts = [str(len(c["entries"]))] + [t for e in c["entries"] for t in tokens(e)]
        parts += [str(c["tamper"][0])] + tokens(c["tamper"][1]) if c["tamper"] else ["-"]
        parts += [t for f, v in c["queries"] for t in tokens(f) + tokens(v)] + tokens(c["add"])
        lines.append(" ".join(parts) + "\n")
    out = []
    for line in rust_example("uncode-level2", "record_diff", "".join(lines)).split("\n")[:len(cases)]:
        ts = iter(line.split())
        out.append({part: untoken(ts) for part in ("check", "receipt", "by", "add")})
    return out


def run_lunna(cases):
    """The lunna record, run by the lunna interpreter: a list is a tuple there, an object a dict."""
    spec = importlib.util.spec_from_file_location("lunna_rd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    lunna = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(lunna)
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-2", "record.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    into = lambda x: tuple(into(v) for v in x) if isinstance(x, list) else {k: into(v) for k, v in x.items()} if isinstance(x, dict) else x
    back = lambda x: [back(v) for v in x] if isinstance(x, tuple) else {k: back(v) for k, v in x.items()} if isinstance(x, dict) else x
    out = []
    for c in cases:
        if c.get("deep"):  # lunna cannot go that deep inside this script
            out.append(None)
            continue
        lunna.STEPS[0] = 0
        built = fn("build")(into(c["entries"]))
        log = built
        if c["tamper"]:  # one entry replaced without resealing
            log = tuple(dict(l, entry=into(c["tamper"][1])) if i == c["tamper"][0] else l for i, l in enumerate(built))
        res = {"check": back(fn("check")(log)), "receipt": back(fn("receipt")(log)),
               "by": [back(fn("by")(log, f, into(v))) for f, v in c["queries"]]}
        try:
            res["add"] = fn("head")(fn("add")(built, into(c["add"])))
        except lunna.LunnaError as err:
            res["add"] = str(err)
        out.append(res)
    return out


def canon(x):
    return json.dumps(x, sort_keys=True)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261129)
    cases = [case(rng) for _ in range(n)] + deep_cases()
    n = len(cases)
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "record_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "record_diff_go"), cases)
    if shutil.which("cargo"):
        langs["rust"] = run_rust(cases)
    langs["lunna"] = run_lunna(cases)
    names = list(langs)
    bad = 0
    for part in ("check", "receipt", "by", "add"):
        diffs = [i for i in range(n) if len({canon(langs[l][i][part]) for l in names if langs[l][i] is not None}) > 1]
        bad += len(diffs)
        print("%-8s %d of %d cases give the same answer in %s" % (part, n - len(diffs), n, ", ".join(names)))
        for i in diffs[:3]:
            print("   case:", canon(cases[i])[:300])
            for l in names:
                if langs[l][i] is not None:
                    print("   %-10s %s" % (l, canon(langs[l][i][part])[:300]))
    deep = [i for i, c in enumerate(cases) if c.get("deep")]
    print("%d of the cases hold detail nested 197 to 1001 deep (lunna does not answer these): %d adds taken, %d refused" % (
        len(deep), sum(len(langs["python"][i]["add"]) == 64 for i in deep), sum(len(langs["python"][i]["add"]) != 64 for i in deep)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
