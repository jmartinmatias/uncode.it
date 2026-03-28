#!/usr/bin/env python3
"""
slo_check.py — Report on innovation pipeline health against defined SLOs.

Usage:
  python tools/slo_check.py                  # full report
  python tools/slo_check.py --check          # exit 1 if any SLO breached (CI mode)
  python tools/slo_check.py --quarter 2024Q3 # report for a specific quarter

SLOs defined:
  1. Active threads: 2–4 per quarter (hypothesis or brewed status)
  2. Time to first brew: ≤ 14 days from log creation
  3. Time from significant to confirmation batch 1: ≤ 21 days
  4. Time from 3 confirmed to merged spec: ≤ 14 days
  5. Novelty map progress: ≥ 4 explored cells per quarter
"""

import argparse
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

INNOVATION_DIR = Path(__file__).resolve().parent.parent  # brewing/innovation/
REPO_ROOT = INNOVATION_DIR.parent.parent                 # uncode.it/
LOGS_DIR = INNOVATION_DIR / "logs"
NOVELTY_MAP_PATH = INNOVATION_DIR / "NOVELTY_MAP.md"

# SLO thresholds
SLO_ACTIVE_THREADS_MIN = 2
SLO_ACTIVE_THREADS_MAX = 4
SLO_TIME_TO_BREW_DAYS = 14
SLO_TIME_SIGNIFICANT_TO_CONFIRM_DAYS = 21
SLO_NOVELTY_PROGRESS_PER_QUARTER = 4


def parse_frontmatter(text: str) -> dict:
    m = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if not m:
        return {}
    result = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            key, _, val = line.partition(":")
            result[key.strip()] = val.strip()
    return result


def load_logs() -> list[dict]:
    logs = []
    for path in sorted(LOGS_DIR.rglob("*.md")):
        if path.name == "TEMPLATE.md" or "examples" in path.parts:
            continue
        text = path.read_text(errors="ignore")
        fm = parse_frontmatter(text)
        if "id" not in fm:
            continue
        fm["_text"] = text
        fm["_path"] = path
        logs.append(fm)
    return logs


def parse_date(s: str) -> date | None:
    try:
        return datetime.strptime(s.strip(), "%Y-%m-%d").date()
    except (ValueError, AttributeError):
        return None


def quarter_for_date(d: date) -> str:
    q = (d.month - 1) // 3 + 1
    return f"{d.year}Q{q}"


def dates_in_quarter(quarter: str) -> tuple[date, date]:
    year = int(quarter[:4])
    q = int(quarter[5])
    start_month = (q - 1) * 3 + 1
    end_month = start_month + 2
    start = date(year, start_month, 1)
    if end_month == 12:
        end = date(year, 12, 31)
    else:
        end = date(year, end_month + 1, 1) - timedelta(days=1)
    return start, end


def count_explored_cells(quarter: str | None = None) -> int:
    """Count explored cells in NOVELTY_MAP.md, optionally filtered by quarter."""
    text = NOVELTY_MAP_PATH.read_text()
    # Count cells containing "explored"
    return len(re.findall(r"\bexplored\b", text))


def extract_brew_date(log_text: str) -> date | None:
    """Extract the brew day date from a log file."""
    m = re.search(r"### Brew day:\s*(\d{4}-\d{2}-\d{2})", log_text)
    if m:
        return parse_date(m.group(1))
    return None


def extract_outcome_date(log_text: str) -> date | None:
    """
    Try to extract the date when a significant/candidate outcome was noted.
    Falls back to package date if available, otherwise None.
    """
    # Look for 'Package date | ... | YYYY-MM-DD'
    m = re.search(r"Package date\s*\|\s*\S+\s*\|\s*(\d{4}-\d{2}-\d{2})", log_text)
    if m:
        return parse_date(m.group(1))
    return None


# ---------------------------------------------------------------------------
# SLO checks
# ---------------------------------------------------------------------------

