#!/usr/bin/env python3
"""
uncode.it Dark Factory — Escalation System

Detects failures across the factory and escalates via GitHub issues and local logs.

Usage:
    python3 escalation.py check      — scan for issues, report but don't create issues
    python3 escalation.py escalate   — scan and create GitHub issues for new failures
    python3 escalation.py status     — show all open escalations
"""

import json
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# ── Configuration ────────────────────────────────────────────────────────────

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
SCORES_PATH = REPO / "council-scores" / "scores.json"
FACTORY_STATE_PATH = REPO / "factory_state.json"
ESCALATION_LOG = Path(__file__).parent / "escalation.log"

PASS_THRESHOLD = 4.5
MAX_ROUNDS = 3
STUCK_HOURS = 1.0
BLOCKED_RATIO = 0.50

LABELS_BASE = "factory-escalation"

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
LANGUAGES = {"typescript": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "python": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "go": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10], "reasoning": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]}
DIMS = ["correctness", "performance", "security", "elegance", "composability"]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("escalation")


# ── Data Loading ─────────────────────────────────────────────────────────────

def load_json(path: Path) -> dict:
    """Load a JSON file, returning empty dict on failure."""
    if not path.exists():
        log.warning("File not found: %s", path)
        return {}
    try:
        return json.loads(path.read_text())
    except (json.JSONDecodeError, OSError) as e:
        log.error("Failed to parse %s: %s", path, e)
        return {}


def load_scores() -> dict:
    """Load council-scores/scores.json results."""
    data = load_json(SCORES_PATH)
    return data.get("results", {})


def load_factory_state() -> dict:
    """Load factory_state.json if it exists."""
    return load_json(FACTORY_STATE_PATH)


# ── Failure Detection ────────────────────────────────────────────────────────

class Escalation:
    """A detected issue that may need escalation."""

    __slots__ = ("primitive", "lang", "level", "reason", "details", "severity")

    def __init__(self, primitive: str, lang: str, level: int, reason: str,
                 details: str = "", severity: str = "high"):
        self.primitive = primitive
        self.lang = lang
        self.level = level
        self.reason = reason
        self.details = details
        self.severity = severity

    @property
    def key(self) -> str:
        return f"{self.lang}/L{self.level}/{self.primitive}"

    def __repr__(self) -> str:
        return f"Escalation({self.key}: {self.reason})"


def detect_score_failures(scores: dict) -> list:
    """Find primitives that failed all retry rounds or have null scores."""
    escalations = []

    for key, result in scores.items():
        if result is None:
            continue

        parts = key.split("/")
        if len(parts) != 3:
            continue
        lang = parts[0]
        level_str = parts[1].lstrip("L")
        primitive = parts[2]

        try:
            level = int(level_str)
        except ValueError:
            continue

        verdict = result.get("verdict", "")
        rounds = result.get("rounds", 0)
        final = result.get("final", {})
        avg = result.get("avg")

        # Check: failed all 3 retry rounds
        if verdict == "FAIL" and rounds >= MAX_ROUNDS:
            dim_details = _format_dim_scores(final)
            escalations.append(Escalation(
                primitive, lang, level,
                reason=f"Failed all {MAX_ROUNDS} retry rounds (avg {avg})",
                details=f"Final scores:\n{dim_details}",
                severity="critical",
            ))

        # Check: null/missing scores (API errors)
        null_dims = [d for d in DIMS if final.get(d) is None]
        if null_dims:
            escalations.append(Escalation(
                primitive, lang, level,
                reason=f"Null scores in {len(null_dims)} dimensions: {', '.join(null_dims)}",
                details=f"API errors prevented evaluation of: {', '.join(null_dims)}",
                severity="high",
            ))

        # Check: verdict FAIL even if < MAX_ROUNDS (still a failure)
        if verdict == "FAIL" and rounds < MAX_ROUNDS:
            dim_details = _format_dim_scores(final)
            escalations.append(Escalation(
                primitive, lang, level,
                reason=f"Failed after {rounds} round(s) (avg {avg})",
                details=f"Final scores:\n{dim_details}",
                severity="high",
            ))

    return escalations


def detect_state_failures(state: dict) -> list:
    """Find primitives stuck in building state or blocked levels."""
    escalations = []
    if not state:
        return escalations

    now = datetime.now(timezone.utc)

    # Check individual primitives in factory state
    primitives = state.get("primitives", {})
    for key, info in primitives.items():
        status = info.get("status", "")
        parts = key.split("/")
        if len(parts) != 3:
            continue
        lang, level_str, primitive = parts[0], parts[1].lstrip("L"), parts[2]
        try:
            level = int(level_str)
        except ValueError:
            continue

        # Check: stuck in building state
        if status == "building":
            started = info.get("started_at", "")
            if started:
                try:
                    start_time = datetime.fromisoformat(started.replace("Z", "+00:00"))
                    hours_elapsed = (now - start_time).total_seconds() / 3600
                    if hours_elapsed > STUCK_HOURS:
                        escalations.append(Escalation(
                            primitive, lang, level,
                            reason=f"Stuck in 'building' state for {hours_elapsed:.1f}h",
                            details=f"Started at: {started}",
                            severity="high",
                        ))
                except (ValueError, TypeError):
                    pass

    # Check: levels where >50% primitives are blocked
    level_stats = _compute_level_block_ratios(state)
    for (lang, level), (blocked, total) in level_stats.items():
        if total > 0 and blocked / total > BLOCKED_RATIO:
            pct = blocked / total * 100
            escalations.append(Escalation(
                "LEVEL-WIDE", lang, level,
                reason=f"{pct:.0f}% of primitives blocked ({blocked}/{total})",
                details=f"Level {level} in {lang} has majority blocked",
                severity="critical",
            ))

    return escalations


