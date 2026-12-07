#!/usr/bin/env python3
"""
uncode.it Planner Agent
-----------------------
Generates SPEC.md and SCENARIOS.md for new primitives.

Uses Claude API to produce specs that match existing format, respecting
the inheritance chain and composition constraints of the dark factory.

Usage:
  python3 planner.py generate --level 2 --primitive stream
  python3 planner.py validate --level 1 --primitive map
  python3 planner.py list --level 0
"""

import argparse
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

# ── Constants ────────────────────────────────────────────────────────────────

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
SPECS_DIR = REPO / "specs"
MAX_LEVEL = 8

LEVELS = {
    0: ["identity", "constant", "compose", "apply", "partial", "flip", "tap",
        "memoize", "curry", "noop", "not", "and", "or", "equals", "compare",
        "clone", "is-type", "pair", "nothing", "valid-text"],
    1: ["if-then", "pipe", "guard", "select", "loop", "retry", "timeout",
        "filter", "map", "reduce", "merge", "split", "tap", "fallback",
        "race", "join", "memo", "debounce", "throttle", "defer", "try-catch"],
    2: ["option", "result", "list", "iterator", "validator", "transformer",
        "matcher", "fetcher", "stream", "emitter", "circuit-breaker",
        "scheduler", "pool", "lens", "batch"],
    3: ["api-client", "cache", "middleware", "monitor", "pipeline", "queue",
        "router", "state-machine", "store", "worker"],
    4: ["api-gateway", "auth-system", "bug-detector", "data-pipeline",
        "event-bus", "notification-system", "task-engine"],
    5: ["web-service", "cli-tool", "agent"],
    6: ["factory", "council", "evolver"],
    7: ["federation", "registry", "genesis"],
    8: ["observer", "discoverer", "governor"],
    9: ["synthesizer", "philosopher", "transcender"],
    10: ["mirror", "empathy", "narrative"],
}

LEVEL_NAMES = {
    0: "Amino Acids (pure primitives)",
    1: "Molecules (combine 2-3 amino acids)",
    2: "Proteins (combine 2-3 molecules)",
    3: "Cells (combine 2-3 proteins)",
    4: "Organs (combine cells into systems)",
    5: "Organisms (full applications)",
    6: "Ecosystems (self-managing systems)",
    7: "Universes (federated meta-systems)",
}

# ── Logging ──────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("planner")

# ── API Setup ────────────────────────────────────────────────────────────────

def _find_api_key() -> str:
    """Locate ANTHROPIC_API_KEY from env or known config files."""
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if key:
        return key
    search_paths = [
        Path.home() / ".config" / "anthropic" / "api_key",
        Path.home() / "Projects" / "claude-navigator" / ".env.local",
    ]
    for fp in search_paths:
        if fp.exists():
            for line in fp.read_text().splitlines():
                if "ANTHROPIC_API_KEY" in line:
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if key:
                        return key
    return ""


def _init_client():
    """Initialize Anthropic client, installing SDK if needed."""
    api_key = _find_api_key()
    if not api_key:
        log.error("ANTHROPIC_API_KEY not found in env or config files")
        sys.exit(1)

    try:
        import anthropic
    except ImportError:
        log.info("Installing anthropic SDK...")
        subprocess.check_call(
            [sys.executable, "-m", "pip", "install", "anthropic", "-q"]
        )
        import anthropic

    return anthropic.Anthropic(api_key=api_key)


# Lazy init — only created when generation is needed
_client = None


def get_client():
    global _client
    if _client is None:
        _client = _init_client()
    return _client


def call_api(prompt: str, max_tokens: int = 4096) -> str:
    """Call Claude API with retry."""
    client = get_client()
    for attempt in range(3):
        try:
            msg = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=max_tokens,
                messages=[{"role": "user", "content": prompt}],
            )
            return msg.content[0].text
        except Exception as e:
            if attempt < 2:
                wait = 2 ** (attempt + 1)
                log.warning("API call failed (%s), retrying in %ds...", e, wait)
                time.sleep(wait)
            else:
                raise


