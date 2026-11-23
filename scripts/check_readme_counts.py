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
    for line in problems:
        print("DIFFERENT " + line)
    print(f"README counts {'ok' if not problems else 'differ'}: {unique} primitives, {total} implementations")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
