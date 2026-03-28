#!/usr/bin/env python3
"""
validate_specs.py — Validate all spec files and innovation operator files.

Usage:
  python tools/validate_specs.py                  # validate everything; print errors
  python tools/validate_specs.py --specs-only     # validate spec library only
  python tools/validate_specs.py --operators-only # validate operator files only
  python tools/validate_specs.py --fix FILE       # validate one specific file

Exit code: 0 = all valid, 1 = validation errors found.
"""

import argparse
import re
import sys
from pathlib import Path

INNOVATION_DIR = Path(__file__).resolve().parent.parent  # brewing/innovation/
REPO_ROOT = INNOVATION_DIR.parent.parent                 # uncode.it/
SPECS_DIR = REPO_ROOT / "brewing" / "specs"
OPERATORS_DIR = INNOVATION_DIR / "operators"

# Required frontmatter fields for library specs
SPEC_REQUIRED_FIELDS = {"reviewed", "level", "type", "uncode_analog"}

# Valid levels
VALID_LEVELS = {f"L{i}" for i in range(10)}

# Valid types per level
VALID_TYPES = {
    "L0": {"atom"},
    "L1": {"operation"},
    "L2": {"structure"},
    "L3": {"technique"},
    "L4": {"pattern"},
    "L5": {"family"},
    "L6": {"system"},
    "L7": {"tradition", "framework"},
    "L8": {"evolution"},
    "L9": {"philosophy"},
}

# Required body sections for library specs
SPEC_REQUIRED_SECTIONS = {
    "## Primitive",
    "## Role",
    "## Properties",
    "## Behavior",
    "## Interactions",
    "## Failure Modes",
    "## Composes Into",
}

# Required frontmatter fields for operator files
OPERATOR_REQUIRED_FIELDS = {"type", "symbol", "arity", "layer"}

# Required body sections for operator files
OPERATOR_REQUIRED_SECTIONS = {
    "## Signature",
    "## What It Does",
    "## Parameters",
    "## Limits",
    "## Composes With",
}

# Valid operator layers
VALID_OPERATOR_LAYERS = {"1", "2", "3", "4"}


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


def get_sections(text: str) -> set[str]:
    """Extract all ## section headers from a markdown file."""
    return set(re.findall(r"^(## .+)$", text, re.MULTILINE))


def validate_spec_file(path: Path) -> list[str]:
    """Validate a library spec file. Returns list of error strings."""
    errors = []
    text = path.read_text(errors="ignore")
    fm = parse_frontmatter(text)
    rel = str(path.relative_to(REPO_ROOT))

    # Required fields
    for field in SPEC_REQUIRED_FIELDS:
        if field not in fm:
            errors.append(f"{rel}: missing frontmatter field '{field}'")

    # Valid level
    level = fm.get("level", "")
    if level and level not in VALID_LEVELS:
        errors.append(f"{rel}: invalid level '{level}'; must be L0–L9")

    # Valid type for level
    spec_type = fm.get("type", "")
    if level and spec_type and level in VALID_TYPES:
        if spec_type not in VALID_TYPES[level]:
            expected = list(VALID_TYPES[level])[0]
            errors.append(f"{rel}: type '{spec_type}' invalid for {level}; expected '{expected}'")

    # uncode_analog not empty
    if "uncode_analog" in fm and not fm["uncode_analog"]:
        errors.append(f"{rel}: 'uncode_analog' is empty")

    # Required body sections
    sections = get_sections(text)
    for required in SPEC_REQUIRED_SECTIONS:
        if required not in sections:
            errors.append(f"{rel}: missing section '{required}'")

    return errors


def validate_operator_file(path: Path) -> list[str]:
    """Validate an innovation operator file. Returns list of error strings."""
    errors = []
    text = path.read_text(errors="ignore")
    fm = parse_frontmatter(text)
    rel = str(path.relative_to(REPO_ROOT))

    # Required fields
    for field in OPERATOR_REQUIRED_FIELDS:
        if field not in fm:
            errors.append(f"{rel}: missing frontmatter field '{field}'")

    # Valid layer
    layer = fm.get("layer", "")
    if str(layer) not in VALID_OPERATOR_LAYERS:
        errors.append(f"{rel}: invalid layer '{layer}'; must be 1–4")

    # arity is numeric
    arity = fm.get("arity", "")
    if arity and not str(arity).isdigit():
        errors.append(f"{rel}: 'arity' must be a number; got '{arity}'")

    # Required body sections (prefix match to allow e.g. "## Limits (of the limit operator)")
    sections = get_sections(text)
    for required in OPERATOR_REQUIRED_SECTIONS:
        if not any(s.startswith(required) for s in sections):
            errors.append(f"{rel}: missing section '{required}'")

    return errors


