#!/usr/bin/env python3
"""Write proofs/lean/LIBRARY.md: how to use the Lean library, and an index of everything in it.

The index is read from the Lean files themselves: every definition and theorem, with the plain
sentence written above it. `--check` fails if the file on disk differs, so the index cannot drift.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LEAN = os.path.join(ROOT, "proofs", "lean")
OUT = os.path.join(LEAN, "LIBRARY.md")
ORDER = ["LevelNeg3", "LevelNeg2", "Level0", "Level1", "Level2", "Level3", "Level4", "Level5", "Level6", "Level7", "Level8", "Level9", "Level10"]
TITLE = {"LevelNeg3": "Level −3: the mathematics under the bricks", "LevelNeg2": "Level −2: storage and a crash", "Level0": "Level 0: the 20 smallest bricks",
         "Level1": "Level 1: 22 of 23 bricks", "Level2": "Level 2: all 16 bricks", "Level3": "Level 3: all 11 bricks", "Level4": "Level 4: all 8 bricks", "Level5": "Level 5: all 5 bricks", "Level6": "Level 6: all 3 bricks", "Level7": "Level 7: all 3 bricks", "Level8": "Level 8: all 3 bricks", "Level9": "Level 9: all 3 bricks", "Level10": "Level 10: all 3 bricks"}
DECL = re.compile(r"^(theorem|def|abbrev|structure|inductive)\s+([^\s:({\[]+)")


def first_sentence(doc):
    doc = " ".join(doc.split())
    m = re.match(r"(.+?\.)(\s|$)", doc)
    return m.group(1) if m else doc


def read(name):
    lines = open(os.path.join(LEAN, "Uncode", name + ".lean"), encoding="utf-8").read().split("\n")
    opening = {"Level1": "tap and memo", "Level2": "record", "Level3": "gate"}.get(name, "opening definitions")
    namespace, heading, groups, doc, in_doc, buf = "", opening, [], None, False, []
    groups.append((heading, []))
    for line in lines:
        if line.startswith("namespace "):
            namespace = line.split()[1]
        if line.startswith("/-! ## "):
            heading = line[len("/-! ## "):].split(" -/")[0].strip()
            groups.append((heading, []))
        if line.startswith("/--"):
            in_doc, buf = True, []
        if in_doc:
            buf.append(line.replace("/--", "").replace("-/", ""))
            if "-/" in line:
                in_doc, doc = False, " ".join(buf)
            continue
        m = DECL.match(line)
        if m:
            groups[-1][1].append((m.group(1), m.group(2), first_sentence(doc) if doc else ""))
            doc = None
        elif line.strip() and not line.startswith(("@[", "variable", "open ", "section", "end ", "universe", "set_option")):
            doc = None if not line.startswith(" ") else doc
    return namespace, [g for g in groups if g[1]]


def build():
    parts, totals = [], {"theorem": 0, "other": 0}
    for name in ORDER:
        namespace, groups = read(name)
        n_thm = sum(1 for _, ds in groups for d in ds if d[0] == "theorem")
        n_def = sum(1 for _, ds in groups for d in ds if d[0] != "theorem")
        totals["theorem"] += n_thm
        totals["other"] += n_def
        parts.append(f"\n## {TITLE[name]}\n\n`import Uncode.{name}`, namespace `{namespace}`. {n_def} definitions, {n_thm} theorems.\n")
        for heading, decls in groups:
            parts.append(f"\n### {heading}\n")
            defs = [d for d in decls if d[0] != "theorem"]
            thms = [d for d in decls if d[0] == "theorem"]
            if defs:
                parts.append("\nDefinitions:\n")
                parts += [f"- `{n}`{': ' + s if s else ''}" for _, n, s in defs]
            if thms:
                parts.append("\nTheorems:\n")
                parts += [f"- `{n}`: {s}" for _, n, s in thms if s]
                bare = [f"`{n}`" for _, n, s in thms if not s]
                if bare:
                    parts.append(f"- Without a sentence (the name says it, or it is a helper step): {', '.join(bare)}")
    head = open(os.path.join(LEAN, "LIBRARY.head.md"), encoding="utf-8").read()
    head = head.replace("{THEOREMS}", str(totals["theorem"])).replace("{DEFINITIONS}", str(totals["other"]))
    return head.rstrip("\n") + "\n\n# Index\n\nGenerated from the Lean files by `scripts/build_lean_index.py`. Do not edit below this line by hand.\n" + "\n".join(parts) + "\n"


text = build()
if "--check" in sys.argv:
    on_disk = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
    if on_disk != text:
        print("proofs/lean/LIBRARY.md is out of date: run python3 scripts/build_lean_index.py")
        sys.exit(1)
    print("library index ok")
else:
    open(OUT, "w", encoding="utf-8").write(text)
    print(f"wrote {OUT}")
