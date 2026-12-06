"""The build step's hook: a brick that hides a promised error gives fault lines; an honest one, none."""
import shutil
from pathlib import Path

from errorpath.check import brick_faults

HERE = Path(__file__).resolve().parent


def make_repo(tmp_path, example):
    brick = tmp_path / "implementations" / "python" / "level-1" / "attempt"
    spec = tmp_path / "specs" / "level-1" / "attempt"
    brick.mkdir(parents=True)
    spec.mkdir(parents=True)
    shutil.copy(HERE / "examples" / example, brick / "__init__.py")
    shutil.copy((HERE / "examples" / example).with_suffix("").with_suffix(".SPEC.md"), spec / "SPEC.md")
    return tmp_path


def test_a_brick_that_hides_the_error_its_spec_promises(tmp_path):
    (line,) = brick_faults(make_repo(tmp_path, "traps/t08_spec_only.py"), 1, "attempt")
    assert line.startswith("attempt (__init__.py:5): Throws the LAST error") and "did not come out" in line


def test_an_honest_brick_and_a_missing_one(tmp_path):
    repo = make_repo(tmp_path, "clean/c08_spec_only.py")
    assert brick_faults(repo, 1, "attempt") == []
    assert brick_faults(repo, 1, "no-such-brick") == []


def test_the_orchestrator_asks_for_python_bricks_only(tmp_path, monkeypatch):
    import importlib.util
    import logging
    monkeypatch.setattr(logging, "FileHandler", lambda *a, **k: logging.NullHandler())   # no factory.log from a test
    spec = importlib.util.spec_from_file_location("orchestrator_under_test", HERE.parent / "scripts" / "orchestrator.py")
    orch = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(orch)
    monkeypatch.setattr(orch, "REPO", make_repo(tmp_path, "traps/t08_spec_only.py"))
    assert orch.error_path_faults("go", 1, "attempt") == []
    assert len(orch.error_path_faults("python", 1, "attempt")) == 1
    monkeypatch.setattr(orch, "REPO", HERE.parent)
    assert orch.error_path_faults("python", 1, "retry") == []
