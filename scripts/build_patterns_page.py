#!/usr/bin/env python3
"""Write docs/index.html: every reasoning pattern and the system prompt in one page that needs nothing else.

Until 25 Dec 2026 the page fetched each pattern and the prompt from ../implementations and ../examples.
That works only from a web server at the root of the repository. Opened as a file, the button put a
link on the clipboard and said nothing; served from docs/, it copied the server's 404 page and said
"Copied!"; no pattern opened in either.

    python3 scripts/build_patterns_page.py           write the page
    python3 scripts/build_patterns_page.py --check   exit 1 when it is not what the repository gives
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as fh:
        return fh.read()


def build():
    template, texts, levels = read("scripts/patterns_template.html"), {}, {}
    for path in glob.glob(os.path.join(ROOT, "implementations/reasoning/level-[0-9]*/*/pattern.md")):
        level, name = path.split(os.sep)[-3:-1]
        texts[name] = re.sub(r"\A---\n.*?\n---\n+", "", read(path), flags=re.S)  # without the review date on top
        levels[name] = int(level.removeprefix("level-"))
    listed = {name: int(level) for level, name in re.findall(r'^  \[(\d+), "([a-z-]+)", ', template, re.M)}
    if listed != levels:
        sys.exit(f"build_patterns_page: scripts/patterns_template.html and implementations/reasoning differ on: {sorted(set(listed.items()) ^ set(levels.items()))}")
    prompt = re.search(r"^## The Prompt\n+```\n(.*?)^```$", read("examples/system-prompt/uncode-reasoning.md"), re.M | re.S)
    if not prompt:
        sys.exit("build_patterns_page: examples/system-prompt/uncode-reasoning.md has no prompt block under '## The Prompt'")
    in_prompt = set(re.findall(r"^- ([a-z-]+):", prompt.group(1), re.M)) & set(texts)
    data = {"inPrompt": f"{len(in_prompt)} of the {len(texts)}", "prompt": prompt.group(1), "patterns": {n: texts[n] for n in sorted(texts)}}
    # one line for each pattern, so that a change to one shows as one line
    return template.replace("/*TEXTS*/{}", json.dumps(data, ensure_ascii=False, indent=0).replace("</", "<\\/"))


def main():
    page, path = build(), os.path.join(ROOT, "docs", "index.html")
    if "--check" in sys.argv:
        if read("docs/index.html") != page:
            sys.exit("docs/index.html is not what the repository gives; run python3 scripts/build_patterns_page.py")
        print("docs/index.html ok")
        return
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"wrote docs/index.html: {len(page) // 1024} KB")


if __name__ == "__main__":
    main()
