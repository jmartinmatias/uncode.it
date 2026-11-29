"""Build docs/taxonomy.html: the taxonomy, the ontology and a knowledge graph (GraphRAG) of uncode.it.

Everything on the page is read from the repository, nothing is typed in by hand:
  specs/level-*/<brick>/SPEC.md       the bricks, their level, what each is composed from
  proofs/lean/library.json            which bricks have proved rules, the theorems, what proofs build on
  implementations/<language>/...      which languages hold each brick
  BUGS.md                             every fault: brick, languages, class, root cause, how found, open or fixed
  scripts/*_diff.py                   which bricks are checked against their Lean definition

    python3 scripts/build_taxonomy.py          writes docs/taxonomy.html (one file, no outside request)
"""
import json
import os
import re
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "taxonomy.html")

LEVELS = [("-3", "level-neg3", "Mathematics"), ("-1", "level-neg1", "Substrate"), ("0", "level-0", "Primitives"),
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
    rows, causes = [], {}
    for line in read("BUGS.md").split("\n"):
        m = re.match(r"^\| (RC\d+) \| (.+?) \|", line)
        if m:
            causes[m.group(1)] = m.group(2).strip()
            continue
        m = re.match(r"^\| (\d+)\*? \| ([^|]+?) \| ([−-]?\d+) \| (.+)$", line)
        if not m:
            continue
        named = [re.sub(r" laws?$", "", n.strip()) for n in re.split(r",| and ", m.group(2)) if n.strip()]
        cells = [c.strip() for c in m.group(4).split(" | ")]
        if len(cells) < 6:
            continue
        cls = next((c for c in cells[2:5] if c in ("A", "B", "C", "L")), "?")
        rc = re.findall(r"RC\d+", line)
        langs = [l for l in LANGS if LANG_NAME[l].lower() in cells[0].lower()]
        rows.append({"n": int(m.group(1)), "bricks": named, "level": m.group(3).replace("−", "-"), "langs": langs,
                     "summary": re.sub(r"\*\*|`", "", cells[1]), "class": cls, "rc": rc[0] if rc else "",
                     "found": re.sub(r"\*\*|`", "", cells[-1].rstrip(" |")) if len(cells) > 6 else "",
                     "open": "Not fixed" in line})
    return rows, causes


def diff_checks():
    out = {}
    names = {"gate": "gate", "keeper": "keeper", "machine": "kept-machine", "toolbox": "toolbox", "slips": "keeper",
             "clock": "keeper", "queue": "queue", "worker": "worker", "cache": "cache", "store": "store",
             "middleware": "middleware", "pipeline": "pipeline", "router": "router", "monitor": "monitor",
             "api_client": "api-client", "task_engine": "task-engine", "event_bus": "event-bus", "auth": "auth-system",
             "gateway": "api-gateway", "notification": "notification-system", "data_pipeline": "data-pipeline", "bug_detector": "bug-detector", "agent": "agent", "cli": "cli-tool", "web_service": "web-service", "council": "council", "factory": "factory", "evolver": "evolver", "registry": "registry", "federation": "federation", "genesis": "genesis", "observer": "observer", "governor": "governor"}
    for f in sorted(os.listdir(os.path.join(ROOT, "scripts"))):
        m = re.match(r"(.+)_diff\.py$", f)
        if m and m.group(1) in names:
            out.setdefault(names[m.group(1)], []).append(f)
    return out


def main():
    bs = bricks()
    lib, sections, proved_by = proofs()
    fs, causes = faults()
    diffs = diff_checks()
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
        b["diff"] = diffs.get(b["id"], [])
    data = {"date": date, "branch": branch, "levels": [{"level": l, "name": n} for l, _, n in LEVELS],
            "bricks": bs, "sections": sections, "faults": fs, "causes": causes,
            "counts": lib["counts"], "langNames": LANG_NAME}
    html = open(os.path.join(ROOT, "scripts", "taxonomy_template.html"), encoding="utf-8").read()
    html = html.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    # The repository copy is a whole document; the body alone (BODY_OUT) is what an artifact host wraps.
    with open(OUT, "w", encoding="utf-8") as f:
        f.write('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n' + html.replace("<style>", "</head>\n<body>\n<style>", 1)
                if False else '<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n' + html + "\n</html>\n")
    if os.environ.get("BODY_OUT"):
        with open(os.environ["BODY_OUT"], "w", encoding="utf-8") as f:
            f.write(html.replace('<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n', ""))
    print("wrote %s: %d bricks, %d proof sections, %d theorems, %d faults, %d root causes, %d KB"
          % (os.path.relpath(OUT, ROOT), len(bs), len(sections), lib["counts"]["theorems"], len(fs), len(causes),
             len(html) // 1024))


if __name__ == "__main__":
    main()
