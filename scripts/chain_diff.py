"""Compare chain with its Lean definitions, on random logs and random damage to them.

The rules of chain (proofs/lean/Uncode/Level1.lean: what is built verifies and gives its entries back; a
changed entry breaks the chain unless two entries have one seal; the head pins the whole history) are about
`chainBuild`, `chainValid`, `chainHead` and `chainTamper`. This runs those four, through Lean's interpreter
(proofs/lean/diff/ChainDiff.lean), beside chain in Python, TypeScript, Go, Rust and lunna.
Not a proof that the code is right: a check that they agree on every case tried.

    python3 scripts/chain_diff.py [cases] [seed]        needs lean on PATH; node, go and cargo when present

The theorems hold for any seal. Here Lean gets the real one, as a table: for every pair of a seal and an
entry that comes up in a case, what the Python level 0 hash answers for `[prev, entry]`. The table is made
here from the words of the spec and not by chain, and Lean says "no row" for a pair that is not in it. So the
seals and heads compared are the real ones, and Lean's part does not check hash itself (scripts/hash_diff.py
compares that between the languages).

A case is a log of 0 to 7 entries and 0 to 8 edits. An edit starts from the newest chain or an older one, so
one chain is often added to twice. The edits: add an entry; change one and leave the seals (`chainTamper`),
or seal that link again, or write every later link again; point a link at another seal, and seal it again or
not; give it another seal; take links out of the middle, the front or the end; swap two; put in a copy. The
other seal is that of some link, genesis, an empty text, or the one that stood there in capitals, one
character short, or with another last character. Entries come from a small pool in which some are the same
content written differently (1 and 1.0, keys in another order: no change to a chain), some are close (1 and
"1", nothing and false and ""), and some have no seal: a function, and a value nested 200 deep, which is one
too many inside the list that is sealed.

Compared, for every chain of a case, and only after the last edit, so that a chain that changed under a
later one would show: the first broken link, whether it verifies, its head, the head of a chain built anew
from its entries, the entries themselves (by the first 8 characters of their hash) and the first 8 characters
of every link's two seals. Lean has no function for the first broken link: it is the last link of the shortest
beginning that `chainValid` refuses. `chainHead` is a head of entries: the head of a broken chain is its last
seal, as the spec says. An edit that would seal an entry with no hash must be an error (`!`) and changes
nothing; in Lean the seal of such an entry is the word "none", which no link carries. Python gets an edited
chain as a list, as if read back from a file, and any other as the tuple `append` gave.

A case ends with one of its chains hurt in a way the types of the model, Go and Rust forbid: a link with a
part missing or that is no link, or something else than a list in the place of the chain. Python, TypeScript
and lunna must find it broken at that link, or at 0 when it is no list, unless an earlier link is broken. For
Lean it is a link whose seal is no hash. Go and Rust are not asked, and Lean's answer is put in their row. When
every chain of the case is empty there is nothing to hurt, and the empty chain is asked about once more.

Left out: the words of an error; an entry that holds text that is not valid (scripts/hash_diff.py
--surrogates compares hash on it).
"""
import os
import random
import re
import shutil
import struct
import sys
from types import SimpleNamespace

from diff_common import ROOT, lean_rows, lunna_model, python_brick, report, run_json, rust_example

HASH = python_brick(0, "hash").hash_value
GENESIS = "0" * 64


def text(s):
    return "s" + s.encode().hex()


def number(x):
    return "d" + struct.pack(">d", x).hex()


