#!/usr/bin/env python3
"""Write the catalog: one sheet for each brick, and the indexes over them.

Everything on a sheet is read from the repository: the spec (purpose, interface, limits), the Lean
library (`proofs/lean/library.json`: the rules proved and what each says), the code (which lower
bricks the TypeScript file imports, where each language's file is), the suite (`scripts/test_all.sh`:
which comparison runs and on how many cases), `BUGS.md` (the faults found in the brick) and
`scripts/build_changelog.py` (what is still open). Two small tables are kept by hand in
`catalog/data/`: the family of each brick and the day it was introduced. A brick with no entry in
them stops the build, so a new brick cannot be left out.

The pages written by hand (`use-cases.md`, `cross-pollination.md`, `improving.md`, `contributing.md`)
are not touched.

    python3 scripts/build_catalog.py           write catalog/
    python3 scripts/build_catalog.py --check   exit 1 if catalog/ is not what would be written
"""
import importlib.util
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(os.path.dirname(__file__)))
OUT = os.path.join(ROOT, "catalog")
LEVEL_NAMES = {0: "Axioms", 1: "Molecules", 2: "Compounds", 3: "Components", 4: "Systems", 5: "Organisms",
               6: "Factory", 7: "Ecosystem", 8: "Intelligence", 9: "Wisdom", 10: "Self and others"}
# The comparison scripts whose name is not the brick's name.
DIFFS = {"auth": "auth-system", "gateway": "api-gateway", "event_bus": "event-bus",
         "notification": "notification-system", "data_pipeline": "data-pipeline", "task_engine": "task-engine",
         "bug_detector": "bug-detector", "cli": "cli-tool", "web_service": "web-service", "api_client": "api-client",
         "valid_text": "valid-text", "lock": "keeper", "clock": "keeper", "slips": "keeper"}
DIFFS_TWO = {"machine": ["state-machine", "kept-machine"]}
PY_NAMES = {"select": "select-pattern"}
# Sections of the Lean library whose title is not the brick's name.
SECTION_NAMES = {"memoize": "memo"}
# Sections whose title names a subject, not a brick: the brick their theorems are about.
SECTION_OF = {"The gate on the chain": "gate", "Signatures and records": "gate", "Signed requests": "gate",
              "A request names its rule": "gate", "A whole log": "gate", "Approvals that end": "gate", "compareBy and reverseCompare": "compare"}

# The catalog is built on the library it describes (7 Dec 2026). The register of numbers is a
# level 1 chain, so a number given to a brick cannot change or be reused without the chain
# failing its check; the two files written by hand are checked with level 2 validators.
sys.path.insert(0, os.path.join(ROOT, "implementations", "python"))
from bricks import brick  # noqa: E402

chain = brick(1, "chain")
validator = brick(2, "validator")
registry_brick = brick(7, "registry")
REGISTER = "data/register.json"


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def exists(path):
    return os.path.exists(os.path.join(ROOT, path))


def problems(value, *checks):
    """The messages of the checks a value fails; none when it passes them all."""
    return [res.error for res in (check(value) for check in checks) if not res]


def check_inputs(families, introduced):
    """families.json and introduced.json are written by hand; say what is wrong with them, all at once."""
    is_day = re.compile(r"\d{4}-\d{2}-\d{2}$")
    names = [n for group in families.values() for n in group] if isinstance(families, dict) else []
    twice = sorted({n for n in names if names.count(n) > 1})
    bad = problems(families,
                   validator.validator(lambda f: isinstance(f, dict) and all(isinstance(v, list) and v for v in f.values()),
                                       "families.json must be {family: [brick names]}, no family empty"),
                   validator.validator(lambda f: not twice, "families.json names a brick in two families: " + ", ".join(twice)))
    bad += problems(introduced,
                    validator.validator(lambda d: isinstance(d, dict) and all(re.match(r"level-\d+/[a-z0-9-]+$", k) for k in d),
                                        "introduced.json must be {\"level-N/name\": day}"),
                    validator.validator(lambda d: isinstance(d, dict) and all(isinstance(v, str) and is_day.match(v) for v in d.values()),
                                        "introduced.json: every day must be written YYYY-MM-DD"))
    if bad:
        sys.exit("catalog/data: " + "; ".join(bad))