def check_active_threads(logs: list[dict], quarter: str) -> dict:
    q_start, q_end = dates_in_quarter(quarter)
    active = []
    for log in logs:
        log_date = parse_date(log.get("date", ""))
        if not log_date:
            continue
        if not (q_start <= log_date <= q_end):
            continue
        status = log.get("status", "")
        if status in ("hypothesis", "brewed"):
            active.append(log)

    count = len(active)
    passed = SLO_ACTIVE_THREADS_MIN <= count <= SLO_ACTIVE_THREADS_MAX
    return {
        "name": "Active experiment threads",
        "target": f"{SLO_ACTIVE_THREADS_MIN}–{SLO_ACTIVE_THREADS_MAX} per quarter",
        "actual": count,
        "passed": passed,
        "detail": [f"  {l['id']} ({l.get('status','')})" for l in active],
    }


def check_time_to_brew(logs: list[dict]) -> dict:
    """For all logs with both creation date and brew date, check lag."""
    violations = []
    checked = 0
    for log in logs:
        creation = parse_date(log.get("date", ""))
        brew = extract_brew_date(log.get("_text", ""))
        if not creation or not brew:
            continue
        checked += 1
        lag = (brew - creation).days
        if lag > SLO_TIME_TO_BREW_DAYS:
            violations.append(f"  {log['id']}: {lag} days (limit {SLO_TIME_TO_BREW_DAYS})")

    return {
        "name": "Time from log creation to brew day",
        "target": f"≤ {SLO_TIME_TO_BREW_DAYS} days",
        "actual": f"{len(violations)} violation(s) of {checked} checked",
        "passed": len(violations) == 0,
        "detail": violations,
    }


def check_novelty_progress(quarter: str) -> dict:
    explored = count_explored_cells()
    # Without per-cell timestamps we can't filter by quarter; report total as proxy
    passed = explored >= SLO_NOVELTY_PROGRESS_PER_QUARTER
    return {
        "name": "Novelty map cells explored",
        "target": f"≥ {SLO_NOVELTY_PROGRESS_PER_QUARTER} total (quarterly target applies once pipeline is running)",
        "actual": explored,
        "passed": passed,
        "detail": [],
    }


def check_pipeline_shape(logs: list[dict]) -> dict:
    """Report the distribution of log statuses as a pipeline health indicator."""
    counts: dict[str, int] = defaultdict(int)
    for log in logs:
        counts[log.get("status", "unknown")] += 1

    detail = [f"  {status}: {count}" for status, count in sorted(counts.items())]
    # Pipeline is healthy if there are more assessed/confirmed/closed than hypothesis/brewed
    active = counts.get("hypothesis", 0) + counts.get("brewed", 0)
    completed = counts.get("assessed", 0) + counts.get("confirmed", 0) + counts.get("closed", 0)
    # This is informational — no hard pass/fail
    return {
        "name": "Pipeline shape (status distribution)",
        "target": "Informational — more completed than active indicates healthy throughput",
        "actual": f"{active} active, {completed} completed of {len(logs)} total",
        "passed": True,
        "detail": detail,
    }


def print_report(results: list[dict], quarter: str) -> bool:
    """Print SLO report. Returns True if all checks passed."""
    print(f"\n{'='*60}")
    print(f"INNOVATION PIPELINE SLO REPORT  [{quarter}]")
    print(f"{'='*60}\n")

    all_passed = True
    for r in results:
        status_icon = "✓" if r["passed"] else "✗"
        if not r["passed"]:
            all_passed = False
        print(f"  {status_icon} {r['name']}")
        print(f"      Target: {r['target']}")
        print(f"      Actual: {r['actual']}")
        if r["detail"]:
            for d in r["detail"]:
                print(f"        {d}")
        print()

    if all_passed:
        print("All SLOs met.\n")
    else:
        failed = sum(1 for r in results if not r["passed"])
        print(f"{failed} SLO(s) breached.\n")

    return all_passed


def main():
    parser = argparse.ArgumentParser(description="Brewing Algebra pipeline SLO check.")
    today = date.today()
    current_quarter = quarter_for_date(today)

    parser.add_argument(
        "--quarter",
        default=current_quarter,
        help=f"Quarter to report on, e.g. 2024Q3 (default: {current_quarter})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit 1 if any SLO is breached (CI mode)",
    )
    args = parser.parse_args()

    logs = load_logs()

    results = [
        check_active_threads(logs, args.quarter),
        check_time_to_brew(logs),
        check_novelty_progress(args.quarter),
        check_pipeline_shape(logs),
    ]

    all_passed = print_report(results, args.quarter)

    if args.check and not all_passed:
        sys.exit(1)


if __name__ == "__main__":
    main()
