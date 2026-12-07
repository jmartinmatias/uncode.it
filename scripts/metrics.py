#!/usr/bin/env python3
"""
uncode.it Dark Factory — Unified Metrics Store

Single source of truth for factory progress. Scans the filesystem to build
current state without relying on manual input.

Usage:
    python3 metrics.py scan      — rebuild metrics from filesystem
    python3 metrics.py report    — generate dashboard report
    python3 metrics.py summary   — print one-line summary
    python3 metrics.py history   — show recent events
"""

import json
import logging
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

# ── Configuration ────────────────────────────────────────────────────────────

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
METRICS_PATH = Path(__file__).parent / "metrics.json"
SCORES_PATH = REPO / "council-scores" / "scores.json"
FACTORY_STATE_PATH = REPO / "factory_state.json"
REPORT_OUTPUT = REPO / "reports" / "factory-dashboard.md"
ESCALATION_LOG = Path(__file__).parent / "escalation.log"

PASS_THRESHOLD = 4.5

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
log = logging.getLogger("metrics")


# ── Filesystem Scanning ─────────────────────────────────────────────────────

def _snake(name: str) -> str:
    return name.replace("-", "_")


def _has_implementation(lang: str, level: int, name: str) -> bool:
    """Check if a primitive has an implementation file."""
    base = REPO / "implementations" / lang / f"level-{level}" / name
    if not base.is_dir():
        return False
    if lang == "typescript":
        return any((base / f).exists() for f in [f"{name}.ts", "index.ts"])
    elif lang == "python":
        return any((base / f).exists() for f in [f"{_snake(name)}.py", "__init__.py"])
    elif lang == "go":
        return any(p.exists() for p in base.glob("*.go") if "_test" not in p.name)
    return False


def _has_test(lang: str, level: int, name: str) -> bool:
    """Check if a primitive has test files."""
    base = REPO / "implementations" / lang / f"level-{level}" / name
    if not base.is_dir():
        return False
    if lang == "typescript":
        return any((base / f).exists()
                    for f in [f"{name}.test.ts", "scenarios.test.ts"])
    elif lang == "python":
        return any((base / f).exists()
                    for f in [f"test_{_snake(name)}.py", f"{_snake(name)}_test.py"])
    elif lang == "go":
        return any(True for _ in base.glob("*_test.go"))
    return False


def _has_spec(level: int, name: str) -> bool:
    """Check if a primitive has a universal spec."""
    return (REPO / "specs" / f"level-{level}" / name / "SPEC.md").exists()


def _load_scores() -> dict:
    """Load council scores."""
    if not SCORES_PATH.exists():
        return {}
    try:
        data = json.loads(SCORES_PATH.read_text())
        return data.get("results", {})
    except (json.JSONDecodeError, OSError):
        return {}