def check_uncode_analog_collisions(spec_files: list[Path]) -> list[str]:
    """Check that no two specs at the same level share a uncode_analog value."""
    errors = []
    # (level, uncode_analog) → first file that claimed it
    seen: dict[tuple[str, str], str] = {}

    for path in spec_files:
        text = path.read_text(errors="ignore")
        fm = parse_frontmatter(text)
        level = fm.get("level", "")
        analog = fm.get("uncode_analog", "")
        if not level or not analog:
            continue
        key = (level, analog)
        rel = str(path.relative_to(REPO_ROOT))
        if key in seen:
            errors.append(
                f"uncode_analog collision at {level}: '{analog}' claimed by both "
                f"'{seen[key]}' and '{rel}'"
            )
        else:
            seen[key] = rel

    return errors


def check_derivation_log_refs(operator_files: list[Path]) -> list[str]:
    """Check that derivation_origin IDs in spec frontmatter resolve to actual log files."""
    errors = []
    logs_dir = INNOVATION_DIR / "logs"
    existing_ids = set()

    for path in logs_dir.rglob("*.md"):
        if path.name == "TEMPLATE.md":
            continue
        text = path.read_text(errors="ignore")
        m = re.search(r"^id:\s*(.+)$", text, re.MULTILINE)
        if m:
            existing_ids.add(m.group(1).strip())

    for path in SPECS_DIR.rglob("spec.md"):
        text = path.read_text(errors="ignore")
        fm = parse_frontmatter(text)
        origin = fm.get("derivation_origin", "")
        if not origin or origin == "null":
            continue
        # May be comma-separated list of IDs
        ref_ids = [r.strip() for r in origin.split(",")]
        rel = str(path.relative_to(REPO_ROOT))
        for ref_id in ref_ids:
            if ref_id and ref_id not in existing_ids:
                errors.append(f"{rel}: derivation_origin '{ref_id}' does not resolve to a log file")

    return errors


def main():
    parser = argparse.ArgumentParser(description="Validate Brewing Algebra spec and operator files.")
    parser.add_argument("--specs-only", action="store_true")
    parser.add_argument("--operators-only", action="store_true")
    parser.add_argument("--fix", type=Path, help="Validate a single file")
    args = parser.parse_args()

    all_errors = []

    if args.fix:
        path = args.fix.resolve()
        text = path.read_text(errors="ignore")
        fm = parse_frontmatter(text)
        if fm.get("type") == "operator":
            errors = validate_operator_file(path)
        else:
            errors = validate_spec_file(path)
        all_errors.extend(errors)
    else:
        if not args.operators_only:
            spec_files = sorted(SPECS_DIR.rglob("spec.md"))
            print(f"Validating {len(spec_files)} library spec files...")
            for path in spec_files:
                all_errors.extend(validate_spec_file(path))
            all_errors.extend(check_uncode_analog_collisions(spec_files))
            all_errors.extend(check_derivation_log_refs(spec_files))

        if not args.specs_only:
            op_files = [
                p for p in OPERATORS_DIR.rglob("*.md")
                if p.name not in ("SELECTION_GUIDE.md",)
                and not p.name.startswith("_")
            ]
            print(f"Validating {len(op_files)} operator files...")
            for path in op_files:
                text = path.read_text(errors="ignore")
                fm = parse_frontmatter(text)
                if fm.get("type") == "operator":
                    all_errors.extend(validate_operator_file(path))

    if all_errors:
        print(f"\n{len(all_errors)} validation error(s) found:\n")
        for err in sorted(all_errors):
            print(f"  ✗ {err}")
        sys.exit(1)
    else:
        print("\nAll files valid.")
        sys.exit(0)


if __name__ == "__main__":
    main()