def _compute_level_block_ratios(state: dict) -> dict:
    """Compute blocked/total ratios per (lang, level)."""
    counts = {}
    primitives = state.get("primitives", {})
    for key, info in primitives.items():
        parts = key.split("/")
        if len(parts) != 3:
            continue
        lang = parts[0]
        try:
            level = int(parts[1].lstrip("L"))
        except ValueError:
            continue
        k = (lang, level)
        if k not in counts:
            counts[k] = {"blocked": 0, "total": 0}
        counts[k]["total"] += 1
        if info.get("status") == "blocked":
            counts[k]["blocked"] += 1
    return {k: (v["blocked"], v["total"]) for k, v in counts.items()}


def _format_dim_scores(scores: dict) -> str:
    """Format dimension scores as a readable block."""
    lines = []
    for dim in DIMS:
        val = scores.get(dim)
        marker = " [FAIL]" if val is not None and val < PASS_THRESHOLD else ""
        marker = " [NULL]" if val is None else marker
        lines.append(f"  {dim}: {val}{marker}")
    return "\n".join(lines)


def scan_all() -> list:
    """Run all failure detection checks."""
    scores = load_scores()
    state = load_factory_state()

    escalations = []
    escalations.extend(detect_score_failures(scores))
    escalations.extend(detect_state_failures(state))

    # Deduplicate by key + reason
    seen = set()
    unique = []
    for e in escalations:
        sig = (e.key, e.reason)
        if sig not in seen:
            seen.add(sig)
            unique.append(e)

    return unique


# ── Escalation Actions ───────────────────────────────────────────────────────

def escalate_log(primitive: str, lang: str, level: int, reason: str) -> None:
    """Append escalation to the local log file."""
    timestamp = datetime.now(timezone.utc).isoformat()
    entry = f"[{timestamp}] {lang}/L{level}/{primitive} — {reason}\n"
    try:
        with open(ESCALATION_LOG, "a") as f:
            f.write(entry)
        log.info("Logged escalation: %s/L%d/%s", lang, level, primitive)
    except OSError as e:
        log.error("Failed to write escalation log: %s", e)


def escalate_github(esc: Escalation) -> bool:
    """Create a GitHub issue for the escalation. Returns True on success."""
    title = f"[FACTORY] {esc.lang}/L{esc.level}/{esc.primitive} — {esc.reason}"

    # Build issue body
    scores = load_scores()
    score_key = f"{esc.lang}/L{esc.level}/{esc.primitive}"
    score_data = scores.get(score_key, {})

    body_parts = [
        "## Factory Escalation",
        "",
        f"**Primitive:** `{esc.key}`",
        f"**Severity:** {esc.severity}",
        f"**Detected:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Failure Details",
        "",
        esc.reason,
        "",
    ]

    if esc.details:
        body_parts.extend(["```", esc.details, "```", ""])

    if score_data:
        body_parts.append("## Council Scores")
        body_parts.append("")
        final = score_data.get("final", {})
        for dim in DIMS:
            val = final.get(dim)
            body_parts.append(f"- **{dim}:** {val if val is not None else 'NULL (API error)'}")
        avg = score_data.get("avg")
        body_parts.append(f"- **Average:** {avg}")
        body_parts.append(f"- **Rounds:** {score_data.get('rounds', '?')}")
        body_parts.append(f"- **Verdict:** {score_data.get('verdict', '?')}")
        body_parts.append("")

    body_parts.extend([
        "## Suggested Actions",
        "",
        "- [ ] Review implementation and council feedback",
        "- [ ] Check if spec is ambiguous or underspecified",
        "- [ ] Re-run council after fix: `python3 scripts/council_runner.py --lang {lang} --limit 1`".format(lang=esc.lang),
        "- [ ] Verify all dimensions score >= 4.5",
        "",
        "---",
        "_Auto-generated by the uncode.it dark factory escalation system._",
    ])

    body = "\n".join(body_parts)
    level_label = f"level-{esc.level}"

    cmd = [
        "gh", "issue", "create",
        "--title", title,
        "--body", body,
        "--label", f"{LABELS_BASE},{level_label}",
    ]

    try:
        result = subprocess.run(
            cmd, capture_output=True, text=True, timeout=30, cwd=str(REPO)
        )
        if result.returncode == 0:
            issue_url = result.stdout.strip()
            log.info("Created GitHub issue: %s", issue_url)
            return True
        else:
            log.error("gh issue create failed: %s", result.stderr.strip())
            return False
    except FileNotFoundError:
        log.error("'gh' CLI not found. Install GitHub CLI to create issues.")
        return False
    except subprocess.TimeoutExpired:
        log.error("gh issue create timed out")
        return False