def register(all_bricks, introduced):
    """The register of numbers, as a chain: one entry per brick, in the order the numbers were given.
    A brick not yet in it is added at the end, so a number once given never changes. Returns the chain."""
    path = os.path.join(OUT, REGISTER)
    if not os.path.isfile(path) and os.path.isfile(os.path.join(OUT, "index.md")) and "--new-register" not in sys.argv:
        sys.exit(f"catalog/{REGISTER} is missing while the catalog exists. Restore it from git; "
                 "a register made anew can number the bricks differently (to do that on purpose: --new-register).")
    log = tuple(json.load(open(path, encoding="utf-8"))["log"]) if os.path.isfile(path) else chain.empty()
    if not chain.verify(log):
        sys.exit(f"catalog/{REGISTER}: entry {chain.first_broken(log) + 1} does not check out; the register was edited by hand. "
                 "Restore it from git: numbers are given once.")
    entries = chain.entries(log)
    is_entry = validator.validator(lambda e: isinstance(e, dict) and set(e) == {"number", "level", "name", "introduced"},
                                   "an entry is {number, level, name, introduced}")
    bad = [f"entry {i + 1}: {m}" for i, e in enumerate(entries) for m in problems(e, is_entry)]
    bad += [f"entry {i + 1} has number {e['number']}" for i, e in enumerate(entries) if not problems(e, is_entry) and e["number"] != i + 1]
    if bad:
        sys.exit(f"catalog/{REGISTER}: " + "; ".join(bad))
    have = {(e["level"], e["name"]) for e in entries}
    gone = [f"{e['number']:03d} {e['name']}" for e in entries if (e["level"], e["name"]) not in set(all_bricks)]
    if gone:
        sys.exit(f"catalog/{REGISTER} holds bricks that have no spec any more: {', '.join(gone)}. "
                 "A number is not given again; decide by hand what a withdrawn brick's sheet says.")
    moved = [f"{e['name']} ({e['introduced']} in the register, {introduced[key]} in introduced.json)" for e in entries
             for key in [f"level-{e['level']}/{e['name']}"] if introduced[key] != e["introduced"]]
    if moved:
        sys.exit("catalog/data: the day of introduction differs for " + ", ".join(moved))
    for level, name in sorted(set(all_bricks) - have, key=lambda b: (introduced[f"level-{b[0]}/{b[1]}"], b[0], b[1])):
        log = chain.append(log, {"number": len(log) + 1, "level": level, "name": name, "introduced": introduced[f"level-{level}/{name}"]})
    return log


def bricks():
    out = []
    for level in range(0, 11):
        folder = os.path.join(ROOT, "specs", f"level-{level}")
        for name in sorted(os.listdir(folder)):
            if os.path.isfile(os.path.join(folder, name, "SPEC.md")):
                out.append((level, name))
    return out


def sections(spec):
    """{heading: text} of a SPEC.md, in order; the heading is the text after '## '."""
    out, head, lines = {}, None, []
    for line in spec.split("\n"):
        if line.startswith("## "):
            if head is not None:
                out[head] = "\n".join(lines).strip()
            head, lines = line[3:].strip(), []
        elif head is not None:
            lines.append(line)
    if head is not None:
        out[head] = "\n".join(lines).strip()
    return out


def first_paragraph(text):
    para = []
    for line in text.split("\n"):
        if not line.strip():
            if para:
                break
            continue
        para.append(line.strip())
    return " ".join(para)


def places(level, name):
    """[(language, path)] of the brick's files that exist."""
    under = name.replace("-", "_")
    found = []
    for lang, options in (
        ("TypeScript", [f"implementations/typescript/level-{level}/{name}"]),
        ("Python", [f"implementations/python/level-{level}/{p}" for p in (PY_NAMES.get(name, name), name, under, name + "_")]),
        ("Go", [f"implementations/go/level-{level}/{name}"]),
        ("Rust", [f"implementations/rust/level-{level}/src/{p}.rs" for p in (under, under + "_")]),
        ("lunna", [f"implementations/lunna/level-{level}/{p}.lunna" for p in (under, name)]),
        ("Reasoning pattern", [f"implementations/reasoning/level-{level}/{name}"]),
    ):
        for path in options:
            if exists(path):
                found.append((lang, path))
                break
    return found


def imports(level, name, known):
    """The lower bricks the TypeScript file of this brick imports."""
    folder = os.path.join(ROOT, "implementations", "typescript", f"level-{level}", name)
    out = set()
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            if f.endswith(".ts") and not f.endswith(".test.ts"):
                for lv, nm in re.findall(r"from '(?:\.\./)+level-(\d+)/([a-z0-9-]+)", read(os.path.join("implementations", "typescript", f"level-{level}", name, f))):
                    if (int(lv), nm) in known and (int(lv), nm) != (level, name):
                        out.add((int(lv), nm))
    return sorted(out)