# Values as the tokens every driver reads: n t f F (a function) i<whole number> d<bits of a double> s<UTF-8 in
# hex>, l<count> and its items, o<count> and its keys and values, w<depth> and the value under so many lists.
# Those between two brackets have the same content.
SAME = [["i1", number(1.0)], ["i0", number(0.0), number(-0.0)], [number(float("nan"))], [number(0.1)], ["n"], ["f"], ["t"], [text("")],
        [text("a")], [text("1")], [text("\U0001F600")], ["l0"], ["o0"], ["l1 i1", "l1 " + number(1.0)], ["l1 " + text("a")],
        ["i9007199254740992", number(2.0 ** 53)], [number(1e300)], [number(float("inf"))], ["w199 " + text("a")],
        ["o2 %s i1 %s i2" % (text("a"), text("b")), "o2 %s i2 %s i1" % (text("b"), text("a"))],
        ["o2 %s %s %s %s" % (text("who"), text("ana"), text("did"), text("pay")), "o2 %s %s %s %s" % (text("did"), text("pay"), text("who"), text("ana"))]]
NO_SEAL = ["F", "l2 i1 F", "w200 " + text("a"), "w199 o0"]


def some_case(rng):
    pool = [v for group in rng.sample(SAME, rng.randint(2, 5)) for v in group]
    values = pool + [rng.choice(NO_SEAL)]
    case = {"values": values, "xs": [rng.randrange(len(pool)) for _ in range(rng.choice([0, 1, 2, 3, 3, 4, 5, 6, 7]))], "edits": []}
    seals = Seals(values)
    chains = play(seals, case)
    kind = at = i = j = None
    for _ in range(rng.randint(0, 8)):
        if kind == "e" and j == len(pool) and rng.random() < .5:  # that link has an entry with no hash: now no seal either
            at, kind, j = len(chains) - 1, "s", len(chains[-1][1]) + 1
        else:
            if kind != "a" or rng.random() < .5:  # or else one more entry added to the same chain as the last
                at = len(chains) - 1 if rng.random() < .6 else rng.randrange(len(chains))
                kind = rng.choice("aaaeeeefffrrppqqsssxxxwwd")
            n = len(chains[at][1])
            i = rng.randrange(n) if n and rng.random() < .97 else n
            if kind in "pqs":  # the seal of a link, or one of the five other texts
                j = rng.randrange(n or 1) if rng.random() < .4 else n + rng.choice([0, 1, 1, 2, 3, 4])
            elif kind in "wdx":
                j = rng.choice([1, 1, 2, n]) if kind == "x" else rng.randrange(n or 1)
            else:  # a value, the last of which has no hash
                j = rng.randrange(len(pool)) if rng.random() < (.7 if kind == "e" else .88) else len(pool)
        case["edits"].append((kind, at, i, j))
        chains.append(tried(seals, chains[at][1], kind, i, j))
    whole = [k for k, (_, c) in enumerate(chains) if c] or [0]
    at, j = rng.choice(whole), rng.choice([0, 0, 1, 1, 2, 3, 3, 4, 5, 6, 7, 8, 9, 10])
    case["harm"] = at, 0 if j > 5 else rng.randrange(len(chains[at][1]) or 1), j
    case["rows"] = seals.table(chains)
    return case


def play(brick, case):
    """Every chain of a case: the one built, then one per edit; each with "!" when its edit was an error."""
    chains = [("", brick.build([brick.values[x] for x in case["xs"]]))]
    for kind, at, i, j in case["edits"]:
        chains.append(tried(brick, chains[at][1], kind, i, j))
    return chains


def tried(brick, chain, kind, i, j):
    try:
        new = change(brick, chain, kind, i, j)
    except brick.refusal:
        return "!", chain
    return "", new if kind == "a" else brick.handed(new)


def other(c, old, j):
    """Another text in the place of the seal `old`; proofs/lean/diff/ChainDiff.lean says which."""
    return ([link["seal"] for link in c] + [GENESIS, "", old.upper(), old[:-1], old[:-1] + "x"])[j]