# ── File Helpers ─────────────────────────────────────────────────────────────

def read_file(path: Path) -> str:
    """Read file contents, return empty string if missing."""
    if path.exists():
        return path.read_text()
    return ""


def read_constraints(level: int) -> str:
    """Read CONSTRAINTS.md for a level."""
    return read_file(SPECS_DIR / f"level-{level}" / "CONSTRAINTS.md")


def read_architecture() -> str:
    """Read ARCHITECTURE.md."""
    return read_file(REPO / "ARCHITECTURE.md")


def read_level2_architecture() -> str:
    """Read LEVEL2_ARCHITECTURE.md if it exists."""
    return read_file(REPO / "LEVEL2_ARCHITECTURE.md")


def collect_locked_specs(up_to_level: int) -> list[dict]:
    """Collect all specs from levels below the given level (locked primitives)."""
    specs = []
    for lvl in range(up_to_level):
        level_dir = SPECS_DIR / f"level-{lvl}"
        if not level_dir.exists():
            continue
        for prim_dir in sorted(level_dir.iterdir()):
            if not prim_dir.is_dir():
                continue
            spec_path = prim_dir / "SPEC.md"
            if spec_path.exists():
                content = spec_path.read_text()
                specs.append({
                    "level": lvl,
                    "primitive": prim_dir.name,
                    "spec": content,
                })
    return specs


def collect_same_level_specs(level: int, exclude: str = "") -> list[dict]:
    """Collect specs at the same level for consistency reference."""
    specs = []
    level_dir = SPECS_DIR / f"level-{level}"
    if not level_dir.exists():
        return specs
    for prim_dir in sorted(level_dir.iterdir()):
        if not prim_dir.is_dir() or prim_dir.name == exclude:
            continue
        spec_path = prim_dir / "SPEC.md"
        if spec_path.exists():
            specs.append({
                "primitive": prim_dir.name,
                "spec": spec_path.read_text(),
            })
    return specs


def get_spec_status(level: int, primitive: str) -> dict:
    """Check spec and scenario status for a primitive."""
    prim_dir = SPECS_DIR / f"level-{level}" / primitive
    has_spec = (prim_dir / "SPEC.md").exists()
    has_scenarios = (prim_dir / "SCENARIOS.md").exists()
    spec_size = (prim_dir / "SPEC.md").stat().st_size if has_spec else 0
    scenarios_size = (prim_dir / "SCENARIOS.md").stat().st_size if has_scenarios else 0
    return {
        "primitive": primitive,
        "level": level,
        "has_spec": has_spec,
        "has_scenarios": has_scenarios,
        "spec_bytes": spec_size,
        "scenarios_bytes": scenarios_size,
        "complete": has_spec and has_scenarios,
    }


# ── Prompt Construction ─────────────────────────────────────────────────────

