#!/usr/bin/env python3
"""
rebuild_novelty_map.py — Derive explored/partial status from derivation logs and
emit a coverage report. Updates the Explored cells in NOVELTY_MAP.md automatically.

Usage:
  python tools/rebuild_novelty_map.py             # update NOVELTY_MAP.md in place
  python tools/rebuild_novelty_map.py --report    # print coverage report only; no file write
  python tools/rebuild_novelty_map.py --check     # exit 1 if map is out of date (CI mode)
"""

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

INNOVATION_DIR = Path(__file__).resolve().parent.parent  # brewing/innovation/
REPO_ROOT = INNOVATION_DIR.parent.parent                 # uncode.it/
LOGS_DIR = INNOVATION_DIR / "logs"
NOVELTY_MAP_PATH = INNOVATION_DIR / "NOVELTY_MAP.md"

# Status hierarchy: higher index = more explored
STATUS_RANK = {"hypothesis": 1, "brewed": 2, "assessed": 3, "confirmed": 4, "closed": 5}
EXPLORED_STATUSES = {"assessed", "confirmed", "closed"}
PARTIAL_STATUSES = {"hypothesis", "brewed"}


def parse_frontmatter(text: str) -> dict:
    """Parse YAML-style frontmatter from a markdown file."""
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
    """Load all derivation log frontmatter from logs/ directory."""
    logs = []
    for path in sorted(LOGS_DIR.rglob("*.md")):
        if path.name == "TEMPLATE.md" or "examples" in path.parts:
            continue
        text = path.read_text(errors="ignore")
        fm = parse_frontmatter(text)
        if "id" not in fm:
            continue
        fm["_path"] = str(path.relative_to(REPO_ROOT))
        logs.append(fm)
    return logs


def build_coverage(logs: list[dict]) -> dict[tuple[str, str], list[dict]]:
    """
    Build a coverage map: (operator, base_spec) → list of log entries.
    Operators may be compositions ("fix ∘ substitute"); split on ∘ and spaces.
    Base specs may be comma-separated ("ale/L5, dry-hopping/L3").
    """
    coverage: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for log in logs:
        raw_operators = log.get("operator", "")
        raw_specs = log.get("base_spec", "")

        # Parse operators: split on ∘ or whitespace
        operators = [
            o.strip()
            for o in re.split(r"[∘\s]+", raw_operators)
            if o.strip() and o.strip() not in ("∘",)
        ]

        # Parse base specs: split on comma
        specs = [s.strip() for s in raw_specs.split(",") if s.strip()]

        for op in operators:
            for spec in specs:
                # Normalise spec slug: strip the /L* level suffix for the map key
                spec_slug = re.sub(r"/L\d+$", "", spec).strip()
                coverage[(op.lower(), spec_slug)].append(log)

    return coverage


def cell_status(entries: list[dict]) -> tuple[str, str]:
    """
    Given log entries for a (operator, spec) cell, return (status_label, log_ids).
    """
    if not entries:
        return "open", ""

    best_rank = 0
    log_ids = []
    for e in entries:
        status = e.get("status", "hypothesis")
        rank = STATUS_RANK.get(status, 0)
        if rank > best_rank:
            best_rank = rank
        log_ids.append(e["id"])

    ids_str = ", ".join(sorted(set(log_ids)))
    if best_rank >= STATUS_RANK["assessed"]:
        return f"explored", ids_str
    else:
        return "partial", ids_str


