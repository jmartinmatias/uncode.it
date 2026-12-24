"""What the comparison scripts (scripts/*_diff.py) share: running a Lean driver, a TypeScript or Go
driver that speaks JSON, and a Rust example driver. Until 30 Nov 2026 each script carried its own
copy (26 identical copies of one function, 20 of another).
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEAN = os.path.join(ROOT, "proofs", "lean")
RUST = os.path.join(ROOT, "implementations", "rust")


def lean_rows(driver, lines, keep_empty=True):
    """Run proofs/lean/diff/<driver>.lean on one case per line; its answer lines, one per case.
    Exits when Lean fails or does not answer every case."""
    out = subprocess.run(["lake", "env", "lean", "--run", "diff/%s.lean" % driver], cwd=LEAN,
                         input="".join(l + "\n" for l in lines), capture_output=True, text=True, timeout=1800)
    rows = [l for l in out.stdout.splitlines() if (keep_empty or l) and not l.startswith("diff/")]
    if out.returncode != 0 or len(rows) != len(lines):
        sys.exit("lean did not answer every case:\n" + out.stderr[-2000:])
    return rows


def run_json(cmd, cwd, payload):
    """Run a driver that reads JSON on standard input and writes JSON; exits when it fails."""
    out = subprocess.run(cmd, cwd=cwd, input=json.dumps(payload), capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("%s failed:\n%s" % (" ".join(cmd), (out.stdout + out.stderr)[-2000:]))
    return json.loads(out.stdout)


def rust_example(crate, example, text, release=False):
    """Build the example driver `example` of the Rust crate `crate` and run it on `text`; what it printed.
    release: build it optimised, for a driver that checks signatures (about 2 s a case otherwise)."""
    build = subprocess.run(["cargo", "build", "-q", "--example", example, "-p", crate] + (["--release"] if release else []), cwd=RUST,
                           capture_output=True, text=True, timeout=1800)
    if build.returncode != 0:
        sys.exit("the Rust driver did not build:\n" + build.stderr[-2000:])
    out = subprocess.run([os.path.join(RUST, "target", "release" if release else "debug", "examples", example)], input=text,
                         capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        sys.exit("the Rust driver failed:\n" + out.stderr[-2000:])
    return out.stdout
