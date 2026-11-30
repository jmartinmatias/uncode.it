#!/usr/bin/env python3
"""Write CHANGELOG.md and reports/choices-to-review.md from BUGS.md, so neither can drift from it.

CHANGELOG.md lists, brick by brick, every change of behaviour since 25 Nov 2026 (commit 508a12c,
where BUGS.md ended at row 203). The second file
holds only the rows of class B: behaviour chosen where the spec was silent, which nobody but the
author of the change has looked at. Added 30 Nov 2026.

    python3 scripts/build_changelog.py           write both files
    python3 scripts/build_changelog.py --check   exit 1 if either is not what BUGS.md gives
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIRST = 204
CLASS = {"A": "fixed", "B": "chosen", "C": "added", "L": "spec corrected"}
# The release these rows belong to. For the next one: add the rows' first number here and a new section.
RELEASE = ("0.1.0", "2026-11-30")
# What the owner decided on 30 Nov 2026 ("defaults") and is not done yet, or was held back. Edit here.
STILL_OPEN = [  # not in this release
    "Decision 2, the long log: a keeper that continues in a new file once its log is long (choice B). Not started; it adds to the keeper and its three checkers and changes nothing that works today.",
    "Decision 11: discoverer, the rest of governor, and levels 9 and 10 do not match their specs; the specs are to be rewritten to the code and the clear parts proved. Not started; no code changes.",
    "Decision 4, held for the owner: the recommended default was to make Python's `Nothing` count as true again. That undoes row 208, which was made to match row 199 (`Err` counts as false), the owner's own earlier word, and brings back `if cache.get(key):` reading a miss as a hit. Not applied without a second yes.",
]


def rows():
    out = []
    with open(os.path.join(ROOT, "BUGS.md"), encoding="utf-8") as fh:
        for line in fh:
            if not re.match(r"\| \d+ \| ", line):
                continue
            f = line.strip().strip("|").split(" | ")
            if len(f) < 10 or int(f[0]) < FIRST:
                continue
            head, tail = [x.strip() for x in f[:4]], [x.strip() for x in f[-5:]]
            if tail[1] not in CLASS:
                continue
            out.append({"n": int(head[0]), "brick": head[1], "level": head[2], "langs": head[3],
                        "text": " | ".join(f[4:-5]).strip(), "class": tail[1], "why": tail[2], "how": tail[4]})
    return out


def first_sentence(text, limit=260):
    m = re.search(r"^(.{40,}?[.:])(?= [A-Z`\"]|$)", text)
    s = m.group(1) if m else text
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0] + " ..."


def level_key(r):
    m = re.match(r"-?\d+", r["level"])
    return (0, int(m.group())) if m else (1, 0)


def changelog(rs):
    counts = {c: sum(r["class"] == c for r in rs) for c in CLASS}
    out = ["# Changelog", "",
           "Written by `scripts/build_changelog.py` from `BUGS.md`; do not edit by hand. Each line is one row there, by its number,",
           "where the full account, the reason and how it was found are given.", "",
           f"## {RELEASE[0]} ({RELEASE[1]})", "",
           f"Packages: `@uncode/core` {RELEASE[0]} (TypeScript) and `uncode` {RELEASE[0]} (Python), built in `packages/`; the Go and Rust code is",
           f"used from the repository at tag `v{RELEASE[0]}`. The version before was 0.0.1.", "",
           f"{len(rs)} changes since 25 Nov 2026 (commit 508a12c): {counts['A']} faults fixed, {counts['B']} behaviours chosen where the spec was silent,",
           f"{counts['C']} parts added, {counts['L']} spec statements corrected.",
           "Anything marked **chosen** may differ from what a caller relied on; `reports/choices-to-review.md` lists those in full.", ""]
    out += ["### Not in this release", ""] + ["- " + line for line in STILL_OPEN] + [""]
    groups = {}
    for r in rs:
        groups.setdefault((level_key(r), r["level"], r["brick"]), []).append(r)
    last = None
    for (_, level, brick), items in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][2])):
        if level != last:
            out += [f"### {'Level ' + level if re.match(r'-?[0-9]', level) else level.capitalize()}", ""]
            last = level
        out.append(f"**{brick}**")
        out += [f"- {CLASS[r['class']]} ({r['langs']}): {first_sentence(r['text'])} [{r['n']}]" for r in items]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def choices(rs):
    b = [r for r in rs if r["class"] == "B"]
    out = ["# Choices to review", "",
           "Written by `scripts/build_changelog.py` from `BUGS.md`; do not edit by hand.", "",
           f"{len(b)} rows of class B since row {FIRST - 1}: the spec was silent or unclear and a behaviour was chosen. Each was tested, none",
           "was reviewed by anyone but the author of the change. To overturn one, say its number.", "",
           "| Row | Brick | Languages | What was chosen | Why |", "|---|---|---|---|---|"]
    out += [f"| {r['n']} | {r['brick']} | {r['langs']} | {r['text']} | {r['why']} |" for r in b]
    return "\n".join(out) + "\n"


def main():
    rs = rows()
    files = {"CHANGELOG.md": changelog(rs), os.path.join("reports", "choices-to-review.md"): choices(rs)}
    stale = []
    for name, text in files.items():
        path = os.path.join(ROOT, name)
        if "--check" in sys.argv:
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
                stale.append(name)
        else:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
    if stale:
        print("NOT UP TO DATE: " + ", ".join(stale) + " (run python3 scripts/build_changelog.py)")
        return 1
    print(f"changelog {'ok' if '--check' in sys.argv else 'written'}: {len(rs)} rows, {sum(r['class'] == 'B' for r in rs)} of class B")
    return 0


if __name__ == "__main__":
    sys.exit(main())