def update_novelty_map(coverage: dict) -> tuple[str, bool]:
    """
    Read NOVELTY_MAP.md and replace 'open' / 'partial' / 'explored(...)' cells
    with the derived status from coverage.

    Returns (updated_content, changed: bool).
    """
    text = NOVELTY_MAP_PATH.read_text()
    original = text

    # Pattern: a table cell containing open, partial, or explored(...)
    # We match cells in table rows and update them where coverage data exists.
    # Approach: find table rows, locate column headers, update cells.
    # For simplicity: replace cells of the form `| open |` or `| partial |` or
    # `| explored(...) |` based on row/column context parsed from the table.

    lines = text.splitlines(keepends=True)
    result_lines = []
    current_headers: list[str] = []
    in_table = False

    i = 0
    while i < len(lines):
        line = lines[i]

        # Detect table header row (starts with | and contains | sub | or | open |)
        if re.match(r"^\|.*\|.*\|", line):
            if not in_table:
                in_table = True
                # Parse header
                current_headers = [h.strip() for h in line.strip().strip("|").split("|")]
            result_lines.append(line)
            i += 1
            continue

        if in_table and re.match(r"^\|[-| ]+\|", line):
            # Separator row
            result_lines.append(line)
            i += 1
            continue

        if in_table and re.match(r"^\|", line):
            # Data row — update cells
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and current_headers:
                row_spec = cells[0]  # first cell is the spec name
                spec_slug = re.sub(r"\*+", "", row_spec).strip()

                new_cells = [cells[0]]  # preserve spec name cell
                for col_idx in range(1, len(cells)):
                    if col_idx < len(current_headers):
                        operator = current_headers[col_idx].strip().strip("`")
                        cell_val = cells[col_idx]

                        # Only update cells that are open, partial, or explored
                        if re.match(r"^(open|partial|explored)", cell_val):
                            key = (operator.lower(), spec_slug.lower())
                            entries = coverage.get(key, [])
                            if entries:
                                status_label, log_ids = cell_status(entries)
                                if status_label == "explored":
                                    new_val = f"[explored]({log_ids})" if log_ids else "explored"
                                else:
                                    new_val = "partial"
                                new_cells.append(new_val)
                            else:
                                new_cells.append(cell_val)
                        else:
                            new_cells.append(cell_val)
                    else:
                        new_cells.append(cells[col_idx])

                # Reconstruct line preserving width roughly
                new_line = "| " + " | ".join(new_cells) + " |\n"
                result_lines.append(new_line)
            else:
                result_lines.append(line)
            i += 1
            continue

        # Non-table line
        in_table = False
        current_headers = []
        result_lines.append(line)
        i += 1

    updated = "".join(result_lines)
    return updated, updated != original


def print_report(coverage: dict, logs: list[dict]) -> None:
    print(f"\n{'='*60}")
    print("NOVELTY MAP COVERAGE REPORT")
    print(f"{'='*60}")
    print(f"Total derivation logs parsed: {len(logs)}")

    explored = [(k, v) for k, v in coverage.items() if any(
        STATUS_RANK.get(e.get("status", ""), 0) >= STATUS_RANK["assessed"] for e in v
    )]
    partial = [(k, v) for k, v in coverage.items() if k not in dict(explored)]

    print(f"Explored cells: {len(explored)}")
    print(f"Partial cells: {len(partial)}")

    if explored:
        print("\nEXPLORED:")
        for (op, spec), entries in sorted(explored):
            ids = ", ".join(e["id"] for e in entries)
            print(f"  {op:20s} × {spec:30s}  [{ids}]")

    if partial:
        print("\nPARTIAL (in progress):")
        for (op, spec), entries in sorted(partial):
            ids = ", ".join(e["id"] for e in entries)
            print(f"  {op:20s} × {spec:30s}  [{ids}]")

    print()


def main():
    parser = argparse.ArgumentParser(description="Rebuild the Novelty Map from derivation logs.")
    parser.add_argument("--report", action="store_true", help="Print report only; do not write file")
    parser.add_argument("--check", action="store_true", help="Exit 1 if map would change (CI mode)")
    args = parser.parse_args()

    logs = load_logs()
    coverage = build_coverage(logs)

    if args.report or args.check:
        print_report(coverage, logs)

    updated_content, changed = update_novelty_map(coverage)

    if args.check:
        if changed:
            print("NOVELTY_MAP.md is out of date. Run: python tools/rebuild_novelty_map.py")
            sys.exit(1)
        else:
            print("NOVELTY_MAP.md is up to date.")
        return

    if args.report:
        return

    if changed:
        NOVELTY_MAP_PATH.write_text(updated_content)
        print(f"Updated: {NOVELTY_MAP_PATH.relative_to(REPO_ROOT)}")
    else:
        print("NOVELTY_MAP.md already up to date.")


if __name__ == "__main__":
    main()
