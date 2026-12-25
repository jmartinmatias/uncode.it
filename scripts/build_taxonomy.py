"""Build docs/taxonomy.html: the taxonomy, the ontology and a knowledge graph (GraphRAG) of uncode.it.

Everything on the page is read from the repository, nothing is typed in by hand:
  specs/level-*/<brick>/SPEC.md       the bricks, their level, what each is composed from
  proofs/lean/library.json            which bricks have proved rules, the theorems, what proofs build on
  implementations/<language>/...      which languages hold each brick
  BUGS.md                             every fault: brick, languages, class, root cause, how found, open or fixed
  scripts/*_diff.py                   which bricks are checked against their Lean definition

    python3 scripts/build_taxonomy.py          writes docs/taxonomy.html (one file, no outside request)
    python3 scripts/build_taxonomy.py --check  exit 1 when the page is not what the repository gives (the
                                               day and the branch of its data may differ)
"""
import json
import os
import re
import subprocess
import sys

from build_catalog import comparisons, runs_lean

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "taxonomy.html")

LEVELS = [("-3", "level-neg3", "Mathematics"), ("-2", "level-neg2", "Hardware"), ("-1", "level-neg1", "Substrate"), ("0", "level-0", "Primitives"),
          ("1", "level-1", "Molecules"), ("2", "level-2", "Proteins"), ("3", "level-3", "Cells"),
          ("4", "level-4", "Organs"), ("5", "level-5", "Organisms"), ("6", "level-6", "Ecosystems"),
          ("7", "level-7", "Civilisations"), ("8", "level-8", "Awareness"), ("9", "level-9", "Wisdom"),
          ("10", "level-10", "Connection")]
LANGS = ["typescript", "python", "go", "rust", "lunna", "reasoning"]
LANG_NAME = {"typescript": "TypeScript", "python": "Python", "go": "Go", "rust": "Rust", "lunna": "lunna", "reasoning": "Reasoning"}
ALIAS = {"memoize": "memo"}


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def level_title(folder):
    """The level's name from specs/LEVELS.md when it has one."""
    return None


def bricks():
    out = []
    for lv, folder, name in LEVELS:
        base = os.path.join(ROOT, "specs", folder)
        if not os.path.isdir(base):
            continue
        for b in sorted(os.listdir(base)):
            spec = os.path.join(base, b, "SPEC.md")
            if not os.path.isfile(spec):
                continue
            text = open(spec, encoding="utf-8").read()
            purpose = ""
            m = re.search(r"## Purpose\s*\n(.+?)(\n\n|\n#)", text, re.S)
            if m:
                purpose = " ".join(m.group(1).split())
            comp = []
            m = re.search(r"## Composed From[^\n]*\n(.*?)(\n## |\Z)", text, re.S)
            if m:
                comp = re.findall(r"^- `([a-z0-9-]+)`", m.group(1), re.M)
            out.append({"id": b, "level": lv, "purpose": purpose, "composed": comp})
    return out