def change(brick, c, kind, i, j):
    """One edit; proofs/lean/diff/ChainDiff.lean says in words what each letter does."""
    if kind == "a":
        return brick.append(c, brick.values[j])
    if i >= len(c):
        return c
    link = c[i]
    if kind == "e":
        return brick.tamper(c, i, brick.values[j])
    if kind == "r":
        out = c[:i]
        for e in [brick.values[j]] + [x["entry"] for x in c[i + 1:]]:
            out = brick.append(out, e)
        return out
    if kind == "x":
        return c[:i] + c[i + j:]
    if kind == "d":
        return [*c[:i], c[j], *c[i:]]
    if kind == "w":
        return [c[j] if k == i else link if k == j else x for k, x in enumerate(c)]
    if kind == "f":
        link = {"entry": brick.values[j], "prev": link["prev"], "seal": brick.seal(link["prev"], brick.values[j])}
    elif kind == "p":
        prev = other(c, link["prev"], j)
        link = {"entry": link["entry"], "prev": prev, "seal": brick.seal(prev, link["entry"])}
    elif kind == "q":
        link = dict(link, prev=other(c, link["prev"], j))
    else:
        link = dict(link, seal=other(c, link["seal"], j))
    return [*c[:i], link, *c[i + 1:]]


def harmed(brick, c, i, j):
    """The chain with link i hurt in a way the types of Go and Rust forbid. 0: no entry, and the seal of nothing. 1:
    the same, in TypeScript with the seal of undefined, which has a hash of its own there. 2: no prev. 3: no prev,
    and a seal made without one. 4: no seal. 5: nothing in the place of the link. From 6 on the chain itself is no
    list: its first link alone, an empty text, an empty object, nothing, a number."""
    if i >= len(c):
        return c
    entry, prev, seal = (c[i][k] for k in ("entry", "prev", "seal"))
    if j > 5:
        return [c[i], "", {}, None, 0][j - 6]
    if j < 2:
        link = {"prev": prev, "seal": brick.seal(prev, None)}
    elif j < 4:
        link = {"entry": entry, "seal": seal if j == 2 else attempt(lambda: brick.seal(None, entry), brick.refusal)}
    else:
        link = {"entry": entry, "prev": prev} if j == 4 else None
    return brick.handed([*c[:i], link, *c[i + 1:]])


def tamper(c, i, e):
    return tuple(dict(link, entry=e) if k == i else link for k, link in enumerate(c))


class Seals:
    """Chains of the numbers of the values, whose seals are written down as Lean's table."""
    refusal, handed = TypeError, tuple

    def __init__(self, values):
        self.natives, self.values, self.rows, self.tamper = [native(v) for v in values], range(len(values)), {}, tamper

    def seal(self, prev, e):
        key = "%s:%d" % (prev, e)
        if key not in self.rows:
            self.rows[key] = attempt(lambda: HASH([prev, self.natives[e]]), TypeError)
        if self.rows[key] == "none":
            raise TypeError("no seal")
        return self.rows[key]

    def append(self, c, e):
        prev = c[-1]["seal"] if c else GENESIS
        return c + ({"entry": e, "prev": prev, "seal": self.seal(prev, e)},)

    def build(self, es):
        c = ()
        for e in es:
            c = self.append(c, e)
        return c

    def table(self, chains):
        """Every seal Lean looks up: each link's own, and those of a chain built anew from the entries."""
        for _, c in chains:
            for link in c:
                attempt(lambda: self.seal(link["prev"], link["entry"]), TypeError)
            attempt(lambda: self.build([link["entry"] for link in c]), TypeError)
        return " ".join("%s:%s" % row for row in self.rows.items())


def attempt(f, refusal, word="none"):
    try:
        return f()
    except refusal:
        return word


def native(tokens):
    """The value a language would hold: a list is a tuple, a function is any function."""
    def read(ts):
        t = next(ts)
        tag, rest = t[0], t[1:]
        if tag in "ntfF":
            return {"n": None, "t": True, "f": False, "F": len}[tag]
        if tag in "id":
            return int(rest) if tag == "i" else struct.unpack(">d", bytes.fromhex(rest))[0]
        if tag == "s":
            return bytes.fromhex(rest).decode()
        if tag == "l":
            return tuple(read(ts) for _ in range(int(rest)))
        if tag == "o":
            return {read(ts): read(ts) for _ in range(int(rest))}
        v = read(ts)
        for _ in range(int(rest)):
            v = (v,)
        return v
    return read(iter(tokens.split()))