def _load_factory_state() -> dict:
    """Load factory_state.json if it exists."""
    if not FACTORY_STATE_PATH.exists():
        return {}
    try:
        return json.loads(FACTORY_STATE_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def _load_report_scores() -> dict:
    """Parse scores from report markdown files in reports/."""
    report_scores = {}
    reports_dir = REPO / "reports"
    if not reports_dir.is_dir():
        return report_scores

    for report_file in reports_dir.glob("*.md"):
        try:
            text = report_file.read_text()
        except OSError:
            continue

        # Detect language from filename or content
        report_file.stem.lower()

        # Parse table rows: | primitive | ... | AVG | ... |
        # Look for lines like: | identity | 5.0 | 5.0 | 5.0 | 5.0 | 5.0 | **5.0** |
        for line in text.splitlines():
            if not line.strip().startswith("|"):
                continue
            cells = [c.strip() for c in line.split("|")]
            cells = [c for c in cells if c]
            if len(cells) < 7:
                continue
            prim_name = cells[0].lower().strip("*")
            if prim_name in ("primitive", "total", "---", ""):
                continue

            # Try to extract average (look for **X.XX** pattern)
            avg_match = re.search(r"\*\*([\d.]+)\*\*", cells[-1] if cells else "")
            if not avg_match:
                avg_match = re.search(r"\*\*([\d.]+)\*\*", line)
            if avg_match:
                try:
                    avg = float(avg_match.group(1))
                    report_scores[prim_name] = avg
                except ValueError:
                    pass

    return report_scores


def _determine_status(lang: str, level: int, name: str,
                      council_scores: dict, factory_state: dict,
                      report_scores: dict) -> tuple:
    """
    Determine primitive status and score.
    Returns (status, score) where status is one of:
        locked, building, blocked, queued, missing
    """
    key = f"{lang}/L{level}/{name}"
    has_impl = _has_implementation(lang, level, name)

    # Check factory_state first for explicit status
    fs_primitives = factory_state.get("primitives", {})
    if key in fs_primitives:
        fs_status = fs_primitives[key].get("status", "")
        fs_score = fs_primitives[key].get("score")
        if fs_status in ("locked", "building", "blocked", "queued"):
            return fs_status, fs_score

    # Check council scores
    if key in council_scores:
        result = council_scores[key]
        if result is None:
            return ("blocked", None) if has_impl else ("queued", None)
        verdict = result.get("verdict", "")
        avg = result.get("avg")
        if verdict == "PASS" and avg is not None and avg >= PASS_THRESHOLD:
            return "locked", avg
        elif verdict == "FAIL":
            return "blocked", avg
        elif has_impl:
            return "building", avg

    # Check report-based scores (these are typically locked results)
    if name in report_scores and has_impl:
        score = report_scores[name]
        if score >= PASS_THRESHOLD:
            return "locked", score
        return "blocked", score

    # Infer from filesystem
    if has_impl and _has_test(lang, level, name):
        # Has implementation and tests but no council score — assume locked
        # (the factory only keeps passing impls)
        return "locked", None
    elif has_impl:
        return "building", None
    elif level in LANGUAGES.get(lang, []):
        return "queued", None
    else:
        return "missing", None


# ── Metrics Building ─────────────────────────────────────────────────────────

def build_metrics() -> dict:
    """Scan the entire filesystem and build unified metrics."""
    council_scores = _load_scores()
    factory_state = _load_factory_state()
    report_scores = _load_report_scores()

    primitives = {}
    by_language = {}
    by_level = {}

    all_scores = []
    total = 0
    status_counts = {"locked": 0, "building": 0, "blocked": 0, "queued": 0}

    for lang, levels in LANGUAGES.items():
        lang_locked = 0
        lang_total = 0
        lang_scores = []

        for level in levels:
            level_key = str(level)

            if level_key not in by_level:
                by_level[level_key] = {
                    "locked": 0, "total": 0, "building": 0,
                    "blocked": 0, "queued": 0, "scores": [],
                }

            for name in LEVELS.get(level, []):
                total += 1
                lang_total += 1
                by_level[level_key]["total"] += 1

                status, score = _determine_status(
                    lang, level, name, council_scores, factory_state, report_scores
                )

                prim_key = f"{lang}/L{level}/{name}"
                primitives[prim_key] = {
                    "status": status,
                    "score": score,
                    "has_impl": _has_implementation(lang, level, name),
                    "has_test": _has_test(lang, level, name),
                    "has_spec": _has_spec(level, name),
                }

                if status in status_counts:
                    status_counts[status] += 1

                if status == "locked":
                    lang_locked += 1
                    by_level[level_key]["locked"] += 1
                elif status == "building":
                    by_level[level_key]["building"] += 1
                elif status == "blocked":
                    by_level[level_key]["blocked"] += 1
                elif status == "queued":
                    by_level[level_key]["queued"] += 1

                if score is not None:
                    all_scores.append(score)
                    lang_scores.append(score)
                    by_level[level_key]["scores"].append(score)

        by_language[lang] = {
            "locked": lang_locked,
            "total": lang_total,
            "avg_score": round(sum(lang_scores) / len(lang_scores), 2) if lang_scores else None,
        }

    # Clean up level data — compute averages, remove raw scores list
    for level_key, data in by_level.items():
        scores = data.pop("scores", [])
        data["avg_score"] = round(sum(scores) / len(scores), 2) if scores else None

    avg_score = round(sum(all_scores) / len(all_scores), 2) if all_scores else None

    # Load existing history to preserve it
    existing = _load_existing_metrics()
    history = existing.get("history", [])

    # Detect new events by comparing to previous state
    prev_primitives = existing.get("_primitives", {})
    new_events = _detect_events(prev_primitives, primitives)
    history.extend(new_events)

    # Keep last 500 history events
    history = history[-500:]

    metrics = {
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "total_primitives": total,
            "locked": status_counts["locked"],
            "building": status_counts["building"],
            "blocked": status_counts["blocked"],
            "queued": status_counts["queued"],
            "avg_score": avg_score,
        },
        "by_language": by_language,
        "by_level": by_level,
        "history": history,
        # Internal: store primitives for diff on next scan
        "_primitives": primitives,
    }

    return metrics