def languages_of(level, brick):
    """The same test as scripts/check_readme_counts.py, so the counts agree with the README."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("readme_counts", os.path.join(ROOT, "scripts", "check_readme_counts.py"))
    rc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rc)
    lv = {"-3": "neg3", "-1": "neg1"}.get(level, level)
    return [lang for lang in LANGS if rc.has(lang, lv, brick)]


def level0_theorems():
    """Level 0 is proved brick by brick under `### name` headings in Level0.lean."""
    out, current = {}, None
    for line in read("proofs/lean/Uncode/Level0.lean").split("\n"):
        m = re.match(r"/-! #{2,3} (.+?)(?::| \(| -/)", line)
        if m:
            names = [n.strip() for n in re.split(r",| and ", m.group(1)) if n.strip()]
            known = [n for n in names if os.path.isdir(os.path.join(ROOT, "specs", "level-0", n))]
            if known:  # a heading that names no brick (e.g. "deepEquals on nested data") goes on with the one before
                current = known
                for n in current:
                    out.setdefault(n, 0)
        elif current and line.startswith("theorem "):
            for n in current:
                out[n] += 1
    return out


def proofs():
    lib = json.load(open(os.path.join(ROOT, "proofs", "lean", "library.json"), encoding="utf-8"))
    by_brick, sections = {}, []
    for s in lib["bricks"]:
        title = s["id"].split("/", 1)[1]
        names = [ALIAS.get(n.strip(), n.strip()) for n in re.split(r",| and ", title) if n.strip()]
        thms = [d for d in s["decls"] if d["kind"] == "theorem"]
        sections.append({"id": s["id"], "level": s["level"], "title": title, "plain": s.get("plain", ""),
                         "theorems": [{"name": d["name"], "says": d.get("says", "")} for d in thms],
                         "builds_on": s.get("builds_on", [])})
        for n in names:
            by_brick.setdefault(n, []).append(s["id"])
    return lib, sections, by_brick


def faults():
    """Every numbered row of BUGS.md. The build stops when they are not the ones its running line counts:
    until 25 Dec 2026 a row at two levels, or at none (lunna, nolo, the packages), was left out unseen,
    35 of 701, and four rows decided and fixed on 30 Nov 2026 were shown as waiting on the owner."""
    rows, causes, text = [], {}, read("BUGS.md")
    for line in text.split("\n"):
        m = re.match(r"^\| (RC\d+) \| (.+?) \|", line)
        if m:
            causes[m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r"^\| (\d+)\*? \| ([^|]+?) \| ([^|]+?) \| (.+)$", line)
        if not m:
            continue
        named = [re.sub(r" laws?$", "", n.strip()) for n in re.split(r",| and ", m.group(2)) if n.strip()]
        cells = [c.strip() for c in m.group(4).split(" | ")]
        rc = re.findall(r"RC\d+", line)
        langs = [l for l in LANGS if LANG_NAME[l].lower() in cells[0].lower()]
        rows.append({"n": int(m.group(1)), "bricks": named, "levels": levels_of(m.group(3)), "langs": langs,
                     "summary": re.sub(r"\*\*|`", "", cells[1]), "class": next((c for c in cells[2:5] if c in ("A", "B", "C", "L")), "?"),
                     "rc": rc[0] if rc else "",
                     "found": re.sub(r"\*\*|`", "", cells[-1].rstrip(" |")) if len(cells) > 6 else "",
                     "open": "Not fixed" in line})
    later = {int(n) for r in rows for n in re.findall(r"^Row (\d+) fixed", r["summary"])}  # a later row that closes this one
    for r in rows:
        r["open"] = r["open"] and r["n"] not in later
    run = re.search(r"^Running figures[^:]*: (\d+) items; A (\d+), B (\d+), C (\d+), L (\d+);", text, re.M)
    real = (len(rows), *(sum(r["class"] == c for r in rows) for c in "ABCL"))
    if not run or tuple(map(int, run.groups())) != real:
        sys.exit(f"build_taxonomy: BUGS.md's running line says {run and run.groups()} (items, A, B, C, L); its rows give {real}")
    return rows, causes


def levels_of(cell):
    """The levels a row of BUGS.md names: "4, 5" is two, "0 to 5" is six, "language" or "n/a" none."""
    cell = cell.replace("−", "-")
    m = re.fullmatch(r"(-?\d+) to (-?\d+)", cell)
    if m:
        return [str(n) for n in range(int(m.group(1)), int(m.group(2)) + 1)]
    return re.findall(r"-?\d+", cell)


def main():
    bs = bricks()
    lib, sections, proved_by = proofs()
    fs, causes = faults()
    diffs = comparisons()
    date = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    l0 = level0_theorems()
    for b in bs:
        b["langs"] = languages_of(b["level"], b["id"])
        b["sections"] = proved_by.get(b["id"], [])
        if b["level"] == "0":
            b["proved"] = b["id"] in l0
            b["theorems"] = l0.get(b["id"], 0)
        else:
            b["proved"] = bool(b["sections"])
            b["theorems"] = sum(len(s["theorems"]) for s in sections if s["id"] in b["sections"])
        b["faults"] = [f["n"] for f in fs if b["id"] in f["bricks"]]
        b["diff"] = list(dict.fromkeys(os.path.basename(s.split()[0]) for s, _ in diffs.get(b["id"], []) if runs_lean(s)))
    data = {"date": date, "branch": branch, "levels": [{"level": l, "name": n} for l, _, n in LEVELS],
            "bricks": bs, "sections": sections, "faults": fs, "causes": causes,
            "counts": lib["counts"], "langNames": LANG_NAME}
    html = open(os.path.join(ROOT, "scripts", "taxonomy_template.html"), encoding="utf-8").read()
    html = html.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    # The repository copy is a whole document; the body alone (BODY_OUT) is what an artifact host wraps.
    page = '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n' + html + "\n</html>\n"
    if "--check" in sys.argv:
        def undated(text):
            return re.sub(r'\{"date":"[^"]*","branch":"[^"]*"', "{", text)
        if undated(read(os.path.relpath(OUT, ROOT))) != undated(page):
            sys.exit("docs/taxonomy.html is not what the repository gives; run python3 scripts/build_taxonomy.py")
        print(f"docs/taxonomy.html ok: {len(bs)} bricks, {len(fs)} faults, {sum(f['open'] for f in fs)} open")
        return
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(page)
    if os.environ.get("BODY_OUT"):
        with open(os.environ["BODY_OUT"], "w", encoding="utf-8") as f:
            f.write(html.replace('<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n', ""))
    print("wrote %s: %d bricks, %d proof sections, %d theorems, %d faults, %d root causes, %d KB"
          % (os.path.relpath(OUT, ROOT), len(bs), len(sections), lib["counts"]["theorems"], len(fs), len(causes),
             len(html) // 1024))


if __name__ == "__main__":
    main()