def _summarize_locked_specs(specs: list[dict], max_chars: int = 6000) -> str:
    """Build a summary of locked lower-level specs for context."""
    if not specs:
        return "(no lower-level primitives)"

    lines = []
    total = 0
    for s in specs:
        # Extract just the interface/purpose section for brevity
        entry = f"### Level {s['level']}: {s['primitive']}\n"
        content = s["spec"]
        # Truncate each spec to keep total under budget
        budget = max(400, max_chars // len(specs))
        if len(content) > budget:
            content = content[:budget] + "\n...(truncated)"
        entry += content + "\n"
        if total + len(entry) > max_chars:
            lines.append(f"\n... and {len(specs) - len(lines)} more primitives")
            break
        lines.append(entry)
        total += len(entry)
    return "\n".join(lines)


def _format_example_specs(specs: list[dict], max_examples: int = 3) -> str:
    """Format a few same-level specs as style examples."""
    if not specs:
        return "(no existing specs at this level)"
    examples = specs[:max_examples]
    parts = []
    for s in examples:
        parts.append(f"--- Example: {s['primitive']} ---\n{s['spec']}\n")
    return "\n".join(parts)


SPEC_PROMPT = """You are the Planner Agent for the uncode.it dark factory.

Your task: Generate a SPEC.md for the primitive `{primitive}` at Level {level} ({level_name}).

## Factory Architecture
{architecture}

## Constraints for Level {level}
{constraints}

## Available Lower-Level Primitives (locked, composable)
{locked_specs}

## Existing Specs at Level {level} (match this style exactly)
{example_specs}

## Instructions

Generate a SPEC.md for `{primitive}` that:

1. **Follows the exact format** of the example specs above. Match headings, structure, style.
2. **Defines the interface** in pseudocode (language-agnostic).
3. **Describes behavior** precisely — what it does, edge cases, error handling.
4. **Shows composition** — how it builds from lower-level primitives (Level {lower_levels}).
5. **Includes implementation notes** for TypeScript, Python, Rust, Go.
6. **Lists holdout scenario categories** (not full scenarios — those go in SCENARIOS.md).

The spec MUST:
- Be language-agnostic (pseudocode for interfaces)
- Reference only locked lower-level primitives for composition
- Be specific enough that a builder agent can implement it without ambiguity
- Cover edge cases and error conditions
- Follow the existing naming and formatting conventions exactly

Output ONLY the SPEC.md content. No preamble, no markdown fences wrapping the whole thing."""


SCENARIOS_PROMPT = """You are the Planner Agent for the uncode.it dark factory.

Your task: Generate SCENARIOS.md (holdout test scenarios) for the primitive `{primitive}` at Level {level}.

## The Spec
{spec}

## Constraints
{constraints}

## Example Scenarios from Other Primitives (match this format exactly)
{example_scenarios}

## Instructions

Generate SCENARIOS.md that:

1. **Follows the exact format** of the examples — numbered S1, S2, etc. with descriptive titles.
2. **Starts with** the header: `# SCENARIOS: {primitive}` then `# HOLDOUT`
3. **Covers**:
   - Happy path (basic usage)
   - Type variations (different input types)
   - Empty/null/edge inputs
   - Error conditions
   - Composition with other primitives (pipe, map, etc.)
   - Immutability verification
   - Chaining operations
   - Performance edge cases (large inputs)
4. **Each scenario** is a single concrete assertion in pseudocode.
5. **12-18 scenarios** is the sweet spot. Cover breadth, not depth.

CRITICAL: These scenarios are the HOLDOUT set. The builder agent NEVER sees them.
They must be specific enough to catch real bugs but not so implementation-specific
that they constrain the builder's approach.

Output ONLY the SCENARIOS.md content. No preamble, no fences."""


VALIDATE_PROMPT = """You are the Planner Agent for the uncode.it dark factory.

Your task: Validate this SPEC.md for the primitive `{primitive}` at Level {level}.

## The Spec
{spec}

## Constraints for Level {level}
{constraints}

## Architecture
{architecture}

## Available Lower-Level Primitives
{locked_specs}

## Validation Criteria

Check the spec against these criteria and score each 1-5:

1. **Completeness** — Does it define all operations, edge cases, error handling?
2. **Clarity** — Could a builder agent implement this without ambiguity?
3. **Composability** — Does it properly reference and build from lower-level primitives?
4. **Format** — Does it match the standard SPEC.md format?
5. **Testability** — Can holdout scenarios be written from this spec?

Format your response as:

SCORES:
- Completeness: X/5
- Clarity: X/5
- Composability: X/5
- Format: X/5
- Testability: X/5
- Overall: X/5

ISSUES:
- [issue description] — [suggested fix]

VERDICT: PASS (all >= 4) or NEEDS_REVISION"""


# ── Commands ─────────────────────────────────────────────────────────────────

def cmd_generate(args):
    """Generate SPEC.md and SCENARIOS.md for a primitive."""
    level = args.level
    primitive = args.primitive

    if level < 0 or level > MAX_LEVEL:
        log.error("Level must be 0-%d", MAX_LEVEL)
        sys.exit(1)

    prim_dir = SPECS_DIR / f"level-{level}" / primitive
    spec_path = prim_dir / "SPEC.md"
    scenarios_path = prim_dir / "SCENARIOS.md"

    # Check for existing files
    if spec_path.exists() and not args.force:
        log.error(
            "SPEC.md already exists at %s. Use --force to overwrite.", spec_path
        )
        sys.exit(1)

    # Gather context
    log.info("Gathering context for %s (Level %d)...", primitive, level)
    architecture = read_architecture()
    constraints = read_constraints(level)
    if not constraints:
        # Fall back to L0 constraints if none for this level
        constraints = read_constraints(0)
        log.info("No constraints for L%d, using L0 constraints", level)

    locked_specs = collect_locked_specs(level)
    same_level_specs = collect_same_level_specs(level, exclude=primitive)

    lower_levels = ", ".join(f"L{i}" for i in range(level)) if level > 0 else "none"

    # Generate SPEC.md
    log.info("Generating SPEC.md for %s...", primitive)
    spec_prompt = SPEC_PROMPT.format(
        primitive=primitive,
        level=level,
        level_name=LEVEL_NAMES.get(level, f"Level {level}"),
        architecture=architecture[:3000],
        constraints=constraints,
        locked_specs=_summarize_locked_specs(locked_specs),
        example_specs=_format_example_specs(same_level_specs),
        lower_levels=lower_levels,
    )
    spec_content = call_api(spec_prompt, max_tokens=4096)

    # Write SPEC.md
    prim_dir.mkdir(parents=True, exist_ok=True)
    spec_path.write_text(spec_content)
    log.info("Wrote %s (%d bytes)", spec_path, len(spec_content))

    # Gather example scenarios for format reference
    example_scenarios = _collect_example_scenarios(level)

    # Generate SCENARIOS.md
    log.info("Generating SCENARIOS.md for %s...", primitive)
    scenarios_prompt = SCENARIOS_PROMPT.format(
        primitive=primitive,
        level=level,
        spec=spec_content,
        constraints=constraints,
        example_scenarios=example_scenarios,
    )
    scenarios_content = call_api(scenarios_prompt, max_tokens=3000)

    scenarios_path.write_text(scenarios_content)
    log.info("Wrote %s (%d bytes)", scenarios_path, len(scenarios_content))

    log.info("Generation complete for %s at Level %d", primitive, level)
    print("\nGenerated:")
    print(f"  SPEC.md      -> {spec_path}")
    print(f"  SCENARIOS.md -> {scenarios_path}")


def _collect_example_scenarios(level: int, max_examples: int = 2) -> str:
    """Find example SCENARIOS.md files for format reference."""
    parts = []
    # Look at same level first, then lower levels
    for lvl in [level] + list(range(level)):
        level_dir = SPECS_DIR / f"level-{lvl}"
        if not level_dir.exists():
            continue
        for prim_dir in sorted(level_dir.iterdir()):
            if not prim_dir.is_dir():
                continue
            scenarios_path = prim_dir / "SCENARIOS.md"
            if scenarios_path.exists():
                content = scenarios_path.read_text()
                parts.append(
                    f"--- Example ({prim_dir.name}, L{lvl}) ---\n{content}\n"
                )
                if len(parts) >= max_examples:
                    return "\n".join(parts)
    if not parts:
        return "(no example scenarios found)"
    return "\n".join(parts)


def cmd_validate(args):
    """Validate an existing spec."""
    level = args.level
    primitive = args.primitive

    spec_path = SPECS_DIR / f"level-{level}" / primitive / "SPEC.md"
    if not spec_path.exists():
        log.error("No SPEC.md found at %s", spec_path)
        sys.exit(1)

    spec_content = spec_path.read_text()
    architecture = read_architecture()
    constraints = read_constraints(level) or read_constraints(0)
    locked_specs = collect_locked_specs(level)

    log.info("Validating %s (Level %d)...", primitive, level)
    prompt = VALIDATE_PROMPT.format(
        primitive=primitive,
        level=level,
        spec=spec_content,
        constraints=constraints,
        architecture=architecture[:2000],
        locked_specs=_summarize_locked_specs(locked_specs, max_chars=3000),
    )
    result = call_api(prompt, max_tokens=2000)
    print(f"\n{'=' * 60}")
    print(f"Validation: {primitive} (Level {level})")
    print(f"{'=' * 60}")
    print(result)


def cmd_list(args):
    """List all primitives at a level with their spec status."""
    level = args.level
    primitives = LEVELS.get(level, [])

    if not primitives:
        log.info("No known primitives for Level %d", level)
        return

    level_dir = SPECS_DIR / f"level-{level}"
    # Also check for primitives that exist on disk but aren't in LEVELS
    disk_prims = set()
    if level_dir.exists():
        for p in level_dir.iterdir():
            if p.is_dir() and p.name != "__pycache__":
                disk_prims.add(p.name)

    all_prims = sorted(set(primitives) | disk_prims)

    print(f"\nLevel {level}: {LEVEL_NAMES.get(level, 'Unknown')}")
    print(f"{'=' * 70}")
    print(f"{'Primitive':<22} {'SPEC.md':<12} {'SCENARIOS.md':<14} {'Status'}")
    print(f"{'-' * 22} {'-' * 12} {'-' * 14} {'-' * 20}")

    complete = 0
    partial = 0
    missing = 0

    for prim in all_prims:
        status = get_spec_status(level, prim)
        spec_col = f"{status['spec_bytes']:>6}b" if status["has_spec"] else "missing"
        scen_col = (
            f"{status['scenarios_bytes']:>6}b"
            if status["has_scenarios"]
            else "missing"
        )
        if status["complete"]:
            flag = "READY"
            complete += 1
        elif status["has_spec"] or status["has_scenarios"]:
            flag = "PARTIAL"
            partial += 1
        else:
            flag = "NEEDS SPEC"
            missing += 1

        in_registry = "*" if prim in primitives else " "
        print(f"{in_registry} {prim:<20} {spec_col:<12} {scen_col:<14} {flag}")

    print(f"\nSummary: {complete} ready, {partial} partial, {missing} need specs")
    print(f"Total: {len(all_prims)} primitives at Level {level}")


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="uncode.it Planner Agent — generate and validate specs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python3 planner.py generate --level 2 --primitive stream
  python3 planner.py generate --level 4 --primitive api-gateway --force
  python3 planner.py validate --level 1 --primitive map
  python3 planner.py list --level 0
        """,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # generate
    gen_parser = subparsers.add_parser(
        "generate", help="Generate SPEC.md and SCENARIOS.md for a primitive"
    )
    gen_parser.add_argument(
        "--level", "-l", type=int, required=True, help="Level number (0-7)"
    )
    gen_parser.add_argument(
        "--primitive", "-p", type=str, required=True, help="Primitive name (e.g. stream)"
    )
    gen_parser.add_argument(
        "--force", "-f", action="store_true", help="Overwrite existing spec files"
    )

    # validate
    val_parser = subparsers.add_parser(
        "validate", help="Validate an existing SPEC.md"
    )
    val_parser.add_argument(
        "--level", "-l", type=int, required=True, help="Level number (0-7)"
    )
    val_parser.add_argument(
        "--primitive", "-p", type=str, required=True, help="Primitive name"
    )

    # list
    list_parser = subparsers.add_parser(
        "list", help="List primitives at a level with spec status"
    )
    list_parser.add_argument(
        "--level", "-l", type=int, required=True, help="Level number (0-7)"
    )

    args = parser.parse_args()

    if args.command == "generate":
        cmd_generate(args)
    elif args.command == "validate":
        cmd_validate(args)
    elif args.command == "list":
        cmd_list(args)


if __name__ == "__main__":
    main()
