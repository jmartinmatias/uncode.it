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
# The releases, newest first: version, date, first row, last row (None: to the end), what came before.
# For the next one: close the newest with its last row and add a line above it.
RELEASES = [
    ("Unreleased", "", 533, None, "release 0.1.1: level 8 finished on 7 Dec 2026 (discoverer, and the governor's rules, conflicts and audits), level 9 (philosopher, synthesizer, transcender) and level 10 (mirror, empathy, narrative); Rust and lunna in every comparison with the Lean definitions; the level 0 brick valid-text under hash, record and the keeper; the storage and crash model of level −2; the session-id rule; the broker, and one command, `uncode`, to set it up, answer, watch and check (`OPERATE.md`); four use cases that run (`catalog/use-cases.md`); a checker compiled from the Lean definitions (`verify/lean/`)"),
    ("0.1.1", "2026-12-06", 503, 532, "the deeper review of 6 Dec 2026 (security, the keeper's lock and write path, the 118 choices)"),
    ("0.1.0", "2026-11-30", FIRST, 502, "25 Nov 2026 (commit 508a12c)"),
]
NOT_FIXED = "**Not fixed:**"  # a row that says so is not called fixed
# What is known and not done in the newest release. Edit here.
STILL_OPEN = [
    "Storage, after the fixes of rows 649 to 654: the rule for Windows has never been run on Windows; `submit` into an inbox that already exists does not sync the folder above it, so an inbox left by a `submit` whose sync above failed is used as if its name were on disk (closing it changes what three tests assert); a lock file whose process number is beyond 2^31 makes Python raise a bare OverflowError, where Go calls the process dead and TypeScript alive for ever.",
    "Depth of values, after rows 655 to 660: Rust's plain value is freed recursively, and its tests stop at 1001 levels; inside the comparison scripts lunna answers values up to 12 deep and skips the deep record cases (its own tests hold 200 and 198).",
    "Record, seen on 7 Dec 2026 and left by the owner's word: a surrogate pair held as two code points in a Python string is one character to hash and invalid to record. It is in the spec.",
    "The window brick (count events in the last N seconds) was considered and dropped on 7 Dec 2026: only the gateway would use it, since the login lockout is another rule and the circuit-breaker was left alone. The gateway and the circuit-breaker each keep their own window.",
    "Decision 2, the long log, is built (rows 677 to 689): a keeper with a limit goes on in a new file, in Python, TypeScript and Go, with the toolbox and the kept machine reading such a log. Left: the default limit of 1 000 is not switched on, so a log rolls over only where a limit was set; since row 849 a carry record names only what ended in the file before it, and a call with a key reads the start of each older file, which grows with the number of files (0.4 s in Python on 60 000 calls in 182 files); the order of the steps of a roll-over on disk is tested with kills, not in the Lean model; Go level 5 has no kill at a chosen moment of a roll-over; Python has no test for an older file cut under the toolbox nor for a carry record that names another machine's step; the Rust and lunna models of level 5 know no log in several files, and lunna writes no carry record; nothing removes or packs older files.",
    "Decision 11 is done: levels 8, 9 and 10 have one design each, specs written to the code and the clear rules proved (rows 533 to 644).",
    "Governor: each language keeps a part of its own beside the common one (TypeScript: factories, weights, detected conflicts, structural audit; Go: policies and actions; Python: impact). Those parts are described in the spec and neither proved nor compared.",
    "Governor, seen and left: TypeScript's `status().audits` stops at 50; Go's `PolicyRequireTag` is checked by nothing and `Approve` and `Promote` keep nothing; rule audit reports are kept without limit.",
    "Decision 4, held for the owner: the recommended default was to make Python's `Nothing` count as true again. That undoes row 208, which was made to match row 199 (`Err` counts as false), the owner's own earlier word, and brings back `if cache.get(key):` reading a miss as a hit. Not applied without a second yes. The review of 6 Dec also recommends leaving it as it is.",
    "Gate, signed requests (13 Dec 2026, step 2 of `LEAN-FOR-AGENTS.md`): a rule may list `askers`, and under it every request is signed by its asker for its place in the log, in Python, TypeScript and Go; Rust and lunna carry the rule at level 3. Left: a rule without `askers` works as before, so who asked is then a typed name; `start`, `done` and `fail` are not signed; a request handed in as a slip cannot be signed and is refused under such a rule; one party with two keys is two parties. The comparison of the code with the Lean definition makes cases with keys since 24 Dec 2026 (`gate_diff.py --keys`, 600 cases against `stepKeyed`); it does not make a wrong or missing signature, which the tests of each language and `verify/selftest.py` do.",
    "Trust, in the order an outside review of 8 Dec 2026 put it (`LEAN-FOR-AGENTS.md`, steps 2, 7, 6, 8): requests are signed only where the rules list askers (step 2, built 13 Dec 2026); a request names the rule it was asked under only where the rule says `stamped` (step 7, first part, built 24 Dec 2026: the stamp of the rule on every request, signed by the asker where the rule lists askers, in the gate of all five languages), and a rule cannot change inside a log: a change of rules as a record is not built, so changing a stamped rule means starting a new log, and without askers a stamp is as good as the head; a stamped rule may name the one log it is for (`log`, 25 Dec 2026), which refuses the start of one log copied into another where the two names differ and the request or its approval is signed, and not where two logs share a name: then only the head tells, once the first log has gone on, and a name used twice is noticed by nothing; the head that makes a log complete is kept wherever the user puts it; and with the library alone nothing prevents an agent from calling a tool directly, since its own process holds the credentials: the broker (step 8, built 25 Dec 2026, `broker/README.md`) holds them in a program of another user, on Linux, for rules without a check. The second part of step 7 and step 6 are not built.",
    "Keeper, built on the word of the owner on 25 Dec 2026 (row 767): `act` checks every file of the log before it runs anything, so a carry record written by hand runs nothing, in Python, TypeScript and Go. Left: an action on a log in several files reads the whole history, and the first of a process checks it (rows 839, 848 and 849: on 20 000 calls 1.3 s in Python, 0.61 s in TypeScript and 0.70 s in Go, each later one under 0.1 s; with 1 000 signed yeses in the log the first action of a Python process takes 3.8 s), so the first one still grows in step with the log; in a log with files from before 26 Dec 2026 the first look at a call or a machine step many files back reads the files in between (row 855: 3 to 4.6 s for 60 files); `find`, `pending` and the other writes still take the carry record as it stands; a program that writes `start` itself through `update` is not stopped; a log written anew, every file of it, still checks out unless its requests are signed or its head is kept elsewhere.",
    "Gate: a later passing check replaces an earlier failed one (row 514 states it; unchanged).",
    "Gate and checkers, after row 690: the gate takes `done` on an allowed request with no `start` before it, so a log can show an action as done that was never recorded as started. It is in the SPEC and the proofs are about it as it is. Refusing it would change what the gate accepts and every log written that way, and needs the owner's word. The checkers verify records; nothing in the library gathers evidence from the system an effect acted on.",
    "Bug-detector, seen and left: results of overlapping checks on a closed circuit are applied in the order they land with the time they were asked, so a rule's last-alert time can go backwards (model and code agree).",
    "Registry, found on 7 Dec 2026 by its first use outside its tests (`examples/catalog-on-registry/`) and not changed: since row 670 a rare word wins even by accident (\"crash\" finds \"without crashing\"); the cut of a query at 1000 characters counts code points in Python, UTF-16 units in TypeScript and bytes in Go; there is no field for a number, a day or a family; one entry per name and language; nothing is kept between runs; dependents are given one step at a time.",
    "Comparison with the Lean definitions: 95 of the 98 bricks have one since 25 Dec 2026 (rows 769 to 804 are what the last 13 showed); hash, record and signature are compared between the languages. The three faults found then and left open, rows 773, 774 and 789, were fixed later the same day (rows 844 to 846). Left: inside an event loop Python's `timeout_async` cannot limit a coroutine that blocks that loop; Go's `Off` takes out nobody when it is given a closure, or a method of a plain value or of an interface, that is made anew. Seen and left: the keeper's `keygen` does not catch the error when another keygen wins the race for the key file, where nolo answers \"never overwritten\".",
    "Measurement, first run on 7 Dec 2026 (`reports/measurements/`): on a log with no limit every keeper call loads, checks again and rewrites the whole log, so one request grows with the length of the log. The report was made before the roll-over and has no rows for a log with a limit; the figures for one are in the keeper SPEC, \"What one call reads\".",
    "Signature: since row 843 the TypeScript check no longer answers as the Node it runs on answers; its tests were run by hand on Node 18, 20, 22, 24 and 26. The rest of the suite has run on Node 22 alone, on two machines: this one and GitHub's runner.",
    "Chain (level 1): `append` copies the log, so building a log of n entries still costs time growing with n squared, though row 522 removed the larger cost above it.",
    "Keeper, toolbox, gate, left at row 865: they are handed the rules as an object, and in an object the last of two rules of one name is all there is. A program that reads a rules file with a JSON reader of its own is not warned; one that uses `read_rules`, `readRules` or `ReadRules` is.",
    "Gate, left at row 871: an approval has an end only when the person gives it one, except at the broker, which takes none without. The keeper's own command and nolo sign approvals without an end. The time of a start is not signed, so whoever writes the log can date a start back to when an approval was still good. The theorems on a whole log of many requests, and on a log in several files, are about approvals without an end; for one request, and for every log the checker compiled from Lean accepts, they hold with ends.",
    "Keeper: lock files and leftover temporary files written by 0.1.0 are handled the old way and such leftovers are never swept; a number beyond ±(2^53-1), 1e300 included, is now refused where Python alone used to write it (row 517).",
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


def section(rs, level_heading="####"):
    out, groups, last = [], {}, None
    for r in rs:
        groups.setdefault((level_key(r), r["level"], r["brick"]), []).append(r)
    for (_, level, brick), items in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][2])):
        if level != last:
            out += [f"{level_heading} {'Level ' + level if re.match(r'-?[0-9]', level) else level.capitalize()}", ""]
            last = level
        out.append(f"**{brick}**")
        out += [f"- {'found, not fixed' if NOT_FIXED in r['text'] else CLASS[r['class']]} ({r['langs']}): {first_sentence(r['text'])} [{r['n']}]" for r in items]
        out.append("")
    return out