def _load_existing_metrics() -> dict:
    """Load existing metrics.json."""
    if not METRICS_PATH.exists():
        return {}
    try:
        return json.loads(METRICS_PATH.read_text())
    except (json.JSONDecodeError, OSError):
        return {}


def _detect_events(prev: dict, current: dict) -> list:
    """Detect state changes between previous and current primitive states."""
    events = []
    now = datetime.now(timezone.utc).isoformat()

    for key, cur_info in current.items():
        prev_info = prev.get(key, {})
        prev_status = prev_info.get("status")
        cur_status = cur_info.get("status")

        if prev_status != cur_status and prev_status is not None:
            event = {
                "timestamp": now,
                "event": f"primitive_{cur_status}",
                "target": key,
            }
            if cur_info.get("score") is not None:
                event["score"] = cur_info["score"]
            events.append(event)
        elif prev_status is None and cur_status is not None:
            # New primitive discovered
            event = {
                "timestamp": now,
                "event": f"primitive_{cur_status}",
                "target": key,
            }
            if cur_info.get("score") is not None:
                event["score"] = cur_info["score"]
            events.append(event)

    return events


def save_metrics(metrics: dict) -> None:
    """Save metrics to disk."""
    # Write public version (without _primitives internal field) for display,
    # but keep _primitives in the actual file for diff tracking
    try:
        METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n")
        log.info("Metrics saved to %s", METRICS_PATH)
    except OSError as e:
        log.error("Failed to save metrics: %s", e)


# ── Report Generation ────────────────────────────────────────────────────────

def _progress_bar(done: int, total: int, width: int = 30) -> str:
    """Generate a text progress bar."""
    if total == 0:
        return "[" + "." * width + "] 0/0"
    filled = int(width * done / total)
    bar = "#" * filled + "." * (width - filled)
    pct = done / total * 100
    return f"[{bar}] {done}/{total} ({pct:.0f}%)"


def _score_marker(score) -> str:
    """Return a quality indicator for a score."""
    if score is None:
        return "  --  "
    if score >= 4.95:
        return f" {score:.2f} !"
    if score >= 4.5:
        return f" {score:.2f}  "
    if score >= 3.5:
        return f" {score:.2f} ~"
    return f" {score:.2f} X"


