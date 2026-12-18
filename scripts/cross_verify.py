#!/usr/bin/env python3
"""
Cross-language equivalence verifier for the uncode dark factory.

Verifies that implementations of the same primitive across TypeScript, Python,
and Go produce functionally equivalent results by running each language's test
suite and comparing outcomes.

Usage:
    python3 cross_verify.py --level 0
    python3 cross_verify.py --level 0 --primitive identity
    python3 cross_verify.py --all
    python3 cross_verify.py --report
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
IMPL_DIR = ROOT / "implementations"
SPECS_DIR = ROOT / "specs"
CACHE_PATH = Path(__file__).resolve().parent / "cross_verify_cache.json"
REPORT_DIR = ROOT / "reports"
REPORT_PATH = REPORT_DIR / "cross-language-verification.md"

# One primitive's tests in one language must finish within this. keeper's TypeScript suite (187 tests) takes about
# 56 s on the Mac mini, so 60 s failed it as a divergence whenever the machine was a little busy (18 Dec 2026).
TEST_TIMEOUT = 180

LANGUAGES = ("typescript", "python", "go")
LANG_SHORT = {"typescript": "TS", "python": "PY", "go": "GO"}

# Python directory names that diverge from spec names
# (Python uses underscores / trailing underscores to avoid keyword collisions)
PYTHON_DIR_ALIASES: dict[str, str] = {
    "not": "not_",
    "or": "or_",
    "is-type": "is_type",
    "valid-text": "valid_text",
    "select": "select-pattern",
}

# TS directory aliases: spec_name -> ts_dir_name
# tap-l1 is a TS-only duplicate of tap at level-1; maps to canonical spec name "tap"
TS_DIR_ALIASES: dict[str, str] = {
    "tap": "tap-l1",  # TS level-1 has tap-l1 dir; canonical spec name is "tap"
}
GO_DIR_ALIASES: dict[str, str] = {}

DIR_ALIASES: dict[str, dict[str, str]] = {
    "typescript": TS_DIR_ALIASES,
    "python": PYTHON_DIR_ALIASES,
    "go": GO_DIR_ALIASES,
}


class Status(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    SKIP = "SKIP"
    ERROR = "ERROR"
    MISSING = "MISSING"


@dataclass
class TestResult:
    language: str
    primitive: str
    level: int
    status: str  # Status value
    exit_code: int
    stdout: str
    stderr: str
    duration_s: float
    timestamp: str
    test_file_hash: str = ""

    def passed(self) -> bool:
        return self.status == Status.PASS.value


@dataclass
class Divergence:
    primitive: str
    level: int
    kind: str  # "behavioral" or "coverage_gap"
    detail: str
    languages_pass: list[str] = field(default_factory=list)
    languages_fail: list[str] = field(default_factory=list)
    languages_missing: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Runtime detection
# ---------------------------------------------------------------------------

def _runtime_available(lang: str) -> tuple[bool, str]:
    """Check whether the runtime for *lang* is available. Returns (ok, reason)."""
    checks = {
        "typescript": (["npx", "--version"], "npx (Node.js)"),
        "python": (["python3", "--version"], "python3"),
        "go": (["go", "version"], "go"),
    }
    cmd, label = checks[lang]
    try:
        subprocess.run(
            cmd,
            capture_output=True,
            timeout=15,
        )
        return True, ""
    except FileNotFoundError:
        return False, f"{label} not found on PATH"
    except subprocess.TimeoutExpired:
        return False, f"{label} timed out during availability check"


_RUNTIME_CACHE: dict[str, tuple[bool, str]] = {}


def runtime_available(lang: str) -> tuple[bool, str]:
    if lang not in _RUNTIME_CACHE:
        _RUNTIME_CACHE[lang] = _runtime_available(lang)
    return _RUNTIME_CACHE[lang]


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def _dir_name_for_lang(primitive: str, lang: str) -> str:
    """Map a spec-level primitive name to its implementation directory name."""
    return DIR_ALIASES.get(lang, {}).get(primitive, primitive)


def discover_primitives(level: int) -> list[str]:
    """Return sorted list of primitive names from the spec directory for a level."""
    spec_level = SPECS_DIR / f"level-{level}"
    if not spec_level.is_dir():
        return []
    return sorted(
        d.name
        for d in spec_level.iterdir()
        if d.is_dir() and not d.name.startswith(".")
    )


def discover_levels() -> list[int]:
    """Return sorted list of all levels that have spec directories."""
    levels: list[int] = []
    for d in SPECS_DIR.iterdir():
        if d.is_dir() and d.name.startswith("level-"):
            try:
                levels.append(int(d.name.split("-", 1)[1]))
            except ValueError:
                pass
    return sorted(levels)


def implementation_exists(lang: str, level: int, primitive: str) -> Optional[Path]:
    """Return the implementation directory if it exists, else None."""
    dirname = _dir_name_for_lang(primitive, lang)
    p = IMPL_DIR / lang / f"level-{level}" / dirname
    if p.is_dir():
        return p
    return None


def _test_files_hash(impl_dir: Path) -> str:
    """Hash all test files in a directory for cache invalidation."""
    h = hashlib.sha256()
    test_files = sorted(impl_dir.glob("*test*"))
    for tf in test_files:
        if tf.is_file():
            h.update(tf.read_bytes())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------------
# Test execution
# ---------------------------------------------------------------------------

def run_typescript_tests(impl_dir: Path) -> tuple[int, str, str, float]:
    """Run TypeScript tests. Returns (exit_code, stdout, stderr, duration)."""
    test_files = list(impl_dir.glob("*.test.ts"))
    if not test_files:
        return -1, "", "No .test.ts files found", 0.0

    # Try scenarios.test.ts first, fall back to any test file
    target = impl_dir / "scenarios.test.ts"
    if not target.exists():
        target = test_files[0]

    start = time.monotonic()
    try:
        result = subprocess.run(
            ["npx", "tsx", str(target)],
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT,
            cwd=str(impl_dir),
        )
        elapsed = time.monotonic() - start
        return result.returncode, result.stdout, result.stderr, elapsed
    except subprocess.TimeoutExpired:
        return -1, "", f"Test execution timed out ({TEST_TIMEOUT}s)", time.monotonic() - start
    except Exception as e:
        return -1, "", str(e), time.monotonic() - start


def run_python_tests(impl_dir: Path) -> tuple[int, str, str, float]:
    """Run Python tests via pytest. Returns (exit_code, stdout, stderr, duration)."""
    test_files = list(impl_dir.glob("test_*.py"))
    if not test_files:
        return -1, "", "No test_*.py files found", 0.0

    start = time.monotonic()
    try:
        result = subprocess.run(
            # Each brick's tests in its own folder, imported by path: tap, select and queue share
            # their names with other modules (select and queue with Python's own), so a run from the
            # top could not import them (until 29 Nov 2026 queue always failed here, as a divergence).
            ["python3", "-m", "pytest", ".", "-q", "--tb=short", "--import-mode=importlib", "-p", "no:cacheprovider"],
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT,
            cwd=str(impl_dir),
        )
        elapsed = time.monotonic() - start
        return result.returncode, result.stdout, result.stderr, elapsed
    except subprocess.TimeoutExpired:
        return -1, "", f"Test execution timed out ({TEST_TIMEOUT}s)", time.monotonic() - start
    except Exception as e:
        return -1, "", str(e), time.monotonic() - start


def run_go_tests(impl_dir: Path) -> tuple[int, str, str, float]:
    """Run Go tests. Returns (exit_code, stdout, stderr, duration)."""
    test_files = list(impl_dir.glob("*_test.go"))
    if not test_files:
        return -1, "", "No *_test.go files found", 0.0

    start = time.monotonic()
    try:
        result = subprocess.run(
            ["go", "test", "./...", "-v"],
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT,
            cwd=str(impl_dir),
        )
        elapsed = time.monotonic() - start
        return result.returncode, result.stdout, result.stderr, elapsed
    except subprocess.TimeoutExpired:
        return -1, "", f"Test execution timed out ({TEST_TIMEOUT}s)", time.monotonic() - start
    except Exception as e:
        return -1, "", str(e), time.monotonic() - start


RUNNERS = {
    "typescript": run_typescript_tests,
    "python": run_python_tests,
    "go": run_go_tests,
}


# ---------------------------------------------------------------------------
# Cache
# ---------------------------------------------------------------------------

def load_cache() -> dict:
    if CACHE_PATH.exists():
        try:
            return json.loads(CACHE_PATH.read_text())
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_cache(cache: dict) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, indent=2) + "\n")


def cache_key(lang: str, level: int, primitive: str) -> str:
    return f"{lang}:level-{level}:{primitive}"


def is_cache_valid(cache: dict, key: str, current_hash: str) -> bool:
    """A cached result is valid if the test file hash matches and status was PASS."""
    entry = cache.get(key)
    if entry is None:
        return False
    if entry.get("test_file_hash") != current_hash:
        return False
    if entry.get("status") != Status.PASS.value:
        return False
    return True


# ---------------------------------------------------------------------------
# Core verification
# ---------------------------------------------------------------------------

def verify_primitive(
    lang: str,
    level: int,
    primitive: str,
    cache: dict,
    force: bool = False,
) -> TestResult:
    """Run tests for a single primitive in a single language."""
    # Check runtime
    ok, reason = runtime_available(lang)
    if not ok:
        return TestResult(
            language=lang,
            primitive=primitive,
            level=level,
            status=Status.SKIP.value,
            exit_code=-1,
            stdout="",
            stderr=f"Runtime unavailable: {reason}",
            duration_s=0.0,
            timestamp=_now_iso(),
        )

    # Check implementation exists
    impl_dir = implementation_exists(lang, level, primitive)
    if impl_dir is None:
        return TestResult(
            language=lang,
            primitive=primitive,
            level=level,
            status=Status.MISSING.value,
            exit_code=-1,
            stdout="",
            stderr=f"No implementation directory for {lang}/level-{level}/{primitive}",
            duration_s=0.0,
            timestamp=_now_iso(),
        )

    # Check cache
    file_hash = _test_files_hash(impl_dir)
    key = cache_key(lang, level, primitive)
    if not force and is_cache_valid(cache, key, file_hash):
        cached = cache[key]
        return TestResult(
            language=lang,
            primitive=primitive,
            level=level,
            status=cached["status"],
            exit_code=cached["exit_code"],
            stdout=cached.get("stdout", ""),
            stderr=cached.get("stderr", ""),
            duration_s=cached.get("duration_s", 0.0),
            timestamp=cached.get("timestamp", ""),
            test_file_hash=file_hash,
        )

    # Run tests
    runner = RUNNERS[lang]
    exit_code, stdout, stderr, duration = runner(impl_dir)

    if exit_code == 0:
        status = Status.PASS.value
    elif exit_code == -1:
        status = Status.ERROR.value
    else:
        status = Status.FAIL.value

    result = TestResult(
        language=lang,
        primitive=primitive,
        level=level,
        status=status,
        exit_code=exit_code,
        stdout=stdout,
        stderr=stderr,
        duration_s=round(duration, 3),
        timestamp=_now_iso(),
        test_file_hash=file_hash,
    )

    # Update cache
    cache[key] = asdict(result)
    return result


def detect_divergences(
    results: dict[str, TestResult],
    level: int,
    primitive: str,
) -> list[Divergence]:
    """Given results keyed by language, detect divergences."""
    divergences: list[Divergence] = []

    # Partition by status
    passed = [lang for lang, r in results.items() if r.passed()]
    failed = [
        lang for lang, r in results.items()
        if r.status in (Status.FAIL.value, Status.ERROR.value)
    ]
    missing = [lang for lang, r in results.items() if r.status == Status.MISSING.value]
    skipped = [lang for lang, r in results.items() if r.status == Status.SKIP.value]

    present_langs = [l for l in LANGUAGES if l not in missing and l not in skipped]

    # Coverage gap: exists in some languages but not all
    if missing and present_langs:
        divergences.append(Divergence(
            primitive=primitive,
            level=level,
            kind="coverage_gap",
            detail=(
                f"Implemented in {', '.join(LANG_SHORT[l] for l in present_langs)} "
                f"but missing in {', '.join(LANG_SHORT[l] for l in missing)}"
            ),
            languages_pass=passed,
            languages_fail=failed,
            languages_missing=missing,
        ))

    # Behavioral divergence: passes in some, fails in others
    if passed and failed:
        fail_details = []
        for lang in failed:
            r = results[lang]
            # Grab last few lines of output for context
            output = (r.stdout + "\n" + r.stderr).strip()
            tail = "\n".join(output.splitlines()[-8:]) if output else "(no output)"
            fail_details.append(f"  {LANG_SHORT[lang]}:\n{_indent(tail, 4)}")

        divergences.append(Divergence(
            primitive=primitive,
            level=level,
            kind="behavioral",
            detail=(
                f"PASS in {', '.join(LANG_SHORT[l] for l in passed)} "
                f"but FAIL in {', '.join(LANG_SHORT[l] for l in failed)}.\n"
                + "\n".join(fail_details)
            ),
            languages_pass=passed,
            languages_fail=failed,
            languages_missing=missing,
        ))

    return divergences


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------

def generate_report(
    all_results: dict[tuple[int, str], dict[str, TestResult]],
    all_divergences: list[Divergence],
    elapsed_total: float,
) -> str:
    """Generate the Markdown report."""
    lines: list[str] = []
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines.append("# Cross-Language Verification Report")
    lines.append("")
    lines.append(f"Generated: {now}")
    lines.append(f"Total runtime: {elapsed_total:.1f}s")
    lines.append("")

    # ---- Summary statistics ----
    total_tests = 0
    total_pass = 0
    total_fail = 0
    total_skip = 0
    total_missing = 0
    total_error = 0

    for results_by_lang in all_results.values():
        for r in results_by_lang.values():
            total_tests += 1
            if r.status == Status.PASS.value:
                total_pass += 1
            elif r.status == Status.FAIL.value:
                total_fail += 1
            elif r.status == Status.SKIP.value:
                total_skip += 1
            elif r.status == Status.MISSING.value:
                total_missing += 1
            elif r.status == Status.ERROR.value:
                total_error += 1

    behavioral = [d for d in all_divergences if d.kind == "behavioral"]
    coverage_gaps = [d for d in all_divergences if d.kind == "coverage_gap"]

    lines.append("## Summary")
    lines.append("")
    lines.append("| Metric | Count |")
    lines.append("|--------|-------|")
    lines.append(f"| Total test runs | {total_tests} |")
    lines.append(f"| Pass | {total_pass} |")
    lines.append(f"| Fail | {total_fail} |")
    lines.append(f"| Error | {total_error} |")
    lines.append(f"| Skip (runtime missing) | {total_skip} |")
    lines.append(f"| Missing (no implementation) | {total_missing} |")
    lines.append(f"| Behavioral divergences | {len(behavioral)} |")
    lines.append(f"| Coverage gaps | {len(coverage_gaps)} |")
    lines.append("")

    # ---- Coverage matrix ----
    # Group by level
    levels_seen: dict[int, list[str]] = {}
    for (level, prim) in sorted(all_results.keys()):
        levels_seen.setdefault(level, []).append(prim)

    for level, primitives in sorted(levels_seen.items()):
        lines.append(f"## Level {level} Coverage Matrix")
        lines.append("")
        header = "| Primitive | " + " | ".join(LANG_SHORT[l] for l in LANGUAGES) + " |"
        sep = "|-----------|" + "|".join("---:" for _ in LANGUAGES) + "|"
        lines.append(header)
        lines.append(sep)

        for prim in sorted(primitives):
            results_by_lang = all_results.get((level, prim), {})
            cells = []
            for lang in LANGUAGES:
                r = results_by_lang.get(lang)
                if r is None:
                    cells.append("--")
                else:
                    cells.append(_status_badge(r.status))
            lines.append(f"| {prim} | " + " | ".join(cells) + " |")

        lines.append("")

    # ---- Divergences ----
    if all_divergences:
        lines.append("## Divergences")
        lines.append("")

        if behavioral:
            lines.append("### Behavioral Divergences")
            lines.append("")
            for d in behavioral:
                lines.append(f"#### L{d.level}/{d.primitive}")
                lines.append("")
                lines.append(d.detail)
                lines.append("")

        if coverage_gaps:
            lines.append("### Coverage Gaps")
            lines.append("")
            for d in coverage_gaps:
                lines.append(f"- **L{d.level}/{d.primitive}**: {d.detail}")
            lines.append("")
    else:
        lines.append("## Divergences")
        lines.append("")
        lines.append("No divergences detected. All implementations are equivalent.")
        lines.append("")

    # ---- Per-primitive detail ----
    lines.append("## Detailed Results")
    lines.append("")

    for (level, prim), results_by_lang in sorted(all_results.items()):
        lines.append(f"### L{level}/{prim}")
        lines.append("")
        lines.append("| Language | Status | Exit Code | Duration |")
        lines.append("|----------|--------|-----------|----------|")
        for lang in LANGUAGES:
            r = results_by_lang.get(lang)
            if r is None:
                continue
            lines.append(
                f"| {LANG_SHORT[lang]} "
                f"| {_status_badge(r.status)} "
                f"| {r.exit_code} "
                f"| {r.duration_s:.3f}s |"
            )
        lines.append("")

    return "\n".join(lines)


def _status_badge(status: str) -> str:
    mapping = {
        Status.PASS.value: "PASS",
        Status.FAIL.value: "**FAIL**",
        Status.ERROR.value: "**ERROR**",
        Status.SKIP.value: "SKIP",
        Status.MISSING.value: "n/a",
    }
    return mapping.get(status, status)


def _indent(text: str, n: int) -> str:
    prefix = " " * n
    return "\n".join(prefix + line for line in text.splitlines())


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------------
# Printing helpers
# ---------------------------------------------------------------------------

_STATUS_SYMBOLS = {
    Status.PASS.value: "\033[32mPASS\033[0m",
    Status.FAIL.value: "\033[31mFAIL\033[0m",
    Status.ERROR.value: "\033[31mERROR\033[0m",
    Status.SKIP.value: "\033[33mSKIP\033[0m",
    Status.MISSING.value: "\033[90mn/a\033[0m",
}


def _print_result(r: TestResult) -> None:
    sym = _STATUS_SYMBOLS.get(r.status, r.status)
    cached = ""
    print(f"  {LANG_SHORT[r.language]:>2}  {sym}  ({r.duration_s:.3f}s){cached}")
    if r.status in (Status.FAIL.value, Status.ERROR.value):
        # Print last few lines of output for quick diagnosis
        output = (r.stdout + "\n" + r.stderr).strip()
        if output:
            for line in output.splitlines()[-5:]:
                print(f"       {line}")


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

def run_verification(
    levels: list[int],
    primitives: Optional[list[str]],
    force: bool = False,
) -> tuple[dict[tuple[int, str], dict[str, TestResult]], list[Divergence], float]:
    """
    Run the full verification pass.

    Returns (all_results, all_divergences, elapsed_seconds).
    """
    cache = load_cache()
    all_results: dict[tuple[int, str], dict[str, TestResult]] = {}
    all_divergences: list[Divergence] = []

    # Pre-check runtimes
    print("Checking runtimes...")
    for lang in LANGUAGES:
        ok, reason = runtime_available(lang)
        status = "\033[32mavailable\033[0m" if ok else f"\033[33munavailable ({reason})\033[0m"
        print(f"  {LANG_SHORT[lang]:>2}: {status}")
    print()

    start = time.monotonic()

    for level in sorted(levels):
        prims = primitives if primitives else discover_primitives(level)
        if not prims:
            print(f"Level {level}: no primitives found in specs")
            continue

        print(f"Level {level}: {len(prims)} primitives")
        print("-" * 50)

        for prim in prims:
            print(f"\n  {prim}:")
            results_for_prim: dict[str, TestResult] = {}

            for lang in LANGUAGES:
                result = verify_primitive(lang, level, prim, cache, force=force)
                results_for_prim[lang] = result
                _print_result(result)

            all_results[(level, prim)] = results_for_prim
            divergences = detect_divergences(results_for_prim, level, prim)
            all_divergences.extend(divergences)

            if divergences:
                for d in divergences:
                    kind_label = (
                        "\033[31mDIVERGENCE\033[0m"
                        if d.kind == "behavioral"
                        else "\033[33mCOVERAGE GAP\033[0m"
                    )
                    print(f"    {kind_label}")

        print()

    elapsed = time.monotonic() - start
    save_cache(cache)

    return all_results, all_divergences, elapsed


def check_reasoning_coverage(verbose: bool = False) -> dict:
    """Check that every code primitive has a corresponding reasoning pattern."""
    reasoning_dir = IMPL_DIR / "reasoning"
    code_langs = [l for l in LANGUAGES]  # typescript, python, go

    # Collect all primitives across code languages (with lang for alias resolution)
    code_primitives_with_lang: list[tuple[str, str, str]] = []  # (level, lang, prim)
    for lang in code_langs:
        lang_dir = IMPL_DIR / lang
        if not lang_dir.exists():
            continue
        for level_dir in lang_dir.iterdir():
            if not level_dir.is_dir() or not level_dir.name.startswith("level-"):
                continue
            for prim_dir in level_dir.iterdir():
                if prim_dir.is_dir():
                    code_primitives_with_lang.append((level_dir.name, lang, prim_dir.name))

    # Collect reasoning primitives
    reasoning_primitives: set[tuple[str, str]] = set()
    if reasoning_dir.exists():
        for level_dir in reasoning_dir.iterdir():
            if not level_dir.is_dir() or not level_dir.name.startswith("level-"):
                continue
            for prim_dir in level_dir.iterdir():
                if (prim_dir / "pattern.md").exists():
                    reasoning_primitives.add((level_dir.name, prim_dir.name))

    # Normalize code primitives to canonical spec names.
    # DIR_ALIASES format: spec_name -> lang_dir_name (used to find impl dirs from spec names).
    # Here we need the reverse: lang_dir_name -> spec_name, to normalize raw dir scans.
    # Build a reverse map per language: dir_name -> spec_name.
    reverse_by_lang: dict[str, dict[str, str]] = {}
    for lang, lang_aliases in DIR_ALIASES.items():
        reverse_by_lang[lang] = {dir_name: spec_name for spec_name, dir_name in lang_aliases.items()}

    normalized_code: set[tuple[str, str]] = set()
    for level, lang, prim in code_primitives_with_lang:
        canonical = reverse_by_lang.get(lang, {}).get(prim, prim)
        normalized_code.add((level, canonical))

    missing_from_reasoning = sorted(normalized_code - reasoning_primitives)
    orphans_in_reasoning = sorted(reasoning_primitives - normalized_code)
    covered = len(reasoning_primitives)
    total = len(normalized_code)
    pct = (covered / total * 100) if total > 0 else 0

    print(f"\n{'='*60}")
    print("REASONING COVERAGE REPORT")
    print(f"{'='*60}")
    print(f"Code primitives:      {total}")
    print(f"Reasoning patterns:   {covered}")
    print(f"Coverage:             {pct:.1f}%")

    if missing_from_reasoning:
        print(f"\nMissing from reasoning ({len(missing_from_reasoning)}):")
        for level, prim in missing_from_reasoning:
            print(f"  - {level}/{prim}")
    else:
        print("\n✅ All code primitives have reasoning patterns")

    if orphans_in_reasoning:
        print(f"\nReasoning-only (no code implementation) ({len(orphans_in_reasoning)}):")
        for level, prim in orphans_in_reasoning:
            print(f"  - {level}/{prim}")

    return {
        "total_code": total,
        "covered": covered,
        "coverage_pct": pct,
        "missing": missing_from_reasoning,
        "orphans": orphans_in_reasoning,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cross-language equivalence verifier for uncode primitives.",
    )
    parser.add_argument(
        "--level",
        type=int,
        help="Verify all primitives at this level (e.g., 0, 1, 2).",
    )
    parser.add_argument(
        "--primitive",
        type=str,
        help="Verify a specific primitive (requires --level).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Verify all levels and all primitives.",
    )
    parser.add_argument(
        "--report",
        action="store_true",
        help="Generate report from cached results only (no test execution).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Ignore cache and re-run all tests.",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Skip report generation.",
    )
    parser.add_argument(
        "--reasoning",
        action="store_true",
        help="Check reasoning pattern coverage across all code primitives",
    )

    args = parser.parse_args()

    # Validate arguments
    if not args.all and args.level is None and not args.report and not args.reasoning:
        parser.error("Specify --level N, --all, or --report.")

    if args.primitive and args.level is None:
        parser.error("--primitive requires --level.")

    # Reasoning coverage check
    if args.reasoning:
        check_reasoning_coverage(verbose=True)
        if not args.all and args.level is None and not args.report:
            sys.exit(0)

    # Report-only mode: regenerate from cache
    if args.report:
        cache = load_cache()
        if not cache:
            print("No cached results found. Run verification first.")
            sys.exit(1)

        all_results: dict[tuple[int, str], dict[str, TestResult]] = {}
        for key, entry in cache.items():
            lang, level_str, prim = key.split(":", 2)
            level = int(level_str.replace("level-", ""))
            r = TestResult(**{k: entry[k] for k in TestResult.__dataclass_fields__})
            all_results.setdefault((level, prim), {})[lang] = r

        all_divergences: list[Divergence] = []
        for (level, prim), results_by_lang in all_results.items():
            all_divergences.extend(detect_divergences(results_by_lang, level, prim))

        report = generate_report(all_results, all_divergences, 0.0)
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        REPORT_PATH.write_text(report)
        print(f"Report written to {REPORT_PATH}")
        sys.exit(0)

    # Determine levels to verify
    if args.all:
        check_reasoning_coverage()
        levels = discover_levels()
        if not levels:
            print("No spec levels found.")
            sys.exit(1)
    else:
        levels = [args.level]

    primitives = [args.primitive] if args.primitive else None

    # Run
    all_results, all_divergences, elapsed = run_verification(
        levels, primitives, force=args.force,
    )

    # Print summary
    behavioral = [d for d in all_divergences if d.kind == "behavioral"]
    coverage = [d for d in all_divergences if d.kind == "coverage_gap"]
    total = sum(len(v) for v in all_results.values())
    passed = sum(
        1 for v in all_results.values()
        for r in v.values()
        if r.passed()
    )

    print("=" * 50)
    print(f"Total: {total} test runs  |  {passed} passed  |  {elapsed:.1f}s")
    if behavioral:
        print(f"\033[31m  {len(behavioral)} behavioral divergence(s)\033[0m")
    if coverage:
        print(f"\033[33m  {len(coverage)} coverage gap(s)\033[0m")
    if not behavioral and not coverage:
        print("\033[32m  No divergences detected\033[0m")
    print()

    # Generate report
    if not args.no_report:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        report = generate_report(all_results, all_divergences, elapsed)
        REPORT_PATH.write_text(report)
        print(f"Report: {REPORT_PATH}")

    # Exit with error if divergences found
    if behavioral:
        sys.exit(1)


if __name__ == "__main__":
    main()