def _load_existing_escalation_keys() -> set:
    """Load keys from escalation log to avoid duplicate GitHub issues."""
    keys = set()
    if not ESCALATION_LOG.exists():
        return keys
    try:
        for line in ESCALATION_LOG.read_text().splitlines():
            # Format: [timestamp] lang/LN/primitive — reason
            if " — " in line and "] " in line:
                rest = line.split("] ", 1)[1]
                key_reason = rest.strip()
                keys.add(key_reason)
    except OSError:
        pass
    return keys


def escalate_summary() -> None:
    """Print current escalation state from the log."""
    if not ESCALATION_LOG.exists():
        print("No escalation log found. Run 'check' or 'escalate' first.")
        return

    try:
        lines = ESCALATION_LOG.read_text().strip().splitlines()
    except OSError as e:
        print(f"Error reading escalation log: {e}")
        return

    if not lines:
        print("Escalation log is empty. No issues detected.")
        return

    print(f"=== Escalation Log ({len(lines)} entries) ===\n")
    # Show most recent first
    for line in reversed(lines[-50:]):
        print(f"  {line}")

    if len(lines) > 50:
        print(f"\n  ... and {len(lines) - 50} earlier entries")


# ── CLI Commands ─────────────────────────────────────────────────────────────

def cmd_check() -> int:
    """Scan for issues and report without creating GitHub issues."""
    log.info("Scanning for factory failures...")
    escalations = scan_all()

    if not escalations:
        print("\nAll clear — no escalations detected.")
        return 0

    print(f"\nDetected {len(escalations)} issue(s):\n")

    critical = [e for e in escalations if e.severity == "critical"]
    high = [e for e in escalations if e.severity == "high"]

    if critical:
        print("CRITICAL:")
        for e in critical:
            print(f"  !! {e.key} — {e.reason}")
            if e.details:
                for dl in e.details.splitlines():
                    print(f"       {dl}")

    if high:
        print("\nHIGH:")
        for e in high:
            print(f"  ** {e.key} — {e.reason}")
            if e.details:
                for dl in e.details.splitlines():
                    print(f"       {dl}")

    print("\nRun 'python3 escalation.py escalate' to create GitHub issues.")
    return 1


def cmd_escalate() -> int:
    """Scan and create GitHub issues for new failures."""
    log.info("Scanning for factory failures...")
    escalations = scan_all()

    if not escalations:
        print("\nAll clear — no escalations needed.")
        return 0

    existing = _load_existing_escalation_keys()
    new_escalations = []
    for e in escalations:
        log_key = f"{e.key} — {e.reason}"
        if log_key not in existing:
            new_escalations.append(e)

    if not new_escalations:
        print(f"\n{len(escalations)} known issue(s), all previously escalated.")
        print("Run 'python3 escalation.py status' to see current state.")
        return 0

    print(f"\n{len(new_escalations)} new issue(s) to escalate:\n")

    created = 0
    for e in new_escalations:
        print(f"  Escalating: {e.key} — {e.reason}")
        escalate_log(e.primitive, e.lang, e.level, e.reason)
        if escalate_github(e):
            created += 1
        else:
            log.warning("GitHub issue creation failed for %s; logged locally", e.key)

    print(f"\nDone: {created}/{len(new_escalations)} GitHub issues created.")
    if created < len(new_escalations):
        print("Failed issues were still logged locally. Check 'gh auth status'.")
    return 0


def cmd_status() -> int:
    """Show all open escalations."""
    escalate_summary()

    # Also try to list open GitHub issues with the factory-escalation label
    print("\n=== Open GitHub Issues ===\n")
    try:
        result = subprocess.run(
            ["gh", "issue", "list", "--label", LABELS_BASE, "--state", "open",
             "--limit", "50", "--json", "number,title,createdAt,url"],
            capture_output=True, text=True, timeout=15, cwd=str(REPO)
        )
        if result.returncode == 0:
            issues = json.loads(result.stdout)
            if not issues:
                print("  No open factory-escalation issues on GitHub.")
            else:
                for issue in issues:
                    print(f"  #{issue['number']} {issue['title']}")
                    print(f"       {issue.get('url', '')}")
                    print()
        else:
            print(f"  Could not fetch GitHub issues: {result.stderr.strip()}")
    except FileNotFoundError:
        print("  'gh' CLI not found. Showing local log only.")
    except subprocess.TimeoutExpired:
        print("  Timed out fetching GitHub issues.")

    return 0


# ── Entry Point ──────────────────────────────────────────────────────────────

COMMANDS = {
    "check": cmd_check,
    "escalate": cmd_escalate,
    "status": cmd_status,
}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(__doc__.strip())
        print(f"\nCommands: {', '.join(COMMANDS.keys())}")
        return 2

    command = sys.argv[1]
    return COMMANDS[command]()


if __name__ == "__main__":
    sys.exit(main())
