#!/usr/bin/env python3
"""Build the Lean proofs and check what the documents say about them.

1. `lake build` in proofs/lean must succeed with no warning.
2. No proof may be skipped: no `sorry`, `admit`, `native_decide`, and no added `axiom`.
3. The theorem counts written in proofs/lean/README.md must be the counts in the files.

Until 24 Nov 2026 the proofs were built only on the author's machine. Nothing in the test
runner or on GitHub would have noticed a skipped proof.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LEAN = os.path.join(ROOT, "proofs", "lean")
problems = []

build = subprocess.run(["lake", "build"], cwd=LEAN, capture_output=True, text=True)
output = build.stdout + build.stderr
if build.returncode != 0:
    problems.append("lake build failed:\n" + output[-3000:])
elif re.search(r"^warning:", output, re.M):
    problems.append("lake build gave warnings:\n" + output[-3000:])

counts = {}
for path in sorted(glob.glob(os.path.join(LEAN, "Uncode", "*.lean"))):
    name = os.path.basename(path)[:-5]
    text = open(path, encoding="utf-8").read()
    code = re.sub(r"/-.*?-/", "", text, flags=re.S)  # comments may say the words
    code = re.sub(r"--.*", "", code)
    for word in ("sorry", "admit", "native_decide"):
        if re.search(rf"\b{word}\b", code):
            problems.append(f"{name}.lean uses `{word}`: a proof is skipped")
    if re.search(r"^\s*axiom\b", code, re.M):
        problems.append(f"{name}.lean adds an axiom")
    counts[name] = len(re.findall(r"^theorem\b", code, re.M))

readme = open(os.path.join(LEAN, "README.md"), encoding="utf-8").read()
for name, n in counts.items():
    said = re.search(rf"`Uncode/{name}\.lean`[^`]*?(\d+) theorems", readme)
    if not said:
        problems.append(f"proofs/lean/README.md does not give a theorem count for {name}.lean")
    elif int(said.group(1)) != n:
        problems.append(f"proofs/lean/README.md says {said.group(1)} theorems for {name}.lean; the file has {n}")

if problems:
    print("\n".join(problems))
    sys.exit(1)
total = sum(counts.values())
print(f"proofs ok: {total} theorems ({', '.join(f'{k} {v}' for k, v in counts.items())}), no skipped proof, no added axiom")
