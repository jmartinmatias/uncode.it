#!/usr/bin/env python3
"""Write proofs/lean/library.json: the library as a graph, for people and for programs.

Bricks, the definitions and theorems in each with their plain sentence, and what each one
uses. The "uses" links come from Lean itself (proofs/lean/Graph.lean prints what every checked
term mentions), so they are exact. `--check` fails if the file on disk differs.
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
LEAN = os.path.join(ROOT, "proofs", "lean")
OUT = os.path.join(LEAN, "library.json")
ORDER = [("LevelNeg3", "-3"), ("LevelNeg2", "-2"), ("Level0", "0"), ("Level1", "1"), ("Level2", "2"), ("Level3", "3"), ("Level4", "4"), ("Level5", "5"), ("Level6", "6"), ("Level7", "7"), ("Level8", "8"), ("Level9", "9"), ("Level10", "10")]
OPENING = {"Level1": "tap and memo", "Level2": "record", "Level3": "gate", "LevelNeg3": "laws", "LevelNeg2": "storage", "Level0": "level 0", "Level4": "level 4", "Level5": "level 5", "Level6": "level 6", "Level7": "level 7", "Level8": "level 8", "Level9": "level 9", "Level10": "level 10"}
# One plain line for the bricks whose section heading in the Lean file has none.
PLAIN = {
    "L-3/Category theory": "Laws about chaining functions one after the other",
    "L-3/Lambda calculus": "Laws about calling a function with a value",
    "L0/identity": "Gives back what it was given",
    "L0/constant": "Always gives the same answer, whatever it is asked",
    "L0/apply": "Call a function with a value",
    "L0/flip": "Swap the two inputs of a function",
    "L0/curry and partial": "Feed a function its inputs one at a time, or some now and the rest later",
    "L0/pair": "Two values kept together",
    "L0/compareBy and reverseCompare": "Order things by a key, or back to front",
    "L2/record": "A log entry that says who did what, under which rule, and when",
    "L3/gate": "An action runs only when its rule allows it, with real approval, and at most once",
}
DECL = re.compile(r"^(theorem|def|abbrev|structure|inductive)\s+([^\s:({\[]+)")


def first_sentence(doc):
    doc = " ".join(doc.split())
    m = re.match(r"(.+?\.)(\s|$)", doc)
    return m.group(1) if m else doc


def parse(name, level):
    """Bricks of one file: heading, plain line, and declarations with full names."""
    lines = open(os.path.join(LEAN, "Uncode", name + ".lean"), encoding="utf-8").read().split("\n")
    stack, bricks, doc, in_doc, buf = [], [], None, False, []
    current = {"heading": OPENING[name], "decls": []}
    bricks.append(current)
    for line in lines:
        m = re.match(r"^namespace\s+(\S+)", line)
        if m:
            stack.append(m.group(1))
            continue
        m = re.match(r"^end\s+(\S+)", line)
        if m and stack and stack[-1] == m.group(1):
            stack.pop()
            continue
        if line.startswith("/-! ## "):
            current = {"heading": line[len("/-! ## "):].split(" -/")[0].strip(), "decls": []}
            bricks.append(current)
        if line.startswith("/--"):
            in_doc, buf = True, []
        if in_doc:
            buf.append(line.replace("/--", "").replace("-/", ""))
            if "-/" in line:
                in_doc, doc = False, " ".join(buf)
            continue
        m = DECL.match(line)
        if m:
            kind = "theorem" if m.group(1) == "theorem" else "definition"
            short = m.group(2)
            current["decls"].append({"kind": kind, "name": short, "full": ".".join(stack + [short]),
                                     "says": first_sentence(doc) if doc else "", "_type": m.group(1) in ("structure", "inductive")})
            doc = None
        elif line.strip() and not line.startswith((" ", "@[", "variable", "open ", "section", "universe", "set_option")):
            doc = None
    out = []
    for b in bricks:
        if not b["decls"]:
            continue
        title = re.split(r":| \(|, on |, as ", b["heading"])[0].strip()
        plain = b["heading"][len(title):].lstrip(":, ").strip()
        if plain.startswith("(") and plain.endswith(")"):
            plain = plain[1:-1]
        brick_id = f"L{level}/{title}"
        plain = plain[:1].upper() + plain[1:] if plain else PLAIN.get(brick_id, "")
        out.append({"id": brick_id, "level": level, "file": f"Uncode/{name}.lean", "title": title,
                    "plain": plain, "decls": b["decls"]})
    return out


def lean_links():
    run = subprocess.run(["lake", "env", "lean", "Graph.lean"], cwd=LEAN, capture_output=True, text=True)
    if run.returncode != 0:
        sys.exit("Graph.lean failed:\n" + (run.stdout + run.stderr)[-2000:])
    links = {}
    for line in run.stdout.split("\n"):
        if line.startswith("GRAPH|"):
            _, name, _kind, deps = line.split("|", 3)
            links[name] = [d for d in deps.split(",") if d]
    return links


def build():
    bricks = [b for name, level in ORDER for b in parse(name, level)]
    owner_brick, written, types = {}, set(), set()
    for b in bricks:
        for d in b["decls"]:
            written.add(d["full"])
            owner_brick[d["full"]] = b["id"]
            if d.pop("_type"):
                types.add(d["full"])
    links = lean_links()

    def owner(const):
        """The hand-written declaration a constant belongs to: itself, or the one it was derived from."""
        parts = const.split(".")
        for n in range(len(parts), 0, -1):
            if ".".join(parts[:n]) in written:
                return ".".join(parts[:n])
        return None

    # everything Lean derived from a declaration (its matchers, equations, fields) counts as that declaration
    uses = {w: set() for w in written}
    for const, deps in links.items():
        src = owner(const)
        if src is None:
            continue
        for dep in deps:
            # A use counts when it names a hand-written declaration, or a field or constructor
            # of a hand-written type. Lean's internal helpers (X.match_1 and the like) do not
            # count: Lean shares identical ones between unrelated definitions.
            dst = dep if dep in written else owner(dep)
            if dst and dst != src and (dep in written or dst in types):
                uses[src].add(dst)

    by_id = {b["id"]: b for b in bricks}
    for b in bricks:
        b["builds_on"], b["used_by"] = set(), set()
    for b in bricks:
        for d in b["decls"]:
            d["uses"] = sorted(uses[d["full"]])
            for dep in d["uses"]:
                other = owner_brick[dep]
                if other != b["id"]:
                    b["builds_on"].add(other)
                    by_id[other]["used_by"].add(b["id"])
    order = {b["id"]: i for i, b in enumerate(bricks)}
    for b in bricks:
        b["builds_on"] = sorted(b["builds_on"], key=order.get)
        b["used_by"] = sorted(b["used_by"], key=order.get)
    n_thm = sum(1 for b in bricks for d in b["decls"] if d["kind"] == "theorem")
    n_def = sum(1 for b in bricks for d in b["decls"] if d["kind"] == "definition")
    return {
        "about": "The Uncode Lean library as a graph. Bricks hold definitions and theorems; 'uses' lists what each one's checked statement and proof mention, as reported by Lean (proofs/lean/Graph.lean). The theorems are about hand-written models, not about code.",
        "lean": open(os.path.join(LEAN, "lean-toolchain")).read().strip(),
        "counts": {"bricks": len(bricks), "theorems": n_thm, "definitions": n_def,
                   "links_between_bricks": sum(len(b["builds_on"]) for b in bricks)},
        "bricks": bricks,
    }


text = json.dumps(build(), indent=1, ensure_ascii=False) + "\n"
if "--check" in sys.argv:
    on_disk = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if on_disk != text:
        print("proofs/lean/library.json is out of date: run python3 scripts/build_lean_graph.py")
        sys.exit(1)
    print("library graph ok")
else:
    open(OUT, "w", encoding="utf-8").write(text)
    data = json.loads(text)
    print(f"wrote library.json: {data['counts']}")