def generate_report(metrics: dict) -> str:
    """Generate the factory dashboard markdown report."""
    summary = metrics.get("summary", {})
    by_lang = metrics.get("by_language", {})
    by_level = metrics.get("by_level", {})
    primitives = metrics.get("_primitives", {})
    history = metrics.get("history", [])

    lines = [
        "# Factory Dashboard",
        "",
        f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "## Overall Progress",
        "",
        f"- **Total primitives:** {summary.get('total_primitives', 0)}",
        f"- **Locked:** {summary.get('locked', 0)}",
        f"- **Building:** {summary.get('building', 0)}",
        f"- **Blocked:** {summary.get('blocked', 0)}",
        f"- **Queued:** {summary.get('queued', 0)}",
        f"- **Average score:** {summary.get('avg_score', 'N/A')}",
        "",
        "```",
        f"  Overall: {_progress_bar(summary.get('locked', 0), summary.get('total_primitives', 0))}",
        "```",
        "",
        "---",
        "",
        "## Progress by Language",
        "",
    ]

    for lang in ["typescript", "python", "go"]:
        data = by_lang.get(lang, {})
        locked = data.get("locked", 0)
        total = data.get("total", 0)
        avg = data.get("avg_score")
        avg_str = f"{avg:.2f}" if avg is not None else "N/A"
        lines.append(f"### {lang.capitalize()}")
        lines.append("")
        lines.append("```")
        lines.append(f"  {_progress_bar(locked, total)}  avg: {avg_str}")
        lines.append("```")
        lines.append("")

        # Per-level breakdown for this language
        lang_levels = LANGUAGES.get(lang, [])
        for level in sorted(lang_levels):
            level_prims = [
                (name, primitives.get(f"{lang}/L{level}/{name}", {}))
                for name in LEVELS.get(level, [])
            ]
            level_locked = sum(1 for _, p in level_prims if p.get("status") == "locked")
            level_total = len(level_prims)
            lines.append(f"  L{level}: {_progress_bar(level_locked, level_total, 20)}")

        lines.append("")

    lines.extend([
        "---",
        "",
        "## Progress by Level",
        "",
        "| Level | Locked | Total | Avg Score |",
        "|-------|--------|-------|-----------|",
    ])

    for level in sorted(by_level.keys(), key=int):
        data = by_level[level]
        avg = data.get("avg_score")
        avg_str = f"{avg:.2f}" if avg is not None else "N/A"
        lines.append(f"| L{level} | {data.get('locked', 0)} | {data.get('total', 0)} | {avg_str} |")

    lines.append("")

    # Quality heatmap
    lines.extend([
        "---",
        "",
        "## Quality Heatmap (Council Scores by Dimension)",
        "",
    ])

    scores_data = _load_scores()
    if scores_data:
        lines.extend([
            "| Primitive | Correct | Perf | Security | Elegance | Compose | Avg |",
            "|-----------|---------|------|----------|----------|---------|-----|",
        ])
        for key, result in sorted(scores_data.items()):
            if result is None:
                continue
            final = result.get("final", {})
            avg = result.get("avg")
            row_cells = [key]
            for dim in DIMS:
                val = final.get(dim)
                row_cells.append(f"{val:.1f}" if val is not None else "NULL")
            row_cells.append(f"**{avg}**" if avg is not None else "N/A")
            lines.append("| " + " | ".join(row_cells) + " |")
        lines.append("")
    else:
        lines.append("_No council scores available._")
        lines.append("")

    # Blocked primitives
    blocked = [
        (key, info) for key, info in primitives.items()
        if info.get("status") == "blocked"
    ]
    lines.extend([
        "---",
        "",
        "## Blocked Primitives",
        "",
    ])
    if blocked:
        lines.append("| Primitive | Score | Has Impl | Has Test | Has Spec |")
        lines.append("|-----------|-------|----------|----------|----------|")
        for key, info in sorted(blocked):
            score = info.get("score")
            score_str = f"{score:.2f}" if score is not None else "N/A"
            impl = "yes" if info.get("has_impl") else "no"
            test = "yes" if info.get("has_test") else "no"
            spec = "yes" if info.get("has_spec") else "no"
            lines.append(f"| {key} | {score_str} | {impl} | {test} | {spec} |")
        lines.append("")
    else:
        lines.append("_No blocked primitives._")
        lines.append("")

    # Recent activity
    lines.extend([
        "---",
        "",
        "## Recent Activity (last 20 events)",
        "",
    ])
    recent = history[-20:] if history else []
    if recent:
        lines.append("| Time | Event | Target | Score |")
        lines.append("|------|-------|--------|-------|")
        for event in reversed(recent):
            ts = event.get("timestamp", "")
            # Shorten timestamp for display
            if "T" in ts:
                ts = ts.split("T")[0] + " " + ts.split("T")[1][:8]
            ev = event.get("event", "")
            target = event.get("target", "")
            score = event.get("score")
            score_str = f"{score:.2f}" if score is not None else ""
            lines.append(f"| {ts} | {ev} | {target} | {score_str} |")
        lines.append("")
    else:
        lines.append("_No events recorded yet. Run `scan` to initialize._")
        lines.append("")

    lines.extend([
        "---",
        "",
        "_Generated by the uncode.it dark factory metrics system._",
    ])

    return "\n".join(lines)


