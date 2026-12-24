#!/usr/bin/env python3
"""Check that README.md's counts agree with the folders.

Counts the primitives in specs/level-0 to level-10 and the implementations per
language, then compares them with the "Unique primitives" and "Total
implementations" lines and the Languages table in README.md. Exit 1 on any
difference. Run from anywhere: python3 scripts/check_readme_counts.py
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
    readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    problems = []
    unique = sum(len(specs(l)) for l in LEVELS)
    table, total = {}, 0
    for label, lang in (("TypeScript", "typescript"), ("Python", "python"), ("Go", "go"), ("Reasoning", "reasoning"), ("Rust", "rust"), ("lunna", "lunna")):
        table[label] = [sum(has(lang, l, p) for p in specs(l)) for l in LEVELS]
        total += sum(table[label])

    def stated(pattern, what):
        m = re.search(pattern, readme)
        if not m:
            problems.append(f"README has no line for {what}")
            return None
        return int(m.group(1).replace(",", ""))

    for what, pattern, real in (("Unique primitives", r"\*\*Unique primitives\*\* \| ([\d,]+)", unique),
                                ("Total implementations", r"\*\*Total implementations\*\* \| ([\d,]+)", total)):
        said = stated(pattern, what)
        if said is not None and said != real:
            problems.append(f"{what}: README says {said}, the folders hold {real}")
    for label, real in table.items():
        m = re.search(r"^\| \*\*" + label + r"\*\* \|(.+)\|\s*$", readme, re.M)
        if not m:
            problems.append(f"Languages table has no row for {label}")
            continue
        cells = [c.strip().strip("*") for c in m.group(1).split("|")]
        said = [int(c) for c in cells]
        if said != real + [sum(real)]:
            problems.append(f"{label} row: README says {said}, the folders hold {real + [sum(real)]}")
    problems += prose_counts(readme)
    for line in problems:
        print("DIFFERENT " + line)
    print(f"README counts {'ok' if not problems else 'differ'}: {unique} primitives, {total} implementations")
    return 1 if problems else 0


def prose_counts(text):
    """The fault and theorem counts in the README's prose, against BUGS.md's running line and the Lean
    files (added 30 Nov 2026: the README said 359 faults and 942 theorems when there were 487 and 997)."""
    problems = []
    lean = os.path.join(ROOT, "proofs", "lean", "Uncode")
    theorems = 0
    for name in os.listdir(lean):
        if name.endswith(".lean"):
            with open(os.path.join(lean, name), encoding="utf-8") as fh:
                theorems += len(re.findall(r"^(?:theorem|lemma) ", fh.read(), re.M))
    m = re.search(r"`proofs/lean` holds (\d+) theorems", text)
    if not m:
        problems.append("README no longer says how many theorems `proofs/lean` holds")
    elif int(m.group(1)) != theorems:
        problems.append(f"README says {m.group(1)} theorems, the Lean files hold {theorems}")
    with open(os.path.join(ROOT, "BUGS.md"), encoding="utf-8") as fh:
        run = re.search(r"^Running figures[^:]*: (\d+) items; A (\d+), B (\d+), C (\d+), L (\d+);", fh.read(), re.M)
    said = re.search(r"\*\*What the review found:\*\* (\d+) faults listed in `BUGS.md`: (\d+) failed the spec as it stood, (\d+) were "
                     r"choices where the spec was silent, (\d+) were wrong statements in the specs, (\d+) were missing parts", text)
    if not run:
        problems.append("BUGS.md has no 'Running figures' line to check the README against")
    elif not said:
        problems.append("README's 'What the review found' line is not in the form this check reads")
    else:
        n, a, b, c, l = map(int, run.groups())
        if n != a + b + c + l:
            problems.append(f"BUGS.md's running figures do not add up: {n} items, but A+B+C+L is {a + b + c + l}")
        if tuple(map(int, said.groups())) != (n, a, b, l, c):
            problems.append(f"README says {said.groups()} (items, A, B, L, C); BUGS.md says {(n, a, b, l, c)}")
    return problems + compared_counts(text)


def compared_counts(text):
    """How many bricks are compared with their Lean definition, and by how many scripts (added 24 Dec
    2026: the README said 85 bricks and 46 scripts; three of those scripts run no Lean)."""
    import build_catalog
    compared = {name: [s for s, _ in runs if build_catalog.runs_lean(s)] for name, runs in build_catalog.comparisons().items()}
    names = [name for _, name in build_catalog.bricks()]
    with_lean = sum(1 for name in names if compared.get(name))
    scripts = len({s.split()[0] for runs in compared.values() for s in runs})
    said = re.search(r"for (\d+) bricks the Lean definition itself is run beside the code.*?\((\d+) scripts in the test suite.*?The other (\d+) are not compared with Lean", text, re.S)
    left = re.search(r"^2\. (\d+) bricks have no comparison with their Lean definition", text, re.M)
    if not said or not left:
        return ["README's lines on what is compared with Lean are not in the form this check reads"]
    real = (with_lean, scripts, len(names) - with_lean, len(names) - with_lean)
    stated = tuple(map(int, said.groups() + left.groups()))
    return [] if stated == real else [f"README says {stated} (bricks compared with Lean, scripts, bricks not, bricks not again); the scripts say {real}"]


if __name__ == "__main__":
    sys.exit(main())
