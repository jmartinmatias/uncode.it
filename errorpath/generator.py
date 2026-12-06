"""The generator: one small pytest test per function that promises an error.

The test is written from the description alone (docstring and spec), never from the code's
body, so it is a held-out test in the factory's sense: the builder of the code does not see it.
Each test asks one question, "does the promised error really come out?", through probe.py.
"""
from __future__ import annotations

import os
import re
from dataclasses import asdict
from pathlib import Path

from . import reader
from .report import find_spec

ROOT = Path(__file__).resolve().parent.parent     # the folder that holds errorpath/

HEAD = '''"""Error-path tests for {shown}, written by errorpath/generator.py from its
description{spec}. One test per function: does the error it promises really come out?
Do not edit; write it again with: python3 errorpath/check.py --write-tests <folder> <file>"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str((HERE / {root!r}).resolve()))
from errorpath.probe import check_promise, load_module  # noqa: E402

MODULE = load_module(HERE / {module!r})


def _keeps(function, promises, examples):
    outcomes = [check_promise(MODULE, function, p, examples) for p in promises]
    broken = [f"{{p['text']}} -> {{o.evidence}}" for p, o in zip(promises, outcomes) if o.verdict == "disagrees"]
    assert not broken, "the description and the behaviour disagree: " + "; ".join(broken)
    if not any(o.verdict == "agrees" for o in outcomes):
        pytest.skip("not reached: " + "; ".join(o.evidence for o in outcomes))
'''

TEST = '''

def test_{name}_error_comes_out():
    """{doc}"""
    _keeps({qualname!r}, {promises!r}, {examples!r})
'''


def test_source(path: str | Path, out_dir: str | Path, spec: str | Path | None = None) -> str | None:
    """The text of the test file for one source file, or None when it promises no error."""
    path, out_dir = Path(path).resolve(), Path(out_dir).resolve()
    if spec is None:
        spec = find_spec(path)
    targets = reader.read_file(path, spec)
    if not targets:
        return None
    rel = lambda p: Path(os.path.relpath(p, out_dir)).as_posix()   # noqa: E731
    shown = path.name if path.name != "__init__.py" else f"{path.parent.name}/__init__.py"
    text = HEAD.format(shown=shown, spec=f" and {Path(spec).name}" if spec else "", root=rel(ROOT), module=rel(path))
    for t in targets:
        doc = "; ".join(p.text for p in t.promises).replace("\\", "/").replace('"""', "'''")
        text += TEST.format(name=re.sub(r"\W", "_", t.qualname), doc=doc if len(doc) <= 300 else doc[:297] + "...",
                            qualname=t.qualname, promises=[asdict(p) for p in t.promises], examples=t.examples)
    return text


def test_file_name(path: str | Path) -> str:
    path = Path(path)
    stem = path.parent.name if path.name == "__init__.py" else path.stem
    return "test_error_path_" + re.sub(r"\W", "_", stem) + ".py"


def write_tests(paths: list[str | Path], out_dir: str | Path, spec: str | Path | None = None) -> list[Path]:
    """Write the test files for these source files into out_dir; the files written."""
    from .report import python_files
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for f in python_files(paths):
        text = test_source(f, out_dir, spec)
        if text is not None:
            target = out_dir / test_file_name(f)
            target.write_text(text, encoding="utf-8")
            written.append(target)
    return written