def fingerprint(value, hashed, refusal):
    return attempt(lambda: hashed(value), refusal)[:8]


def commas(xs):
    return ",".join(xs) or "-"


def verdict(brick, c):
    return "%s %s" % tuple(attempt(f, brick.refusal, "error") for f in (
        lambda: brick.first_broken(c), lambda: {True: "valid", False: "broken"}[brick.verify(c)]))


def shown(brick, mark, c):
    es = brick.entries(c)
    return " ".join([mark + verdict(brick, c), brick.head(c), attempt(lambda: brick.head(brick.build(es)), brick.refusal),
                     commas(fingerprint(e, brick.hashed, brick.refusal) for e in es),
                     commas("%s/%s" % (link["prev"][:8], link["seal"][:8]) for link in c)])


def run(cases, **brick):
    rows = []
    for case in cases:
        b = SimpleNamespace(values=[native(v) for v in case["values"]], **brick)
        chains = play(b, case)
        at, i, j = case["harm"]
        rows.append(" | ".join([shown(b, mark, c) for mark, c in chains] + [verdict(b, harmed(b, chains[at][1], i, j))]))
    return rows


def run_python(cases):
    c = python_brick(1, "chain")
    return run(cases, append=c.append, build=lambda es: c.build(iter(es)), head=c.head, entries=c.entries, first_broken=c.first_broken,
               verify=c.verify, seal=c._seal, tamper=tamper, handed=list, hashed=HASH, refusal=TypeError)


def run_lunna(cases):
    f = lunna_model(1, "chain")
    lunna = f.lunna
    return run(cases, append=f("append"), build=lambda es: f("build")(tuple(es)), head=f("head"), entries=f("entries"),
               first_broken=f("first_broken"), verify=f("verify"), seal=f("seal_of"), tamper=f("with_entry"), handed=tuple,
               hashed=lunna.b_hash, refusal=lunna.LunnaError)


def and_lean(want, rows):
    """Go and Rust are not asked about the harmed chain, which ends a row: Lean's words stand there."""
    return [row + " | " + w.rsplit(" | ", 1)[1] for w, row in zip(want, rows)]


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 20261225)
    cases = [some_case(rng) for _ in range(n)]
    played = ["%s ; %s ; %d:%d:%d" % (" ".join(map(str, c["xs"])), " ".join("%s%d:%d:%d" % e for e in c["edits"]), *c["harm"]) for c in cases]
    lines = ["%s ; %s" % (" , ".join(c["values"]), p) for c, p in zip(cases, played)]
    want = []  # Lean says which value an entry is; the languages say its hash
    for c, row in zip(cases, lean_rows("ChainDiff", ["%s ; %s" % (p, c["rows"]) for c, p in zip(cases, played)])):
        prints = [fingerprint(native(v), HASH, TypeError) for v in c["values"]]
        want.append(re.sub(r"#(\d+)", lambda m: prints[int(m[1])], row))
    langs = {"python": run_python(cases)}
    if shutil.which("node"):
        langs["typescript"] = run_json(["npx", "tsx", os.path.join(ROOT, "scripts", "chain_diff_ts.ts")], ROOT, lines)
    if shutil.which("go"):
        langs["go"] = and_lean(want, run_json(["go", "run", "."], os.path.join(ROOT, "scripts", "chain_diff_go"), lines))
    if shutil.which("cargo"):
        langs["rust"] = and_lean(want, rust_example("uncode-level1", "chain_diff", "".join(x + "\n" for x in lines)).splitlines())
    langs["lunna"] = run_lunna(cases)
    sys.exit(1 if report(langs, want, lines.__getitem__, "%d events" % (sum(1 + len(c["edits"]) for c in cases)), skipped=True) else 0)


if __name__ == "__main__":
    main()
