"""Compare level 0 hash in Python, lunna (Python-run), TypeScript, Go and Rust on random values.

Values travel tagged, so that each language builds its own native value: numbers as the 16 hex
digits of an IEEE 754 double or as decimal integers that fit in 53 bits, text as code points.
Every language prints the hash, or "error" when it refuses the value; all must give the same.

    python3 scripts/hash_diff.py [cases] [seed] [--surrogates]   node, go and cargo when present
"""
import importlib.util
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPECIAL = [0.0, -0.0, 1.0, -1.0, 0.5, 1e300, -1e300, 2.0 ** 53, 2.0 ** 53 + 2, 2.0 ** 63, 2.0 ** 64, 2.0 ** 1023, 5e-324,
           2.2250738585072014e-308, 0.1, 1 / 3, math.inf, -math.inf, math.nan, 1e21, 1e-7, 123456789.125]


def rand_float(rng):
    r = rng.random()
    if r < .4:
        return rng.choice(SPECIAL)
    if r < .7:
        return struct.unpack(">d", rng.getrandbits(64).to_bytes(8, "big"))[0]
    return rng.uniform(-1e6, 1e6) if rng.random() < .5 else float(rng.randint(-2 ** 60, 2 ** 60))


def rand_text(rng, surrogates):
    pool = [0x41, 0x7a, 0x30, 0x20, 0, 0x7f, 0xe9, 0x3a, 0x22, 0x5c, 0x4e2d, 0xff61, 0x1f600, 0x10ffff, 0xfffd, 0xfeff]
    if surrogates:
        pool += [0xd800, 0xdbff, 0xdc00, 0xdfff]
    return [rng.choice(pool) for _ in range(rng.randint(0, 6))]


def tagged(rng, depth, surrogates):
    r = rng.random()
    if depth > 3 or r < .55:
        k = rng.random()
        if k < .1:
            return ["n"]
        if k < .2:
            return ["b", rng.random() < .5]
        if k < .45:
            return ["f", struct.pack(">d", rand_float(rng)).hex()]
        if k < .6:
            return ["i", str(rng.choice([0, 1, -1, 2 ** 53 - 1, -(2 ** 53 - 1), rng.randint(-10 ** 9, 10 ** 9)]))]
        return ["s", rand_text(rng, surrogates)]
    if r < .75:
        return ["l", [tagged(rng, depth + 1, surrogates) for _ in range(rng.randint(0, 4))]]
    keys, items = set(), []
    for _ in range(rng.randint(0, 4)):
        key = rand_text(rng, surrogates)
        # Two keys that are the same text once each lone surrogate is U+FFFD are one key to Go: its
        # JSON reader replaces them before any code sees them. They are left out (see SPEC.md).
        seen = native(["s", key]).encode("utf-16-be", "surrogatepass").decode("utf-16-be", "replace")
        if seen not in keys:
            keys.add(seen)
            items.append([key, tagged(rng, depth + 1, surrogates)])
    return ["o", items]


def native(t):
    tag = t[0]
    if tag == "n":
        return None
    if tag == "b":
        return t[1]
    if tag == "f":
        return struct.unpack(">d", bytes.fromhex(t[1]))[0]
    if tag == "i":
        return int(t[1])
    if tag == "s":
        return "".join(chr(c) for c in t[1])
    if tag == "l":
        return [native(x) for x in t[1]]
    return {native(["s", k]): native(v) for k, v in t[1]}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def attempt(f, v):
    try:
        return f(v)
    except Exception:
        return "error"


def tokens(t):
    """The value in the prefix tokens the Rust driver reads (Rust text is always valid UTF-8, so a
    lone surrogate arrives as U+FFFD, as a Rust reader of JSON text would have to make it)."""
    tag = t[0]
    if tag in ("n",):
        return ["n"]
    if tag == "b":
        return ["t" if t[1] else "f"]
    if tag == "f":
        return ["d" + t[1]]
    if tag == "i":
        return ["d" + struct.pack(">d", float(int(t[1]))).hex()]
    if tag == "s":
        text = native(t).encode("utf-16-be", "surrogatepass").decode("utf-16-be", "replace")
        return ["s" + text.encode("utf-8").hex()]
    if tag == "l":
        return ["l%d" % len(t[1])] + [x for item in t[1] for x in tokens(item)]
    return ["o%d" % len(t[1])] + [x for k, v in t[1] for x in tokens(["s", k]) + tokens(v)]


def run_rust(cases):
    rust = os.path.join(ROOT, "implementations", "rust")
    build = subprocess.run(["cargo", "build", "-q", "--example", "hash_diff", "-p", "uncode-level0"], cwd=rust,
                           capture_output=True, text=True, timeout=1800)
    if build.returncode != 0:
        sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
    p = subprocess.run([os.path.join(rust, "target", "debug", "examples", "hash_diff")], input="".join(" ".join(tokens(c)) + "\n" for c in cases),
                       capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        sys.exit("the Rust driver failed:\n" + p.stderr[-2000:])
    return p.stdout.split()


def run_other(cmd, cwd, cases):
    p = subprocess.run(cmd, cwd=cwd, input=json.dumps(cases), capture_output=True, text=True, timeout=1800)
    if p.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (p.stdout + p.stderr)[-2000:]))
    return json.loads(p.stdout)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    surrogates = "--surrogates" in sys.argv
    n = int(args[0]) if args else 3000
    rng = random.Random(int(args[1]) if len(args) > 1 else 20261129)
    cases = [tagged(rng, 0, surrogates) for _ in range(n)]
    py = load("hash_hd", os.path.join(ROOT, "implementations", "python", "level-0", "hash", "__init__.py"))
    lunna = load("lunna_hd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))

    def to_lunna(v):
        if isinstance(v, list):
            return tuple(to_lunna(x) for x in v)
        if isinstance(v, dict):
            return {k: to_lunna(x) for k, x in v.items()}
        return v
    vals = [native(c) for c in cases]
    langs = {"python": [attempt(py.hash_value, v) for v in vals],
             "lunna": [attempt(lambda x: lunna.b_hash(to_lunna(x)), v) for v in vals]}
    if shutil.which("node"):
        langs["typescript"] = run_other(["npx", "tsx", os.path.join(ROOT, "scripts", "hash_diff_ts.ts")], ROOT, cases)
    if shutil.which("go"):
        langs["go"] = run_other(["go", "run", "."], os.path.join(ROOT, "scripts", "hash_diff_go"), cases)
    if shutil.which("cargo"):
        langs["rust"] = run_rust(cases)
    names = list(langs)
    diffs = [i for i in range(n) if len({langs[l][i] for l in names}) > 1]
    print("%d of %d values give the same hash in %s (%d refused by all)" %
          (n - len(diffs), n, ", ".join(names), sum(all(langs[l][i] == "error" for l in names) for i in range(n))))
    for i in diffs[:5]:
        print("   value:", json.dumps(cases[i])[:200])
        for l in names:
            print("   %-10s %s" % (l, langs[l][i]))
    sys.exit(1 if diffs else 0)


if __name__ == "__main__":
    main()