# ── CLI Commands ─────────────────────────────────────────────────────────────

def cmd_scan() -> int:
    """Rebuild metrics from filesystem."""
    log.info("Scanning filesystem for factory state...")
    metrics = build_metrics()
    save_metrics(metrics)

    s = metrics["summary"]
    print(f"Scan complete: {s['total_primitives']} primitives, "
          f"{s['locked']} locked, {s['building']} building, "
          f"{s['blocked']} blocked, {s['queued']} queued")

    if s.get("avg_score") is not None:
        print(f"Average score: {s['avg_score']:.2f}/5.0")

    new_events = [e for e in metrics.get("history", [])
                  if e.get("timestamp", "").startswith(
                      datetime.now(timezone.utc).strftime("%Y-%m-%d"))]
    if new_events:
        print(f"New events today: {len(new_events)}")

    return 0


def cmd_report() -> int:
    """Generate dashboard report."""
    # Scan first to ensure metrics are current
    log.info("Scanning and generating report...")
    metrics = build_metrics()
    save_metrics(metrics)

    report = generate_report(metrics)

    # Ensure reports directory exists
    REPORT_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    try:
        REPORT_OUTPUT.write_text(report + "\n")
        print(f"Dashboard written to {REPORT_OUTPUT}")
    except OSError as e:
        log.error("Failed to write report: %s", e)
        return 1

    return 0


def cmd_summary() -> int:
    """Print one-line summary."""
    # Load existing or scan fresh
    metrics = _load_existing_metrics()
    if not metrics:
        metrics = build_metrics()
        save_metrics(metrics)

    s = metrics.get("summary", {})
    total = s.get("total_primitives", 0)
    locked = s.get("locked", 0)
    blocked = s.get("blocked", 0)
    avg = s.get("avg_score")
    avg_str = f"{avg:.2f}" if avg is not None else "N/A"
    pct = (locked / total * 100) if total > 0 else 0

    updated = metrics.get("last_updated", "unknown")
    if "T" in str(updated):
        updated = updated.split("T")[0]

    print(f"uncode.it factory: {locked}/{total} locked ({pct:.0f}%), "
          f"{blocked} blocked, avg {avg_str}/5.0 [{updated}]")
    return 0


def cmd_history() -> int:
    """Show recent events."""
    metrics = _load_existing_metrics()
    if not metrics:
        print("No metrics found. Run 'python3 metrics.py scan' first.")
        return 1

    history = metrics.get("history", [])
    if not history:
        print("No events recorded. Run 'python3 metrics.py scan' to initialize.")
        return 0

    # Show last 50 events
    recent = history[-50:]
    print(f"=== Factory Event History ({len(history)} total, showing last {len(recent)}) ===\n")

    for event in reversed(recent):
        ts = event.get("timestamp", "?")
        if "T" in ts:
            ts = ts.split("T")[0] + " " + ts.split("T")[1][:8]
        ev = event.get("event", "?")
        target = event.get("target", "?")
        score = event.get("score")
        score_str = f" (score: {score:.2f})" if score is not None else ""
        print(f"  [{ts}] {ev}: {target}{score_str}")

    return 0


# ── Entry Point ──────────────────────────────────────────────────────────────

COMMANDS = {
    "scan": cmd_scan,
    "report": cmd_report,
    "summary": cmd_summary,
    "history": cmd_history,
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