def comparisons():
    """{brick name: [(script, cases)]} from the lean group of scripts/test_all.sh."""
    out = {}
    runs = " ".join(re.search(r'^COMPARISONS="([^"]+)"', read("scripts/test_all.sh"), re.M).group(1).split())
    for script, cases, keys in re.findall(r"(\w+)_diff (\d+)( --keys)?", runs):
        for name in DIFFS_TWO.get(script, [DIFFS.get(script, script.replace("_", "-"))]):
            entry = (f"scripts/{script}_diff.py{keys}", int(cases))
            if entry not in out.setdefault(name, []):
                out[name].append(entry)
    # One driver for the bricks of levels 0 to 2 that are plain functions (7 Dec 2026): its table
    # names the bricks.
    pure = re.search(r"\bpure_diff (\d+)", runs)
    if pure:
        for name in re.findall(r'^brick\("([a-z0-9-]+)", \d', read("scripts/pure_diff.py"), re.M):
            out.setdefault(name, []).append(("scripts/pure_diff.py", int(pure.group(1))))
    return out


def runs_lean(script):
    """Whether a comparison script runs a Lean definition; three only compare the languages with each other."""
    return re.search(r'lean_rows|"lake"', read(script.split()[0])) is not None


def proved(library):
    """{brick name: [(theorem, what it says)]}: a section of the Lean library belongs to the bricks
    its title names."""
    out = {}
    for sec in library["bricks"]:
        if sec["id"].startswith("L-"):
            continue
        names = [SECTION_OF[sec["title"]]] if sec["title"] in SECTION_OF else [n.strip() for n in re.split(r",| and ", sec["title"]) if n.strip()]
        rules = [(d["name"], d["says"]) for d in sec["decls"] if d["kind"] == "theorem" and d["says"]]
        count = sum(1 for d in sec["decls"] if d["kind"] == "theorem")
        for n in names:
            had = out.setdefault(SECTION_NAMES.get(n, n), {"rules": [], "count": 0, "file": sec["file"]})
            had["rules"] += rules
            had["count"] += count
    known = {name for _, name in bricks()}
    lost = sorted(set(out) - known)
    if lost:  # until 24 Dec 2026 such theorems were credited to nobody, in silence
        sys.exit(f"build_catalog: these sections of the Lean library name no brick; add them to SECTION_OF: {lost}")
    # a brick with no section of its own may have its rules inside another's: they carry its name
    every = [(d["name"], d["says"], sec["file"]) for sec in library["bricks"] for d in sec["decls"] if d["kind"] == "theorem"]
    for _, name in bricks():
        if name not in out:
            mine = [(t, says, f) for t, says, f in every if t.startswith(name.replace("-", "_") + "_")]
            if mine:
                out[name] = {"rules": [(t, says) for t, says, _ in mine if says], "count": len(mine), "file": mine[0][2]}
    return out


def faults():
    """{brick name: [(row, class)]} from the numbered rows of BUGS.md."""
    out = {}
    for line in read("BUGS.md").split("\n"):
        cells = [c.strip() for c in line.split("|")]
        if len(cells) > 8 and cells[1].isdigit():
            for named in re.split(r",\s*", cells[2]):
                out.setdefault(named.strip("` "), []).append((int(cells[1]), cells[7] if cells[7] in ("A", "B", "C", "L") else "?"))
    return out


