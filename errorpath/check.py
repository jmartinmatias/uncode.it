#!/usr/bin/env python3
"""Check that the errors a description promises really come out.

    python3 errorpath/check.py <file or folder>...            the report, on the screen
    python3 errorpath/check.py --report out.md --json out.json <files>
    python3 errorpath/check.py --write-tests <folder> <files>  also write the pytest files
    python3 errorpath/check.py --spec SPEC.md <file>           read this spec with the docstrings

It ends with 1 when a description and the behaviour disagree, 0 otherwise. It imports and calls
the code it checks: point it at code you would be willing to run.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from errorpath import generator, report  # noqa: E402


def brick_faults(repo: str | Path, level: int | str, name: str) -> list[str]:
    """For the factory's build step: the disagreements in one Python brick, one line each,
    read with its spec. The brick's code runs in a process of its own, not in the caller's.
    An empty list means the brick may go on; a check that could not run says so in its line."""
    import json
    import subprocess
    import tempfile
    lvl = f"level-neg{-int(level)}" if str(level).lstrip("-").isdigit() and int(level) < 0 else f"level-{level}"
    folder = Path(repo) / "implementations" / "python" / lvl / name
    if not folder.is_dir():
        return []
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "findings.json"
        try:
            subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--quiet", "--json", str(out), str(folder)],
                           capture_output=True, text=True, timeout=300)
            findings = json.loads(out.read_text(encoding="utf-8"))
        except (subprocess.TimeoutExpired, OSError, ValueError) as exc:
            return [f"the error-path check did not finish: {type(exc).__name__}"]
    return [f"{f['function']} ({Path(f['path']).name}:{f['line']}): {f['promise']} -> {f['evidence']}"
            for f in findings if f["verdict"] == "disagrees"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--spec", help="a spec to read for every file (default: the one the layout points to)")
    ap.add_argument("--no-spec", action="store_true", help="read docstrings only")
    ap.add_argument("--report", help="write the report here, as markdown")
    ap.add_argument("--json", help="write the findings here, as JSON")
    ap.add_argument("--write-tests", metavar="FOLDER", help="write one pytest file per source file here")
    ap.add_argument("--quiet", action="store_true", help="print one line only")
    a = ap.parse_args(argv)
    findings = report.examine(a.paths, a.spec, use_spec=not a.no_spec)
    if a.write_tests:
        generator.write_tests(a.paths, a.write_tests, a.spec)
    text = report.to_markdown(findings)
    if a.report:
        Path(a.report).write_text(text, encoding="utf-8")
    if a.json:
        Path(a.json).write_text(report.to_json(findings), encoding="utf-8")
    bad = sum(f.verdict == "disagrees" for f in findings)
    if a.quiet or a.report:
        print(f"errorpath: {len(findings)} promised errors, {bad} disagree with the behaviour")
    else:
        print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
