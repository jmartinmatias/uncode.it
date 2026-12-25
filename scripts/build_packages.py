#!/usr/bin/env python3
"""Build the TypeScript bricks of levels 0 and 1 into one installable package, and prove it installs.

    python3 scripts/build_packages.py            build packages/typescript/core and its .tgz
    python3 scripts/build_packages.py --verify   also install the .tgz in an empty folder and run the bricks' own
                                                 tests against the installed package, not against the source

One package, @uncode/core, with one entry per brick:  import { compose } from '@uncode/core/compose'
Nothing here publishes. Publishing is `npm publish` on the .tgz, by a person with the npm account.
The output folder is generated and not committed.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "implementations", "typescript")
OUT = os.path.join(ROOT, "packages", "typescript", "core")
LEVELS = (0, 1)
NAME, VERSION = "@uncode/core", "0.1.1"
IMPORT = re.compile(r"""(from\s+|import\s*\(\s*|require\(\s*)(['"])(\.{1,2}/[^'"]+)\2""")


def bricks():
    """[(level, name)] for every brick that has a spec and a TypeScript index.ts."""
    out = []
    for level in LEVELS:
        specs = os.path.join(ROOT, "specs", f"level-{level}")
        for name in sorted(os.listdir(specs)):
            if os.path.isdir(os.path.join(specs, name)) and os.path.exists(os.path.join(SRC, f"level-{level}", name, "index.ts")):
                out.append((level, name))
    names = [n for _, n in out]
    clash = sorted({n for n in names if names.count(n) > 1})
    if clash:
        sys.exit(f"two levels hold a brick with the same name: {clash}")
    return out


def flatten(text, known):
    """Rewrite a brick's relative imports for the flat layout src/<brick>/index.ts. Refuse anything outside the package."""
    def one(m):
        parts = m.group(3).replace(".js", "").split("/")
        target = parts[-2] if parts[-1] == "index" and len(parts) >= 2 else None
        if target not in known:
            raise SystemExit(f"import {m.group(3)!r} does not point at a brick of levels {LEVELS}")
        return f"{m.group(1)}{m.group(2)}../{target}/index{m.group(2)}"
    return IMPORT.sub(one, text)


def run(cmd, cwd, quiet=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"failed: {' '.join(cmd)}\n{r.stdout[-3000:]}{r.stderr[-3000:]}")
    return r.stdout


def build():
    found = bricks()
    known = {n for _, n in found}
    shutil.rmtree(OUT, ignore_errors=True)
    for level, name in found:
        os.makedirs(os.path.join(OUT, "src", name))
        with open(os.path.join(SRC, f"level-{level}", name, "index.ts"), encoding="utf-8") as fh:
            text = flatten(fh.read(), known)
        with open(os.path.join(OUT, "src", name, "index.ts"), "w", encoding="utf-8") as fh:
            fh.write(text)
    exports = {f"./{n}": {"types": f"./dist/{n}/index.d.ts", "default": f"./dist/{n}/index.js"} for _, n in found}
    exports["./package.json"] = "./package.json"
    pkg = {"name": NAME, "version": VERSION,
           "description": "uncode.it levels 0 and 1: small, specified, tested building blocks. One entry per brick.",
           "license": "Apache-2.0", "repository": {"type": "git", "url": "git+https://github.com/jmartinmatias/uncode.it.git"},
           "sideEffects": False, "engines": {"node": ">=18"}, "files": ["dist", "README.md", "LICENSE", "NOTICE"], "exports": exports}
    for text in ("LICENSE", "NOTICE"):  # the licence asks that both go with every copy
        shutil.copy(os.path.join(ROOT, text), OUT)
    with open(os.path.join(OUT, "package.json"), "w") as fh:
        json.dump(pkg, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(OUT, "tsconfig.json"), "w") as fh:
        json.dump({"compilerOptions": {"target": "ES2020", "module": "commonjs", "moduleResolution": "node", "strict": True,
                                       "esModuleInterop": True, "declaration": True, "outDir": "dist", "rootDir": "src",
                                       "skipLibCheck": True, "types": ["node"],
                                       "typeRoots": [os.path.join(ROOT, "node_modules", "@types")]},
                   "include": ["src/**/*.ts"]}, fh, indent=2)
    rows = "\n".join(f"| `{NAME}/{n}` | {level} |" for level, n in found)
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# {NAME}\n\nThe level 0 and level 1 bricks of [uncode.it](https://github.com/jmartinmatias/uncode.it), "
                 f"in TypeScript. {len(found)} bricks, no dependencies.\n\n```ts\nimport {{ compose }} from '{NAME}/compose';\n"
                 f"import {{ pipe }} from '{NAME}/pipe';\n```\n\nEach brick has a written spec under `specs/` in the repository.\n\n"
                 f"| Import | Level |\n|---|---|\n{rows}\n")
    run([os.path.join(ROOT, "node_modules", ".bin", "tsc"), "-p", "tsconfig.json"], OUT)
    tgz = run(["npm", "pack", "--silent"], OUT).strip().splitlines()[-1]
    return found, os.path.join(OUT, tgz)


def verify(found, tgz):
    """Install the .tgz in an empty folder and run every brick's own tests against the installed package."""
    known = {n for _, n in found}
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "package.json"), "w") as fh:
            json.dump({"name": "uncode-verify", "private": True}, fh)
        run(["npm", "install", "--silent", "--no-audit", "--no-fund", tgz], tmp)
        os.symlink(os.path.join(ROOT, "node_modules", "@types"), os.path.join(tmp, "node_modules", "@types"))

        def to_package(here):
            def one(m):
                parts = m.group(3).replace(".js", "").split("/")
                target = here if parts[:-1] == ["."] else parts[-2]
                if parts[-1] != "index" or target not in known:
                    raise SystemExit(f"{here}: a test imports {m.group(3)!r}, which the package does not hold")
                return f"{m.group(1)}{m.group(2)}{NAME}/{target}{m.group(2)}"
            return one

        files = 0
        for level, name in found:
            folder = os.path.join(SRC, f"level-{level}", name)
            for test in sorted(f for f in os.listdir(folder) if f.endswith(".test.ts")):
                with open(os.path.join(folder, test), encoding="utf-8") as fh:
                    text = IMPORT.sub(to_package(name), fh.read())
                os.makedirs(os.path.join(tmp, "tests", name), exist_ok=True)
                with open(os.path.join(tmp, "tests", name, test), "w", encoding="utf-8") as fh:
                    fh.write(text)
                run(["npx", "--yes", "tsx", os.path.join("tests", name, test)], tmp)
                files += 1
        with open(os.path.join(tmp, "use.cjs"), "w") as fh:
            fh.write(f"const {{ compose }} = require('{NAME}/compose');\n"
                     "const r = compose((x) => x + 1, (x) => x * 2)(5);\nif (r !== 12) { console.error(r); process.exit(1); }  // compose runs left to right: (5 + 1) * 2\n")
        run(["node", "use.cjs"], tmp)
        with open(os.path.join(tmp, "use.mjs"), "w") as fh:
            fh.write(f"import {{ pipe }} from '{NAME}/pipe';\nif (typeof pipe !== 'function') process.exit(1);\n")
        run(["node", "use.mjs"], tmp)
        return files


def main(argv):
    found, tgz = build()
    print(f"built {NAME} {VERSION}: {len(found)} bricks -> {os.path.relpath(tgz, ROOT)} ({os.path.getsize(tgz) // 1024} KB)")
    if "--verify" in argv:
        files = verify(found, tgz)
        print(f"verified: installed in an empty folder; {files} test files of {len(found)} bricks pass against the installed package; require and import both work")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