def still_open():
    spec = importlib.util.spec_from_file_location("changelog", os.path.join(ROOT, "scripts", "build_changelog.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return list(mod.STILL_OPEN)


def row_ranges(rows):
    rows = sorted(set(rows))
    out, start, prev = [], None, None
    for r in rows:
        if start is None:
            start = prev = r
        elif r == prev + 1:
            prev = r
        else:
            out.append(str(start) if start == prev else f"{start} to {prev}")
            start = prev = r
    if start is not None:
        out.append(str(start) if start == prev else f"{start} to {prev}")
    return ", ".join(out)


def build():
    data = os.path.join(OUT, "data")
    families = json.load(open(os.path.join(data, "families.json"), encoding="utf-8"))
    introduced = json.load(open(os.path.join(data, "introduced.json"), encoding="utf-8"))
    check_inputs(families, introduced)
    family_of = {name: fam for fam, names in families.items() for name in names}
    library = json.load(open(os.path.join(ROOT, "proofs", "lean", "library.json"), encoding="utf-8"))
    all_bricks = bricks()
    known = set(all_bricks)
    missing = [f"{n} (level {lv})" for lv, n in all_bricks if n not in family_of or f"level-{lv}/{n}" not in introduced]
    if missing:
        sys.exit("catalog/data has no family or no day of introduction for: " + ", ".join(missing))
    rules, compared, found, open_lines = proved(library), comparisons(), faults(), still_open()
    # Numbers come from the register, a chain: a brick is numbered when it is first seen and keeps its number.
    log = register(all_bricks, introduced)
    order = [(e["level"], e["name"]) for e in chain.entries(log)]
    number = {b: i + 1 for i, b in enumerate(order)}
    builds = {b: imports(b[0], b[1], known) for b in all_bricks}
    # What is built on what is asked of the level 7 registry: every brick is published into one with what it imports.
    by_name = {name: (level, name) for level, name in all_bricks}
    reg = registry_brick.registry()
    for level, name in all_bricks:
        reg.publish(registry_brick.PrimitiveMetadata(name=name, level=level, lang="spec", composes_from=[o[1] for o in builds[(level, name)]]))
    used = {b: [by_name[n] for n in reg.dependents(b[1])] for b in all_bricks}

    def reach(b):
        """Every brick that rests on b at any distance; the registry gives one step at a time."""
        seen, todo = [], list(used[b])
        while todo:
            o = todo.pop(0)
            if o not in seen:
                seen.append(o)
                todo += used[o]
        return sorted(seen)

    def link(b, here="bricks"):
        prefix = "" if here == "bricks" else "bricks/"
        return f"[{b[1]}]({prefix}{number[b]:03d}-{b[1]}.md)"

    files = {REGISTER: json.dumps({"log": list(log), "head": chain.head(log)}, indent=1, ensure_ascii=False) + "\n"}
    table = []
    for b in order:
        level, name = b
        spec = read(f"specs/level-{level}/{name}/SPEC.md")
        secs = sections(spec)
        purpose = first_paragraph(secs.get("Purpose", "")) or "(the spec gives no purpose)"
        # (24 Dec 2026: only "Interface" was looked for, so the 15 older level 2 specs, which call it Core
        # Operations or Semantics, and the governor gave sheets with no interface, and nothing said so.)
        interface = next((secs[h] for name_of in ("Interface", "Core Operations", "Semantics", "The common part") for h in secs if h.startswith(name_of)), "")
        if not interface:
            sys.exit(f"specs/level-{level}/{name}/SPEC.md has no section that gives the interface: the sheet would have none")
        limits = [(h, secs[h]) for h in secs if h.startswith(("Limits", "What it does not do", "Asked for by the earlier file"))]
        mine = rules.get(name, {"rules": [], "count": 0, "file": ""})
        where = places(level, name)
        checks = compared.get(name, [])
        with_lean = [c for c in checks if runs_lean(c[0])]
        rows = found.get(name, [])
        by_class = {c: sum(1 for _, k in rows if k == c) for c in "ABCL"}
        opens = [line for line in open_lines if re.search(r"(?i)(?<![\w-])" + re.escape(name) + r"(?![\w-])", line.split(":")[0] + ":")]
        out = [f"# {number[b]:03d} · {name}", "",
               f"Level {level} ({LEVEL_NAMES[level]}) · family: {family_of[name]} · introduced {introduced[f'level-{level}/{name}']}", "",
               "## What it is", "", purpose, ""]
        out += ["## Interface", "", interface, ""]
        out += ["## Built from", ""]
        out += [("Imports, in the TypeScript code: " + ", ".join(f"{link(o)} (level {o[0]})" for o in builds[b]) + ".") if builds[b]
                else "Imports no other brick."]
        out += ["", "## Used by", ""]
        out += [(", ".join(f"{link(o)} (level {o[0]})" for o in used[b]) + ".") if used[b] else "No other brick imports it."]
        far = [o for o in reach(b) if o not in used[b]]
        if far:
            out += ["", f"A change here reaches {len(used[b]) + len(far)} bricks in all. Beyond the ones above, through them: "
                    + ", ".join(f"{link(o)} (level {o[0]})" for o in far) + "."]
        out += ["", "## Rules proved", ""]
        if mine["count"]:
            out += [f"{mine['count']} theorems in `proofs/lean/{mine['file']}`, proved in Lean on a small model written by hand from the spec. "
                    "The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:", ""]
            out += [f"- `{t}`: {says}" for t, says in mine["rules"]]
        else:
            out += ["No section of the Lean library carries this brick's name. Either it has no proved rule or its rules sit in a section named "
                    "for another brick: search `proofs/lean/LIBRARY.md`."]
        out += ["", "## How the code is held to the rules", ""]
        out += ["| Language | Where |", "|---|---|"] + [f"| {lang} | `{path}` |" for lang, path in where]
        out += [""]
        if checks:
            out += [("Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): " if with_lean
                     else "Compared between Python, TypeScript, Go, Rust and lunna on random cases, not with a Lean definition: ")
                    + "; ".join(f"`{s}`, {n} cases" for s, n in checks) + ".", ""]
        else:
            out += ["No comparison with the Lean definitions runs for this brick; it is held by its tests alone.", ""]
        out += ["## Faults found", ""]
        if rows:
            out += [f"{len(rows)} rows in `BUGS.md`: {by_class['A']} failed the spec as it stood, {by_class['B']} were choices where the spec was "
                    f"silent, {by_class['C']} were missing parts, {by_class['L']} were wrong statements in the spec. Rows {row_ranges(r for r, _ in rows)}.", ""]
        else:
            out += ["No row of `BUGS.md` names this brick.", ""]
        if limits or opens:
            out += ["## Limits and open points", ""]
            for head, text in limits:
                out += [f"**{head}**", "", text, ""]
            out += [f"- Still open: {line}" for line in opens]
            if opens:
                out += [""]
        out += ["## Spec", "", f"`specs/level-{level}/{name}/SPEC.md`" + (f", `specs/level-{level}/{name}/SCENARIOS.md`" if exists(f"specs/level-{level}/{name}/SCENARIOS.md") else ""), ""]
        files[f"bricks/{number[b]:03d}-{name}.md"] = "\n".join(out).rstrip() + "\n"
        table.append((b, purpose, mine["count"], len(where), bool(with_lean), len(rows)))

    # the index of every sheet
    idx = ["# Every brick", "",
           "Here is every brick on one line, in the order of its number. A number is given when a brick is first catalogued and does not change: "
           "the numbers are kept in `data/register.json`, a chain of the library's own (level 1), and the build fails when it does not check out. "
           f"Its last seal is `{chain.head(log)}`. "
           "Written by `scripts/build_catalog.py`; do not edit by hand.", "",
           "| No. | Brick | Level | Family | Introduced | Theorems | Languages | Compared with Lean | Fault rows |", "|---|---|---|---|---|---|---|---|---|"]
    for b, purpose, n, langs, cmp_, nf in table:
        idx.append(f"| {number[b]:03d} | {link(b, 'top')} | {b[0]} | {family_of[b[1]]} | {introduced[f'level-{b[0]}/{b[1]}']} | {n} | {langs} | {'yes' if cmp_ else 'no'} | {nf} |")
    files["index.md"] = "\n".join(idx) + "\n"

    lev = ["# By level", "", "The same bricks, one level at a time, from the smallest up. A brick may import only bricks of lower levels (and, in a few places, of its own). Written by `scripts/build_catalog.py`.", ""]
    for level in range(0, 11):
        lev += [f"## Level {level}: {LEVEL_NAMES[level]}", ""]
        for b, purpose, *_ in sorted((t for t in table if t[0][0] == level), key=lambda t: t[0][1]):
            lev.append(f"- {link(b, 'top')} ({number[b]:03d}): {purpose}")
        lev.append("")
    files["by-level.md"] = "\n".join(lev).rstrip() + "\n"

    fam = ["# By family", "", "If you know the job you need done and not the name of the brick, start here. A family is the kind of job a brick does, across levels. The table is `catalog/data/families.json`. Written by `scripts/build_catalog.py`.", ""]
    for f in families:
        fam += [f"## {f}", ""]
        for b, purpose, *_ in sorted((t for t in table if family_of[t[0][1]] == f), key=lambda t: (t[0][0], t[0][1])):
            fam.append(f"- level {b[0]}, {link(b, 'top')} ({number[b]:03d}): {purpose}")
        fam.append("")
    files["by-family.md"] = "\n".join(fam).rstrip() + "\n"

    days = {}
    for b in order:
        days.setdefault(introduced[f"level-{b[0]}/{b[1]}"], []).append(b)
    tl = ["# By day of introduction", "", "When did each brick arrive? The day given is the day its spec entered the repository (`catalog/data/introduced.json`). Written by `scripts/build_catalog.py`.", ""]
    for day in sorted(days):
        tl.append(f"- **{day}** ({len(days[day])}): " + ", ".join(f"{link(b, 'top')} (L{b[0]})" for b in days[day]))
    files["by-date.md"] = "\n".join(tl) + "\n"

    lin = ["# Lineage", "", "Change one brick, and which others might notice? This page answers that: what each brick imports and what imports it, read from the TypeScript code (the spec's own list can be older). "
           "Most used first. Written by `scripts/build_catalog.py`.", "",
           "| Brick | Level | Imports | Imported by |", "|---|---|---|---|"]
    for b in sorted(all_bricks, key=lambda b: (-len(used[b]), b[0], b[1])):
        lin.append(f"| {link(b, 'top')} | {b[0]} | {', '.join(o[1] for o in builds[b]) or 'none'} | {', '.join(o[1] for o in used[b]) or 'none'} |")
    files["lineage.md"] = "\n".join(lin) + "\n"

    # what the numbers say is missing: read by improving.md's readers
    gaps = ["# Gaps the records show", "", "Looking for something to do? These lists are worked out from the repository, so nobody chose what to leave off them. "
            "The judgement about what matters is in [improving.md](improving.md). Written by `scripts/build_catalog.py`.", ""]
    no_proof = [t[0] for t in table if t[2] == 0]
    no_cmp = [t[0] for t in table if not t[4]]
    few_lang = [t for t in table if t[3] < 6]
    alone = [b for b in all_bricks if not used[b] and not builds[b]]
    gaps += [f"## No section of proved rules under its own name ({len(no_proof)})", "",
             ", ".join(link(b, "top") for b in no_proof) or "None.", "",
             f"## No comparison with the Lean definitions ({len(no_cmp)})", "",
             "These are held by tests written by hand, not by random cases against the Lean definition. Hash, record and signature are also compared between the five languages on random cases.", "",
             ", ".join(f"{link(b, 'top')} (L{b[0]})" for b in no_cmp) or "None.", "",
             f"## Not in all six forms ({len(few_lang)})", "",
             ", ".join(f"{link(t[0], 'top')} ({t[3]} of 6)" for t in few_lang) or "None.", "",
             f"## Imports nothing and is imported by nothing ({len(alone)})", "",
             "Either a true leaf or a brick whose use by others is written by hand in place of an import.", "",
             ", ".join(f"{link(b, 'top')} (L{b[0]})" for b in alone) or "None.", "",
             "## Most faults found", "",
             "Where review has found the most; a high number means much was looked at, not that the brick is worse.", ""]
    gaps += [f"- {link(t[0], 'top')} (L{t[0][0]}): {t[5]} rows" for t in sorted(table, key=lambda t: -t[5])[:15]]
    gaps += ["", "## Still open, from the changelog", ""] + [f"- {line}" for line in open_lines]
    files["gaps.md"] = "\n".join(gaps) + "\n"
    return files


def main():
    files = build()
    if "--check" in sys.argv:
        bad = []
        for rel, text in files.items():
            path = os.path.join(OUT, rel)
            if not os.path.isfile(path) or open(path, encoding="utf-8").read() != text:
                bad.append(rel)
        have = {f"bricks/{f}" for f in os.listdir(os.path.join(OUT, "bricks"))} if os.path.isdir(os.path.join(OUT, "bricks")) else set()
        extra = sorted(have - set(files))
        if bad or extra:
            print(f"catalog differs: {len(bad)} files would change ({', '.join(bad[:5])}{', ...' if len(bad) > 5 else ''})"
                  + (f"; {len(extra)} sheets have no brick ({', '.join(extra[:5])})" if extra else "")
                  + ". Run: python3 scripts/build_catalog.py")
            sys.exit(1)
        print(f"catalog ok: {sum(1 for f in files if f.startswith('bricks/'))} sheets and {sum(1 for f in files if f.endswith('.md') and not f.startswith('bricks/'))} indexes")
        return
    os.makedirs(os.path.join(OUT, "bricks"), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, "bricks")):
        if f"bricks/{f}" not in files:
            os.remove(os.path.join(OUT, "bricks", f))
    for rel, text in files.items():
        with open(os.path.join(OUT, rel), "w", encoding="utf-8") as fh:
            fh.write(text)
    print(f"wrote catalog/: {sum(1 for f in files if f.startswith('bricks/'))} sheets and {sum(1 for f in files if f.endswith('.md') and not f.startswith('bricks/'))} indexes")


if __name__ == "__main__":
    main()