def changelog(rs):
    out = ["# Changelog", "",
           "Written by `scripts/build_changelog.py` from `BUGS.md`; do not edit by hand. Each line is one row there, by its number,",
           "where the full account, the reason and how it was found are given.",
           "Anything marked **chosen** may differ from what a caller relied on; `reports/choices-to-review.md` lists those in full.", ""]
    for i, (version, date, first, last, since) in enumerate(RELEASES):
        mine = [r for r in rs if r["n"] >= first and (last is None or r["n"] <= last)]
        left = sum(NOT_FIXED in r["text"] for r in mine)
        counts = {c: sum(r["class"] == c and NOT_FIXED not in r["text"] for r in mine) for c in CLASS}
        before = RELEASES[i + 1][0] if i + 1 < len(RELEASES) else "0.0.1"
        if version == "Unreleased":
            out += ["## Unreleased", "", "On `main` or a branch, in no package yet. Levels 8 and above are in no package in any case.", ""]
        else:
            out += [f"## {version} ({date})", "",
                    f"Packages: `@uncode/core` {version} (TypeScript) and `uncode` {version} (Python), built in `packages/`; the Go and Rust code is",
                    f"used from the repository at branch `release-{version}` (tag `v{version}`). The version before was {before}.", ""]
        out += [f"{len(mine)} changes since {since}: {counts['A']} faults fixed, {counts['B']} behaviours chosen where the spec was silent,",
                f"{counts['C']} parts added, {counts['L']} spec statements corrected" + (f", {left} found and not fixed." if left else "."), ""]
        if i == 0:
            out += ["### Not in this release", ""] + ["- " + line for line in STILL_OPEN] + [""]
        out += section(mine, "###")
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
