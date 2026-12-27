#!/usr/bin/env python3
"""Check that the counts in LIBRARY.md and README.md agree with the folders.

Counts the primitives in specs/level-0 to level-10 and the implementations per
language, then compares them with the "Unique primitives" and "Total
implementations" lines, the shelf table and the Languages table in LIBRARY.md
(they stood in README.md until 27 Dec 2026), with the three numbers that README.md
still gives, and with the bricks specs/LEVELS.md names. Exit 1 on any difference. Run from anywhere: python3 scripts/check_readme_counts.py
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVELS = range(11)


def specs(level):
    d = os.path.join(ROOT, "specs", f"level-{level}")
    return sorted(p for p in os.listdir(d) if os.path.isdir(os.path.join(d, p)))


def has(lang, level, name):
    base = os.path.join(ROOT, "implementations", lang, f"level-{level}")
    under = name.replace("-", "_")
    if lang == "rust":
        return os.path.exists(os.path.join(base, "src", under + ".rs"))
    if lang == "lunna":
        return any(os.path.exists(os.path.join(base, n + ".lunna")) for n in (name, under))
    for n in {name, under, under + "_"}:
        d = os.path.join(base, n)
        if os.path.isdir(d) and any(not f.startswith((".", "__pycache__")) for f in os.listdir(d)):
            return True
    return False


def main():
    page = open(os.path.join(ROOT, "LIBRARY.md"), encoding="utf-8").read()
    problems = []
    unique = sum(len(specs(l)) for l in LEVELS)
    table, total = {}, 0
    for label, lang in (("TypeScript", "typescript"), ("Python", "python"), ("Go", "go"), ("Reasoning", "reasoning"), ("Rust", "rust"), ("lunna", "lunna")):
        table[label] = [sum(has(lang, l, p) for p in specs(l)) for l in LEVELS]
        total += sum(table[label])

    def stated(pattern, what):
        m = re.search(pattern, page)
        if not m:
            problems.append(f"LIBRARY.md has no line for {what}")
            return None
        return int(m.group(1).replace(",", ""))

    for what, pattern, real in (("Unique primitives", r"\*\*Unique primitives\*\* \| ([\d,]+)", unique),
                                ("Total implementations", r"\*\*Total implementations\*\* \| ([\d,]+)", total)):
        said = stated(pattern, what)
        if said is not None and said != real:
            problems.append(f"{what}: LIBRARY.md says {said}, the folders hold {real}")
    for label, real in table.items():
        m = re.search(r"^\| \*\*" + label + r"\*\* \|(.+)\|\s*$", page, re.M)
        if not m:
            problems.append(f"Languages table has no row for {label}")
            continue
        cells = [c.strip().strip("*") for c in m.group(1).split("|")]
        said = [int(c) for c in cells]
        if said != real + [sum(real)]:
            problems.append(f"{label} row: LIBRARY.md says {said}, the folders hold {real + [sum(real)]}")
    problems += shelf_counts(page, table) + levels_page() + prose_counts(page) + front_page(page)
    for line in problems:
        print("DIFFERENT " + line)
    print(f"README and LIBRARY counts {'ok' if not problems else 'differ'}: {unique} primitives, {total} implementations")
    return 1 if problems else 0


def shelf_counts(text, table):
    """The shelf table (a level's count and the bricks it names), the Languages table's Total row and the
    plain "98" in the prose (added 25 Dec 2026: each could be wrong and nothing said so)."""
    problems = []
    for level in LEVELS:
        real = specs(level)
        m = re.search(rf"^\| {level} \| (\d+) \| (.+) \|$", text, re.M)
        if not m:
            problems.append(f"LIBRARY.md's shelf table has no row for level {level}")
            continue
        if int(m.group(1)) != len(real):
            problems.append(f"LIBRARY.md's shelf table says {m.group(1)} bricks at level {level}, the folders hold {len(real)}")
        names = re.sub(r"^[^:,]*: ", "", m.group(2)).split(":")[0].replace(" and others", "").split(", ")
        if set(names) - set(real) or (" and others" not in m.group(2) and set(names) != set(real)):
            problems.append(f"LIBRARY.md's shelf table names {names} at level {level}, the folders hold {real}")
    sums = [sum(row[i] for row in table.values()) for i in range(len(LEVELS))]
    m = re.search(r"^\| \*\*Total\*\* \|(.+)\|\s*$", text, re.M)
    said = [int(c.strip().strip("*")) for c in m.group(1).split("|")] if m else None
    if said != sums + [sum(sums)]:
        problems.append(f"LIBRARY.md's Total row says {said}, the folders hold {sums + [sum(sums)]}")
    unique = sum(len(specs(level)) for level in LEVELS)
    problems += [f"LIBRARY.md says {n} {what}, the folders hold {unique}"
                 for n, what in re.findall(r"\b(\d+) (small pieces of software|small parts|bricks from a checkout)", text) if int(n) != unique]
    return problems


def front_page(page):
    """The README is one page since 27 Dec 2026, and gives three numbers of LIBRARY.md, which are checked there."""
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        text = fh.read()
    problems = []
    for what, here, there in (("parts", r"A library of (\d+) small parts", r"\*\*Unique primitives\*\* \| (\d+)"), ("theorems", r"(\d+) theorems", r"`proofs/lean` holds (\d+) theorems"),
                              ("faults", r"the (\d+) faults", r"\*\*What the review found:\*\* (\d+) faults")):
        told, real = re.search(here, text), re.search(there, page)
        if not told or not real or told.group(1) != real.group(1):
            problems.append(f"README.md gives {told and told.group(1)} {what}, LIBRARY.md {real and real.group(1)}")
    return problems


def levels_page():
    """specs/LEVELS.md, which the LIBRARY.md says describes every level, must name each level's bricks and
    count them (added 25 Dec 2026: it ended at level 5 and left out bug-detector, toolbox and kept-machine)."""
    with open(os.path.join(ROOT, "specs", "LEVELS.md"), encoding="utf-8") as fh:
        text = fh.read()
    problems = []
    for level in LEVELS:
        real = specs(level)
        part = re.search(rf"^## Level {level}: .*?(?=^## |\Z)", text, re.M | re.S)
        named = sorted(re.findall(r"^([a-z][a-z-]*) +— ", part.group(0), re.M)) if part else []
        if set(named) != set(real):
            problems.append(f"specs/LEVELS.md, level {level}: these differ from the folders: {sorted(set(named) ^ set(real))}")
        row = re.search(rf"^\| {level} \|[^|]*\| (\d+) \|", text, re.M)
        if not row or int(row.group(1)) != len(real):
            problems.append(f"specs/LEVELS.md's summary says {row and row.group(1)} at level {level}, the folders hold {len(real)}")
    return problems


def prose_counts(text):
    """The fault and theorem counts in the LIBRARY.md's prose, against BUGS.md's running line and the Lean
    files (added 30 Nov 2026: the page said 359 faults and 942 theorems when there were 487 and 997)."""
    problems = []
    lean = os.path.join(ROOT, "proofs", "lean", "Uncode")
    theorems = 0
    for name in os.listdir(lean):
        if name.endswith(".lean"):
            with open(os.path.join(lean, name), encoding="utf-8") as fh:
                theorems += len(re.findall(r"^(?:theorem|lemma) ", fh.read(), re.M))
    m = re.search(r"`proofs/lean` holds (\d+) theorems", text)
    if not m:
        problems.append("LIBRARY.md no longer says how many theorems `proofs/lean` holds")
    elif int(m.group(1)) != theorems:
        problems.append(f"LIBRARY.md says {m.group(1)} theorems, the Lean files hold {theorems}")
    with open(os.path.join(ROOT, "BUGS.md"), encoding="utf-8") as fh:
        run = re.search(r"^Running figures[^:]*: (\d+) items; A (\d+), B (\d+), C (\d+), L (\d+);", fh.read(), re.M)
    said = re.search(r"\*\*What the review found:\*\* (\d+) faults listed in `BUGS.md`: (\d+) failed the spec as it stood, (\d+) were "
                     r"choices where the spec was silent, (\d+) were wrong statements in the specs, (\d+) were missing parts", text)
    if not run:
        problems.append("BUGS.md has no 'Running figures' line to check LIBRARY.md against")
    elif not said:
        problems.append("LIBRARY.md's 'What the review found' line is not in the form this check reads")
    else:
        n, a, b, c, l = map(int, run.groups())
        if n != a + b + c + l:
            problems.append(f"BUGS.md's running figures do not add up: {n} items, but A+B+C+L is {a + b + c + l}")
        if tuple(map(int, said.groups())) != (n, a, b, l, c):
            problems.append(f"LIBRARY.md says {said.groups()} (items, A, B, L, C); BUGS.md says {(n, a, b, l, c)}")
    return problems + compared_counts(text)


def compared_counts(text):
    """How many bricks are compared with their Lean definition, and by how many scripts (added 24 Dec
    2026: the page said 85 bricks and 46 scripts; three of those scripts run no Lean)."""
    import build_catalog
    compared = {name: [s for s, _ in runs if build_catalog.runs_lean(s)] for name, runs in build_catalog.comparisons().items()}
    names = [name for _, name in build_catalog.bricks()]
    with_lean = sum(1 for name in names if compared.get(name))
    scripts = len({s.split()[0] for runs in compared.values() for s in runs})
    said = re.search(r"for (\d+) bricks the Lean definition itself is run beside the code.*?\((\d+) scripts in the test suite.*?The other (\d+) are not compared with Lean", text, re.S)
    left = re.search(r"^2\. (\d+) bricks have no comparison with their Lean definition", text, re.M)
    split = re.search(r"covers (\d+) plain functions.*?three \(hash, record, signature\) are compared between the languages(?:, and (\d+) are held by tests)?", text, re.S)
    if not said or not left or not split:
        return ["LIBRARY.md's lines on what is compared with Lean are not in the form this check reads"]
    pure = sum(1 for name in names if any("pure_diff" in s for s in compared.get(name, [])))
    real = (with_lean, scripts, len(names) - with_lean, len(names) - with_lean, pure, len(names) - with_lean - 3)
    stated = tuple(int(n or 0) for n in said.groups() + left.groups() + split.groups())  # nothing said: none by hand only
    return [] if stated == real else [f"LIBRARY.md says {stated} (bricks compared with Lean, scripts, bricks not, bricks not again, by pure_diff, by hand only); the scripts say {real}"]


if __name__ == "__main__":
    sys.exit(main())
