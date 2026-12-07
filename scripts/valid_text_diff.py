"""Compare level 0 valid-text in Lean, Python, lunna (Python-run), TypeScript, Go and Rust.

The theorems about valid-text (proofs/lean/Uncode/Level0.lean, valid_text_*) are about `vtValid`,
`vtRepaired` and `vtEncoded`. This runs those very definitions, through Lean's interpreter
(proofs/lean/diff/ValidTextDiff.lean), and the brick in each language, on random texts heavy in
lone surrogates, pairs and the code points at the edges. Each gives three answers for a text:
whether it is valid, the code points of its repair, and the UTF-8 bytes of that.

A text is a list of code points. Each language is handed it in the form it holds text in:
  Python, lunna   the code points as they are: Lean's answer for the text.
  Rust            the same, for its model of the Lean definitions.
  TypeScript      as JSON text. A high surrogate followed by a low one is there the character the
                  pair stands for, so its answer is Lean's for the text with its pairs joined.
  Go              as JSON text. Go's reader has repaired it before any code sees it, so what Go
                  holds must be Lean's repair, and must be valid and unchanged by Go's own repair.

Go and Rust text is bytes, which the Lean model does not cover. So a second set of cases, random
bytes heavy in what is not UTF-8, goes to Go, to Rust and to a reference written here (Python's
UTF-8 decoder, told to read each bad byte as one U+FFFD): the three must agree.

A third set is values: a leaf with lists or objects around it, at the limit, one short of it, one
beyond it and far beyond it, with valid text or text that is not valid at the bottom, and with small
limits and depths chosen at random. Each language builds the value from the same five numbers and
answers two things: is it too deep, and does validValue accept it. Lean answers with `vtFits` and
`vtValueChecked`, the definitions the theorems are about (valid_text_value_checked_cannot_miss,
valid_text_value_checked_exact_within, valid_text_value_too_deep_refused). lunna is run inside
this script, where it cannot go 200 levels down, so it answers the values up to 12 levels deep;
its own tests, run by lunna itself, hold the ones at 200.

    python3 scripts/valid_text_diff.py [cases] [seed]     needs lean on PATH; node, go and cargo when present
"""
import codecs
import importlib.util
import os
import random
import shutil
import sys

from diff_common import lean_rows, run_json, rust_example

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDGES = [0, 0x41, 0x7A, 0x7F, 0x80, 0xE9, 0x7FF, 0x800, 0x4E2D, 0xD7FF, 0xE000, 0xFEFF, 0xFFFD, 0xFFFF, 0x10000, 0x1F600, 0x10FFFF]
HIGH = [0xD800, 0xD83D, 0xDBFF]
LOW = [0xDC00, 0xDE00, 0xDFFF]
PIECES = [b"A", b"z", b"\x00", b"\x7f", "\u0080".encode(), "\u07ff".encode(), "\u0800".encode(), "é".encode(),
          "中".encode(), "\ud7ff".encode(), "\ue000".encode(), "\ufffd".encode(), "\uffff".encode(),
          "\U00010000".encode(), "\U0001F600".encode(), "\U0010ffff".encode(),
          b"\x80", b"\xbf", b"\xc0", b"\xc1", b"\xc2", b"\xe0", b"\xe2\x82", b"\xf0\x9f\x98", b"\xf0", b"\xf5", b"\xff", b"\xfe",
          b"\xc0\x80", b"\xe0\x80\x80", b"\xed\xa0\x80", b"\xed\xbf\xbf", b"\xf4\x90\x80\x80", b"\xf8\x88\x80\x80\x80"]


def rand_text(rng):
    """Code points: about a third of the texts are valid; the rest hold lone surrogates, pairs, or both."""
    out = []
    kind = rng.random()
    for _ in range(rng.randint(0, 8)):
        r = rng.random()
        if kind < .3 or r < .45:
            out.append(rng.choice(EDGES) if rng.random() < .8 else rng.randint(0, 0x10FFFF))
            if 0xD800 <= out[-1] <= 0xDFFF and kind < .3:
                out[-1] = 0xFFFD
        elif r < .6:
            out.append(rng.choice(HIGH) if rng.random() < .8 else rng.randint(0xD800, 0xDBFF))
        elif r < .75:
            out.append(rng.choice(LOW) if rng.random() < .8 else rng.randint(0xDC00, 0xDFFF))
        else:
            out += [rng.choice(HIGH), rng.choice(LOW)]
    return out


