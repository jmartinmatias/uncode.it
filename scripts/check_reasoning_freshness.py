#!/usr/bin/env python3
"""
check_reasoning_freshness.py

Checks whether reasoning pattern files have a 'reviewed' frontmatter date
and reports patterns that have never been reviewed or were reviewed before
a given cutoff date.

Usage:
    python3 scripts/check_reasoning_freshness.py
    python3 scripts/check_reasoning_freshness.py --before 2025-01-01
    python3 scripts/check_reasoning_freshness.py --missing-only
"""

import argparse
import re
import sys
from datetime import date, datetime
from pathlib import Path


REASONING_DIR = Path(__file__).parent.parent / "implementations" / "reasoning"
FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---", re.DOTALL)
REVIEWED_RE = re.compile(r"^reviewed:\s*(\d{4}-\d{2}-\d{2})", re.MULTILINE)


def parse_reviewed_date(content: str) -> date | None:
    fm_match = FRONTMATTER_RE.match(content)
    if not fm_match:
        return None
    reviewed_match = REVIEWED_RE.search(fm_match.group(1))
    if not reviewed_match:
        return None
    return datetime.strptime(reviewed_match.group(1), "%Y-%m-%d").date()


def check_patterns(before: date | None, missing_only: bool) -> int:
    patterns = sorted(REASONING_DIR.glob("*/*/pattern.md"))
    if not patterns:
        print("No pattern files found.")
        return 1

    stale = []
    missing = []

    for path in patterns:
        content = path.read_text()
        reviewed = parse_reviewed_date(content)
        rel = path.relative_to(REASONING_DIR.parent.parent)

        if reviewed is None:
            missing.append(str(rel))
        elif before and reviewed < before:
            stale.append((str(rel), reviewed.isoformat()))

    exit_code = 0

    if missing:
        print(f"\n{'Missing reviewed date'} ({len(missing)} patterns):")
        for p in missing:
            print(f"  - {p}")
        exit_code = 1

    if not missing_only and stale:
        cutoff_str = before.isoformat() if before else "?"
        print(f"\nReviewed before {cutoff_str} ({len(stale)} patterns):")
        for p, d in stale:
            print(f"  - {p}  (last reviewed: {d})")
        exit_code = 1

    if not missing and not stale:
        print("All reasoning patterns are up to date.")

    return exit_code


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--before",
        metavar="DATE",
        help="Flag patterns reviewed before this date (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--missing-only",
        action="store_true",
        help="Only report patterns with no reviewed date",
    )
    args = parser.parse_args()

    before = None
    if args.before:
        try:
            before = datetime.strptime(args.before, "%Y-%m-%d").date()
        except ValueError:
            print(f"Invalid date format: {args.before}. Use YYYY-MM-DD.")
            sys.exit(1)

    sys.exit(check_patterns(before=before, missing_only=args.missing_only))


if __name__ == "__main__":
    main()
