"""The report: every place where a description and the behaviour disagree.

`examine` runs the reader and the probe over files and gives one finding per promise;
`to_markdown` and `to_json` write them out. A finding's verdict is the probe's: agrees,
disagrees or not_reached (see probe.py for what each means and how it is decided).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from . import probe, reader


@dataclass
class Finding:
    path: str
    function: str
    line: int
    kind: str
    error: str
    promise: str
    source: str        # docstring or spec
    verdict: str
    how: str
    evidence: str


def find_spec(path: str | Path) -> Path | None:
    """The spec that describes a file, where the layout says where it is: `name.SPEC.md` beside
    `name.py`, or specs/level-N/brick/SPEC.md for implementations/python/level-N/brick/."""
    path = Path(path).resolve()
    beside = path.with_name(path.stem + ".SPEC.md")
    if beside.exists():
        return beside
    m = re.search(r"(.*)/implementations/python/(level-[\w-]+)/([\w-]+)/[^/]+$", path.as_posix())
    if m:
        spec = Path(m.group(1)) / "specs" / m.group(2) / m.group(3) / "SPEC.md"
        if spec.exists():
            return spec
    return None


def python_files(paths: list[str | Path]) -> list[Path]:
    out: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            out += sorted(f for f in p.rglob("*.py")
                          if not f.name.startswith(("test_", "conftest")) and "__pycache__" not in f.parts)
        else:
            out.append(p)
    return out


def examine_file(path: str | Path, spec: str | Path | None = None, use_spec: bool = True) -> list[Finding]:
    if spec is None and use_spec:
        spec = find_spec(path)
    targets = reader.read_file(path, spec)
    if not targets:
        return []
    try:
        module = probe.load_module(path)
    except BaseException as exc:    # a file that cannot be imported cannot be probed
        return [Finding(str(path), t.qualname, t.lineno, p.kind, p.error, p.text, p.source, "not_reached", "",
                        f"the file could not be imported: {type(exc).__name__}: {exc}")
                for t in targets for p in t.promises]
    findings = []
    for t in targets:
        for p in t.promises:
            o = probe.check_promise(module, t.qualname, asdict(p), t.examples)
            findings.append(Finding(str(path), t.qualname, t.lineno, p.kind, p.error, p.text, p.source,
                                    o.verdict, o.how, o.evidence))
    return findings


def examine(paths: list[str | Path], spec: str | Path | None = None, use_spec: bool = True) -> list[Finding]:
    findings: list[Finding] = []
    for f in python_files(paths):
        findings += examine_file(f, spec, use_spec)
    return findings


def flagged_files(findings: list[Finding]) -> set[str]:
    return {f.path for f in findings if f.verdict == "disagrees"}


def to_json(findings: list[Finding]) -> str:
    return json.dumps([asdict(f) for f in findings], indent=1)


def to_markdown(findings: list[Finding]) -> str:
    count = {v: sum(f.verdict == v for f in findings) for v in ("disagrees", "agrees", "not_reached")}
    functions = len({(f.path, f.function) for f in findings})
    lines = ["# Error-path report", "",
             f"{len(findings)} promised errors in {functions} functions: "
             f"{count['disagrees']} disagree with the behaviour, {count['agrees']} agree, "
             f"{count['not_reached']} were not reached.", ""]
    lines += ["## Where the description and the behaviour disagree", ""]
    bad = [f for f in findings if f.verdict == "disagrees"]
    if not bad:
        lines += ["None.", ""]
    for f in bad:
        lines += [f"### `{f.function}` in {f.path}:{f.line}", "",
                  f"- The {f.source} says: {f.promise}",
                  f"- What happened: {f.evidence}",
                  f"- How it was seen: {f.how}", ""]
    rest = [f for f in findings if f.verdict == "not_reached"]
    lines += ["## Not reached", "",
              "No call got to these errors, and nothing showed them being hidden. They are not faults; "
              "they are promises this check could not test.", ""]
    lines += [f"- `{f.function}` in {f.path}:{f.line}: {f.promise} ({f.evidence})" for f in rest] or ["None."]
    lines += ["", "## Agree", ""]
    lines += [f"- `{f.function}` in {f.path}:{f.line}: {f.promise}" for f in findings if f.verdict == "agrees"] or ["None."]
    return "\n".join(lines) + "\n"