def rand_bytes(rng):
    if rng.random() < .15:
        return bytes(rng.randrange(256) for _ in range(rng.randint(0, 8)))
    return b"".join(rng.choice(PIECES) for _ in range(rng.randint(0, 8)))


def joined(points):
    """The text as TypeScript holds it: each high surrogate followed by a low one is one character."""
    out, i = [], 0
    while i < len(points):
        c = points[i]
        if 0xD800 <= c <= 0xDBFF and i + 1 < len(points) and 0xDC00 <= points[i + 1] <= 0xDFFF:
            out.append(0x10000 + (c - 0xD800) * 0x400 + (points[i + 1] - 0xDC00))
            i += 2
        else:
            out.append(c)
            i += 1
    return out


def row(valid, points, raw):
    return "%d | %s | %s" % (1 if valid else 0, " ".join(str(c) for c in points), " ".join(str(b) for b in raw))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def run_python(texts):
    vt = load("valid_text_vd", os.path.join(ROOT, "implementations", "python", "level-0", "valid_text", "__init__.py"))
    return [row(vt.valid(t), [ord(c) for c in vt.repaired(t)], vt.repaired(t).encode("utf-8", "surrogatepass")) for t in texts]


def run_lunna(texts):
    """The lunna brick, run by the lunna interpreter. The bytes are those of lunna's built-in canonical,
    which is what its hash is taken over: "s", the byte count, ":", the bytes."""
    lunna = load("lunna_vd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-0", "valid_text.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    out = []
    for t in texts:
        lunna.STEPS[0] = 0
        raw = lunna.canonical(t)
        out.append(row(fn("valid")(t), fn("repaired")(t), raw[raw.index(b":") + 1:]))
    return out


MAX_DEPTH = 200
BAD = "\ud800"


def value_cases(rng, n):
    """[limit, depth, shape, leaf, side] (see proofs/lean/diff/ValidTextDiff.lean): every shape, leaf
    and side at each depth around the limit, then n at random with small limits."""
    out = [[MAX_DEPTH, depth, shape, leaf, side]
           for depth in (0, 1, MAX_DEPTH - 2, MAX_DEPTH - 1, MAX_DEPTH, MAX_DEPTH + 1, MAX_DEPTH + 2, 1001, 20000)
           for shape in range(3) for leaf in range(5) for side in range(4)]
    out += [[rng.randint(0, 8), rng.randint(0, 10), rng.randrange(3), rng.randrange(5), rng.randrange(4)] for _ in range(n)]
    return out


def built(case, lst=list):
    """The value of a case in Python; lst is tuple for lunna, whose list is a tuple."""
    _, depth, shape, leaf, side = case
    v = ["a", BAD, 1.5, lst(), {"k\udc00": None}][leaf]
    for i in range(depth, 0, -1):
        v = {"k": v} if shape == 1 or (shape == 2 and (i - 1) % 2 == 1) else lst([v])
    return v if side == 0 else lst([BAD, v]) if side == 1 else lst([v, BAD]) if side == 2 else lst(["a", v])


def value_row(too_deep, accepted):
    return "%d %d" % (1 if too_deep else 0, 1 if accepted else 0)


def run_python_values(cases):
    vt = load("valid_text_vd", os.path.join(ROOT, "implementations", "python", "level-0", "valid_text", "__init__.py"))
    return [value_row(vt.too_deep(built(c), c[0]), vt.valid_value(built(c), c[0])) for c in cases]


def run_lunna_values(cases):
    lunna = load("lunna_vd", os.path.join(ROOT, "implementations", "lunna", "lunna.py"))
    env = lunna.load(os.path.join(ROOT, "implementations", "lunna", "level-0", "valid_text.lunna")).env
    fn = lambda name: (lambda *args: lunna.call(lunna.lookup(env, name, 0), list(args)))
    out = []
    for c in cases:
        lunna.STEPS[0] = 0
        v = built(c, tuple)
        out.append(value_row(fn("too_deep_within")(v, c[0]), fn("valid_value_within")(v, c[0])))
    return out


def one_bad_byte(err):
    return ("\ufffd", err.start + 1)


def reference_bytes(cases):
    codecs.register_error("valid_text_diff_one_byte", one_bad_byte)
    out = []
    for b in cases:
        try:
            b.decode("utf-8")
            ok = True
        except UnicodeDecodeError:
            ok = False
        text = b.decode("utf-8", "valid_text_diff_one_byte")
        out.append(row(ok, [ord(c) for c in text], text.encode("utf-8")))
    return out


def report(what, langs, n, show):
    names = list(langs)
    diffs = [i for i in range(n) if len({langs[l][i] for l in names}) > 1]
    print("%d of %d %s give the same answer in %s" % (n - len(diffs), n, what, ", ".join(names)))
    for i in diffs[:5]:
        print("   case:", show(i))
        for l in names:
            print("   %-10s %s" % (l, langs[l][i]))
    return len(diffs)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    n = int(args[0]) if args else 3000
    rng = random.Random(int(args[1]) if len(args) > 1 else 20261207)
    cases = [rand_text(rng) for _ in range(n)]
    byte_cases = [rand_bytes(rng) for _ in range(n)]
    values = value_cases(rng, n)
    vline = lambda c: "v " + " ".join(str(x) for x in c)
    texts = ["".join(chr(c) for c in case) for case in cases]
    line = lambda points: " ".join(str(c) for c in points)

    lean = lean_rows("ValidTextDiff", [line(c) for c in cases] + [line(joined(c)) for c in cases] + [vline(c) for c in values])
    as_is, with_pairs_joined, lean_values = lean[:n], lean[n:2 * n], lean[2 * n:]
    # What Go holds after its JSON reader: the repair, which is valid and which repair leaves alone.
    after_repair = ["1 | " + r.split(" | ", 1)[1] for r in as_is]
    bad = 0

    langs = {"lean": as_is, "python": run_python(texts), "lunna": run_lunna(texts)}
    if shutil.which("cargo"):
        printed = rust_example("uncode-level0", "valid_text_diff",
                               "".join("p %s\n" % line(c) for c in cases) + "".join("b %s\n" % b.hex() for b in byte_cases)
                               + "".join(vline(c) + "\n" for c in values))
        rust = printed.splitlines()
        langs["rust"] = rust[:n]
    bad += report("texts", langs, n, lambda i: line(cases[i]))
    invalid = sum(r.startswith("0") for r in as_is)

    others = {}
    if shutil.which("node"):
        others["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "valid_text_diff_ts.ts")], ROOT,
                                        {"texts": texts, "values": values})
        bad += report("texts with their pairs joined", {"lean": with_pairs_joined, "typescript": others["typescript"]["texts"]}, n,
                      lambda i: line(cases[i]))
    go = None
    if shutil.which("go"):
        go = run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "valid_text_diff_go"),
                      {"texts": texts, "bytes": [b.hex() for b in byte_cases], "values": values})
        bad += report("texts read from JSON", {"lean": after_repair, "go": go["texts"]}, n, lambda i: line(cases[i]))

    by_bytes = {"reference": reference_bytes(byte_cases)}
    if go is not None:
        by_bytes["go"] = go["bytes"]
    if shutil.which("cargo"):
        by_bytes["rust"] = rust[n:2 * n]
    bad += report("byte texts", by_bytes, n, lambda i: byte_cases[i].hex())

    by_value = {"lean": lean_values, "python": run_python_values(values)}
    if "typescript" in others:
        by_value["typescript"] = others["typescript"]["values"]
    if go is not None:
        by_value["go"] = go["values"]
    if shutil.which("cargo"):
        by_value["rust"] = rust[2 * n:]
    bad += report("values", by_value, len(values), lambda i: vline(values[i]))
    small = [i for i, c in enumerate(values) if c[1] <= 12]
    bad += report("values up to 12 deep", {"lean": [lean_values[i] for i in small],
                                           "lunna": run_lunna_values([values[i] for i in small])}, len(small), lambda i: vline(values[small[i]]))
    print("of the %d values %d are too deep, %d are accepted and %d are refused for their text alone" % (
        len(values), sum(r == "1 0" for r in lean_values), sum(r == "0 1" for r in lean_values), sum(r == "0 0" for r in lean_values)))
    print("%d of the %d texts and %d of the %d byte texts are not valid" %
          (invalid, n, sum(r.startswith("0") for r in by_bytes["reference"]), n))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
