"""The generator's tests fail exactly where the report finds a disagreement."""
import subprocess
import sys
from pathlib import Path

from errorpath import check, generator, report

HERE = Path(__file__).resolve().parent
TRAPS, CLEAN = HERE / "examples" / "traps", HERE / "examples" / "clean"


def run_pytest(folder):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", "/dev/null",
                        "--rootdir", str(folder), str(folder)], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_one_test_per_function_that_promises(tmp_path):
    src = tmp_path / "shop.py"
    src.write_text('def a(x: str):\n    """Raises ValueError if x is not a number."""\n    return int(x)\n\n\n'
                   'def b(x):\n    """Add one."""\n    return x + 1\n\n\n'
                   'class C:\n    def d(self, fn):\n        """Errors from fn are passed on."""\n        return fn()\n')
    (written,) = generator.write_tests([src], tmp_path / "held")
    text = written.read_text()
    assert written.name == "test_error_path_shop.py"
    assert text.count("\ndef test_") == 2 and "def test_a_error_comes_out" in text and "def test_C_d_error_comes_out" in text
    code, out = run_pytest(tmp_path / "held")
    assert code == 0 and "2 passed" in out, out


def test_no_promise_no_test_file(tmp_path):
    src = tmp_path / "plain.py"
    src.write_text('def b(x):\n    """Add one."""\n    return x + 1\n')
    assert generator.write_tests([src], tmp_path / "held") == []


def test_generated_tests_fail_on_every_trap_and_pass_on_every_clean_example(tmp_path):
    generator.write_tests([TRAPS], tmp_path / "traps")
    generator.write_tests([CLEAN], tmp_path / "clean")
    code, out = run_pytest(tmp_path / "traps")
    assert code == 1 and "10 failed" in out and "passed" not in out.splitlines()[-1], out
    code, out = run_pytest(tmp_path / "clean")
    assert code == 0 and "10 passed" in out, out


def test_report_lists_each_disagreement_with_its_place(tmp_path):
    findings = report.examine([TRAPS / "t01_except_returns_default.py", CLEAN / "c01_parse_amount.py"])
    assert [(Path(f.path).name, f.function, f.verdict) for f in findings] == [
        ("t01_except_returns_default.py", "parse_amount", "disagrees"), ("c01_parse_amount.py", "parse_amount", "agrees")]
    text = report.to_markdown(findings)
    assert "1 disagree with the behaviour, 1 agree, 0 were not reached" in text
    assert "t01_except_returns_default.py:4" in text and "ValueError: If text is not a number." in text
    assert "\u2014" not in text
    assert '"verdict": "disagrees"' in report.to_json(findings)


def test_spec_beside_the_file_and_spec_of_a_brick():
    assert report.find_spec(TRAPS / "t08_spec_only.py").name == "t08_spec_only.SPEC.md"
    brick = HERE.parent / "implementations" / "python" / "level-1" / "retry" / "__init__.py"
    assert report.find_spec(brick) == HERE.parent / "specs" / "level-1" / "retry" / "SPEC.md"
    assert report.find_spec(TRAPS / "t01_except_returns_default.py") is None


def test_a_file_that_cannot_be_imported_is_not_a_fault(tmp_path):
    src = tmp_path / "broken.py"
    src.write_text('import no_such_module_anywhere\n\n\ndef a(x):\n    """Raises ValueError if x is negative."""\n')
    (finding,) = report.examine([src])
    assert finding.verdict == "not_reached" and "could not be imported" in finding.evidence


def test_check_ends_with_1_on_a_disagreement_and_writes_the_files(tmp_path, capsys):
    out = tmp_path / "r.md"
    assert check.main(["--report", str(out), "--json", str(tmp_path / "r.json"),
                       "--write-tests", str(tmp_path / "held"), str(TRAPS / "t04_guard_returns.py")]) == 1
    assert "1 disagree" in capsys.readouterr().out and "withdraw" in out.read_text()
    assert (tmp_path / "r.json").exists() and (tmp_path / "held" / "test_error_path_t04_guard_returns.py").exists()
    assert check.main(["--quiet", str(CLEAN)]) == 0
