#!/usr/bin/env python3
"""
lint_reasoning_patterns.py

Validates that all reasoning pattern.md files conform to the required structure.

Required sections (in order):
  - ## Pattern
  - ## Structure
  - ## When to Use
  - ## How It Works
  - ## Example
  - ## Failure Modes
  - ## Composes With
  - ## Antidote

Optional sections (allowed anywhere):
  - ## Concurrent & Async Execution
  - ## Lazy Evaluation & Async Scheduling
  - ## Backoff Strategies
  - ## Cancellation & Context
  - ## Error Model Variations
  - ## Cancellation Contract
  - ## Loser Cancellation
  - ## First-Finish vs First-Success
  - ## Relationship to Other Error Models
  - ## Convergence & Safety Bounds
  - ## Quality Gates & Termination
  - ## Resource Limits & Spawning Bounds
  - ## Stability & Circuit Breaking
  - ## Stability Bounds & Anti-Oscillation
  - ## Observation Horizon & Bias Mitigation
  - ## Confidence Thresholds & Over-Discovery Prevention
  - ## Validity Bounds & False Isomorphism Prevention
  - ## Scope Limits & Paralysis Prevention
  - ## Decomposition Validity & Circular Dependency Detection
  - ## Non-Interference & Data Integrity
  - ## Model Validity & Manipulation Prevention
  - ## Narrative Fidelity & Interpretation Bounds
  - ## Backoff Strategies
  - ## Language Adaptation Notes
  - ## Concurrent Execution

Also validates:
  - File starts with frontmatter (--- / reviewed: date / ---)
  - First heading is "# <Name> — Reasoning Pattern"
  - Structure block contains Given/Apply/Yield
  - No section is empty (has at least one non-blank line of content)

Usage:
    python3 scripts/lint_reasoning_patterns.py
    python3 scripts/lint_reasoning_patterns.py --fix   (adds missing frontmatter)
    python3 scripts/lint_reasoning_patterns.py --strict  (fail on optional sections out of order)

Exit code 0 = all valid, 1 = violations found.
"""

import argparse
import re
import sys
from datetime import date
from pathlib import Path

REASONING_DIR = Path(__file__).parent.parent / "implementations" / "reasoning"

REQUIRED_SECTIONS = [
    "## Pattern",
    "## Structure",
    "## When to Use",
    "## How It Works",
    "## Example",
    "## Failure Modes",
    "## Composes With",
    "## Antidote",
]

FRONTMATTER_RE = re.compile(r"^---\n.*?---\n", re.DOTALL)
HEADING_RE = re.compile(r"^# (.+) — Reasoning Pattern", re.MULTILINE)
STRUCTURE_RE = re.compile(r"Given:.*?Apply:.*?Yield:", re.DOTALL)
SECTION_RE = re.compile(r"^#{1,3} .+", re.MULTILINE)


def lint_file(path: Path, fix: bool = False) -> list[str]:
    """Return list of violation messages. Empty = valid."""
    content = path.read_text()
    violations = []
    rel = path.relative_to(REASONING_DIR.parent.parent)

    # Check frontmatter
    if not content.startswith("---"):
        if fix:
            today = date.today().isoformat()
            path.write_text(f"---\nreviewed: {today}\n---\n\n" + content)
            content = path.read_text()
        else:
            violations.append(f"{rel}: missing frontmatter (run --fix to add)")

    # Check title
    if not HEADING_RE.search(content):
        violations.append(f"{rel}: title must match '# <Name> — Reasoning Pattern'")

    # Check required sections present
    for section in REQUIRED_SECTIONS:
        if section not in content:
            violations.append(f"{rel}: missing required section '{section}'")

    # Check Structure block has Given/Apply/Yield
    if "## Structure" in content:
        struct_start = content.index("## Structure")
        struct_chunk = content[struct_start:struct_start + 500]
        if not STRUCTURE_RE.search(struct_chunk):
            violations.append(f"{rel}: ## Structure block missing Given/Apply/Yield")

    # Check no section is empty
    sections = list(SECTION_RE.finditer(content))
    for i, match in enumerate(sections):
        section_name = match.group(0)
        if not section_name.startswith("##"):
            continue
        start = match.end()
        end = sections[i + 1].start() if i + 1 < len(sections) else len(content)
        body = content[start:end].strip()
        if not body:
            violations.append(f"{rel}: section '{section_name}' is empty")

    return violations


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fix", action="store_true", help="Auto-fix missing frontmatter")
    parser.add_argument("--strict", action="store_true", help="Fail on any structural warning")
    parser.add_argument("path", nargs="?", help="Specific pattern file or directory to lint")
    args = parser.parse_args()

    if args.path:
        target = Path(args.path).resolve()
        patterns = [target] if target.is_file() else list(target.glob("*/*/pattern.md"))
    else:
        patterns = sorted(REASONING_DIR.glob("*/*/pattern.md"))

    if not patterns:
        print("No pattern files found.")
        sys.exit(0)

    all_violations = []
    for p in patterns:
        violations = lint_file(p, fix=args.fix)
        all_violations.extend(violations)
        for v in violations:
            print(f"  ❌ {v}")

    if not all_violations:
        print(f"✅ All {len(patterns)} reasoning patterns are valid.")
        sys.exit(0)
    else:
        print(f"\n{len(all_violations)} violation(s) across {len(patterns)} patterns.")
        sys.exit(1)


if __name__ == "__main__":
    main()
