#!/usr/bin/env python3
"""
uncode.it Dark Factory Orchestration Engine

Central scheduler that manages the autonomous build pipeline.
Wraps council_runner.py to drive level-by-level progression
across all languages, with dependency resolution, state tracking,
and optional approval gates.

Usage:
    python3 orchestrator.py status
    python3 orchestrator.py scan
    python3 orchestrator.py build --level 0 --lang typescript
    python3 orchestrator.py build --all
    python3 orchestrator.py build --auto
    python3 orchestrator.py approve --level 3 --lang go
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
SCRIPTS_DIR = REPO / "scripts"
STATE_FILE = SCRIPTS_DIR / "factory_state.json"
LOG_FILE = SCRIPTS_DIR / "factory.log"
SCORES_FILE = REPO / "council-scores" / "scores.json"
SPECS_DIR = REPO / "specs"
IMPL_DIR = REPO / "implementations"

# ── Logging ──────────────────────────────────────────────────────────────────

logger = logging.getLogger("orchestrator")
logger.setLevel(logging.DEBUG)

_console = logging.StreamHandler(sys.stdout)
_console.setLevel(logging.INFO)
_console.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s", datefmt="%H:%M:%S"))
logger.addHandler(_console)

_file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
_file_handler.setLevel(logging.DEBUG)
_file_handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-7s  %(message)s"))
logger.addHandler(_file_handler)

# ── Constants (mirrored from council_runner.py) ──────────────────────────────

DIMS = ["correctness", "performance", "security", "elegance", "composability"]
LOCK_THRESHOLD = 4.5
MAX_ROUNDS = 3
BLOCK_RATIO = 0.5  # if >50% primitives at a level are blocked, escalate

# Languages and the levels they support — discovered dynamically but these
# are the defaults matching council_runner.py
DEFAULT_LANG_LEVELS = {
    "typescript": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    "python": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    "go": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    "reasoning": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
}

# Level label for negative levels (e.g. -3 → "neg3")
def _level_dir_name(level: int) -> str:
    if level < 0:
        return f"level-neg{abs(level)}"
    return f"level-{level}"

# ── Import council_runner helpers ────────────────────────────────────────────

sys.path.insert(0, str(SCRIPTS_DIR))
_has_council = False
council_runner = None


def _import_council():
    """Lazy-import council_runner (requires ANTHROPIC_API_KEY)."""
    global council_runner, _has_council
    if _has_council:
        return True
    try:
        import council_runner as _cr
        council_runner = _cr
        _has_council = True
        return True
    except Exception as e:
        logger.warning("council_runner.py could not be imported: %s", e)
        return False

# ── Spec Discovery ───────────────────────────────────────────────────────────


def discover_specs() -> dict[int, list[str]]:
    """Scan specs/ to find which primitives exist at each level.
    Returns {level_int: [primitive_name, ...]} sorted."""
    levels: dict[int, list[str]] = {}
    if not SPECS_DIR.exists():
        return levels
    for level_dir in sorted(SPECS_DIR.iterdir()):
        if not level_dir.is_dir():
            continue
        m = _parse_level_dir(level_dir.name)
        if m is None:
            continue
        prims = []
        for prim_dir in sorted(level_dir.iterdir()):
            if prim_dir.is_dir() and (prim_dir / "SPEC.md").exists():
                prims.append(prim_dir.name)
        if prims:
            levels[m] = prims
    return levels


def _parse_level_dir(name: str) -> int | None:
    """Parse 'level-0', 'level-neg3' etc. to an int."""
    if not name.startswith("level-"):
        return None
    rest = name[6:]
    if rest.startswith("neg"):
        try:
            return -int(rest[3:])
        except ValueError:
            return None
    try:
        return int(rest)
    except ValueError:
        return None


def discover_languages() -> dict[str, list[int]]:
    """Scan implementations/ to find which languages exist and at what levels."""
    langs: dict[str, list[int]] = {}
    if not IMPL_DIR.exists():
        return DEFAULT_LANG_LEVELS
    for lang_dir in sorted(IMPL_DIR.iterdir()):
        if not lang_dir.is_dir():
            continue
        lang = lang_dir.name
        lvls = []
        for ld in sorted(lang_dir.iterdir()):
            if ld.is_dir():
                m = _parse_level_dir(ld.name)
                if m is not None:
                    lvls.append(m)
        if lvls:
            langs[lang] = sorted(lvls)
    # Merge with defaults so we know about levels that don't have impls yet
    for lang, lvls in DEFAULT_LANG_LEVELS.items():
        if lang not in langs:
            langs[lang] = lvls
        else:
            merged = sorted(set(langs[lang]) | set(lvls))
            langs[lang] = merged
    return langs


def discover_implementations(lang: str, level: int) -> list[str]:
    """Return list of primitive names that have implementations at this lang/level."""
    base = IMPL_DIR / lang / f"level-{level}"
    if not base.exists():
        return []
    found = []
    for d in sorted(base.iterdir()):
        if d.is_dir() and _has_impl_files(d, lang):
            found.append(d.name)
    return found


def _has_impl_files(d: Path, lang: str) -> bool:
    """Check if directory has actual implementation files (not just test files)."""
    if lang == "typescript":
        return any(f.suffix == ".ts" and ".test." not in f.name and ".spec." not in f.name for f in d.iterdir())
    elif lang == "python":
        return any(f.suffix == ".py" and not f.name.startswith("test_") and f.name != "conftest.py" for f in d.iterdir())
    elif lang == "go":
        return any(f.suffix == ".go" and "_test" not in f.name for f in d.iterdir())
    elif lang == "reasoning":
        return (d / "pattern.md").exists()
    return any(d.iterdir())


# ── Scores ───────────────────────────────────────────────────────────────────


def load_scores() -> dict:
    """Load council-scores/scores.json."""
    if SCORES_FILE.exists():
        try:
            return json.loads(SCORES_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def is_primitive_locked(scores_results: dict, lang: str, level: int, name: str) -> bool:
    """Check if a primitive has all 5 dimensions >= LOCK_THRESHOLD in scores.json."""
    key = f"{lang}/L{level}/{name}"
    r = scores_results.get(key)
    if not r:
        return False
    final = r.get("final", {})
    if not final:
        return False
    for dim in DIMS:
        score = final.get(dim)
        if score is None or score < LOCK_THRESHOLD:
            return False
    return True


def primitive_score_avg(scores_results: dict, lang: str, level: int, name: str) -> float | None:
    """Get the average final score for a primitive, or None if not evaluated."""
    key = f"{lang}/L{level}/{name}"
    r = scores_results.get(key)
    if not r:
        return None
    return r.get("avg")


def primitive_rounds(scores_results: dict, lang: str, level: int, name: str) -> int:
    key = f"{lang}/L{level}/{name}"
    r = scores_results.get(key)
    if not r:
        return 0
    return r.get("rounds", 0)


# ── State Management ─────────────────────────────────────────────────────────

EMPTY_STATE = {
    "levels": {},
    "primitives": {},
    "run_history": [],
    "last_scan": None,
}


def load_state() -> dict:
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            pass
    return json.loads(json.dumps(EMPTY_STATE))


def save_state(state: dict):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2) + "\n")


def record_history(state: dict, action: str, target: str, result: str, detail: str = ""):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "target": target,
        "result": result,
    }
    if detail:
        entry["detail"] = detail
    state.setdefault("run_history", []).append(entry)
    # Keep last 500 entries
    if len(state["run_history"]) > 500:
        state["run_history"] = state["run_history"][-500:]


# ── Level Status Computation ─────────────────────────────────────────────────


def compute_level_status(state: dict, lang: str, level: int, spec_prims: list[str]) -> str:
    """Derive level status from individual primitive statuses.
    Returns: locked | building | evaluating | queued | blocked | pending"""
    if not spec_prims:
        return "pending"
    prims = state.get("primitives", {})
    statuses = []
    for name in spec_prims:
        key = f"{lang}/L{level}/{name}"
        info = prims.get(key, {})
        statuses.append(info.get("status", "pending"))

    if all(s == "locked" for s in statuses):
        return "locked"
    blocked_count = sum(1 for s in statuses if s == "blocked")
    if blocked_count > len(statuses) * BLOCK_RATIO:
        return "blocked"
    if any(s == "building" for s in statuses):
        return "building"
    if any(s == "evaluating" for s in statuses):
        return "evaluating"
    if any(s == "queued" for s in statuses):
        return "queued"
    if any(s == "locked" for s in statuses):
        return "building"  # partially done
    return "pending"


# ── Scan ─────────────────────────────────────────────────────────────────────


def scan_filesystem() -> dict:
    """Build state from filesystem: specs, implementations, scores."""
    logger.info("Scanning filesystem for current state...")
    specs = discover_specs()
    languages = discover_languages()
    scores_data = load_scores()
    scores_results = scores_data.get("results", {})

    state = load_state()
    state["levels"] = {}
    state.setdefault("primitives", {})

    # Only process non-negative levels for build pipeline
    build_levels = sorted(l for l in specs if l >= 0)

    for level in build_levels:
        spec_prims = specs[level]
        for lang, lang_levels in sorted(languages.items()):
            impl_prims = discover_implementations(lang, level)
            for name in spec_prims:
                key = f"{lang}/L{level}/{name}"
                has_impl = name in impl_prims
                locked = is_primitive_locked(scores_results, lang, level, name)
                avg = primitive_score_avg(scores_results, lang, level, name)
                rounds = primitive_rounds(scores_results, lang, level, name)

                existing = state["primitives"].get(key, {})
                # Don't overwrite manually-set blocked/approved statuses
                if existing.get("status") in ("blocked", "approved"):
                    status = existing["status"]
                elif locked:
                    status = "locked"
                elif has_impl and avg is not None:
                    status = "evaluated"
                elif has_impl:
                    status = "built"
                else:
                    status = "pending"

                state["primitives"][key] = {
                    "status": status,
                    "score": avg,
                    "rounds": rounds,
                    "has_impl": has_impl,
                    "has_spec": True,
                }

            # Compute level status
            level_status = compute_level_status(state, lang, level, spec_prims)
            state["levels"].setdefault(str(level), {})[lang] = level_status

    state["last_scan"] = datetime.now(timezone.utc).isoformat()
    record_history(state, "scan", "all", "OK", f"specs={list(specs.keys())} langs={list(languages.keys())}")
    save_state(state)
    logger.info("Scan complete. State saved to %s", STATE_FILE)
    return state


# ── Dependency Resolution ────────────────────────────────────────────────────


def level_is_locked(state: dict, lang: str, level: int) -> bool:
    """Check if all primitives at a given level for a language are locked."""
    return state.get("levels", {}).get(str(level), {}).get(lang) == "locked"


def level_deps_met(state: dict, lang: str, level: int) -> bool:
    """Check if all prerequisite levels are locked for this lang.
    L0 has no deps. L1 requires L0 locked. etc."""
    if level <= 0:
        return True
    for prev in range(0, level):
        if not level_is_locked(state, lang, prev):
            return False
    return True


def get_ready_primitives(state: dict, lang: str | None = None, level: int | None = None) -> list[tuple[str, int, str]]:
    """Return list of (lang, level, name) tuples that are ready to build.
    A primitive is ready if:
      - Its deps (previous level) are met
      - It has a spec
      - It is not locked, blocked, or currently building
    """
    ready = []
    specs = discover_specs()
    languages = discover_languages()
    build_levels = sorted(l for l in specs if l >= 0)

    for lvl in build_levels:
        if level is not None and lvl != level:
            continue
        for lng, lang_levels in sorted(languages.items()):
            if lang is not None and lng != lang:
                continue
            if not level_deps_met(state, lng, lvl):
                continue
            for name in specs.get(lvl, []):
                key = f"{lng}/L{lvl}/{name}"
                info = state.get("primitives", {}).get(key, {})
                status = info.get("status", "pending")
                if status in ("locked", "blocked", "building", "queued"):
                    continue
                ready.append((lng, lvl, name))
    return ready


# ── Build Orchestration ──────────────────────────────────────────────────────


def build_reasoning_primitive(state: dict, level: int, name: str) -> dict:
    """Build step for reasoning primitives.

    1. Verify pattern.md exists at implementations/reasoning/<level-dir>/<name>/pattern.md
    2. Run lint_reasoning_patterns.py for the specific primitive to ensure it passes
    3. Run council_runner.py --reasoning --reasoning-level <level> --reasoning-primitive <name>

    Returns result dict with status, score, rounds.
    """
    lang = "reasoning"
    key = f"{lang}/L{level}/{name}"
    level_dir = _level_dir_name(level)
    pattern_path = IMPL_DIR / lang / level_dir / name / "pattern.md"
    logger.info("BUILD (reasoning)  %s", key)

    # Step 1: verify pattern.md exists
    if not pattern_path.exists():
        logger.error("  No pattern.md at %s", pattern_path)
        record_history(state, "build", key, "SKIP", "no pattern.md")
        return {"status": "pending", "detail": "no pattern.md"}

    info = state.get("primitives", {}).get(key, {})
    if info.get("status") == "locked":
        logger.info("  Already locked, skipping")
        return {"status": "locked", "detail": "already locked"}

    # Mark as building
    state["primitives"][key] = {**state.get("primitives", {}).get(key, {}), "status": "building"}
    save_state(state)

    # Step 2: run lint_reasoning_patterns.py for this primitive
    lint_script = SCRIPTS_DIR / "lint_reasoning_patterns.py"
    if lint_script.exists():
        lint_result = subprocess.run(
            [sys.executable, str(lint_script), str(pattern_path)],
            capture_output=True,
            text=True,
            cwd=str(REPO),
            timeout=60,
        )
        if lint_result.returncode != 0:
            logger.error("  lint_reasoning_patterns.py FAILED for %s:\n%s", key, lint_result.stdout + lint_result.stderr)
            record_history(state, "build", key, "FAIL", "lint failed")
            state["primitives"][key]["status"] = "pending"
            save_state(state)
            return {"status": "error", "detail": "lint_reasoning_patterns failed"}
        logger.info("  lint passed for %s", key)
    else:
        logger.warning("  lint_reasoning_patterns.py not found, skipping lint step")

    # Step 3: run council via council_runner.py --reasoning
    council_script = SCRIPTS_DIR / "council_runner.py"
    council_cmd = [
        sys.executable,
        str(council_script),
        "--reasoning",
        "--reasoning-level", str(level),
        "--reasoning-primitive", name,
    ]
    try:
        council_proc = subprocess.run(
            council_cmd,
            capture_output=True,
            text=True,
            cwd=str(REPO),
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        logger.error("  council_runner timed out for %s", key)
        record_history(state, "build", key, "ERROR", "council timeout")
        state["primitives"][key]["status"] = "pending"
        save_state(state)
        return {"status": "error", "detail": "council timeout"}

    if council_proc.returncode != 0:
        logger.error("  council_runner FAILED for %s:\n%s", key, council_proc.stdout + council_proc.stderr)
        record_history(state, "build", key, "FAIL", "council failed")
        state["primitives"][key]["status"] = "pending"
        save_state(state)
        return {"status": "error", "detail": "council_runner failed"}

    # Parse council output — expect JSON on last non-empty line
    output_lines = [l.strip() for l in council_proc.stdout.splitlines() if l.strip()]
    result: dict = {}
    if output_lines:
        try:
            result = json.loads(output_lines[-1])
        except json.JSONDecodeError:
            pass

    verdict = result.get("verdict", "PASS" if council_proc.returncode == 0 else "FAIL")
    avg = result.get("avg", 0.0)
    rounds = result.get("rounds", 1)

    if verdict == "PASS":
        status = "locked"
        logger.info("  LOCKED  %s  score=%.2f  rounds=%d", key, avg, rounds)
    elif rounds >= MAX_ROUNDS:
        status = "blocked"
        logger.warning("  BLOCKED  %s  score=%.2f after %d rounds", key, avg, rounds)
    else:
        status = "evaluated"
        logger.info("  EVALUATED  %s  score=%.2f  rounds=%d  verdict=%s", key, avg, rounds, verdict)

    state["primitives"][key] = {
        "status": status,
        "score": avg,
        "rounds": rounds,
        "has_impl": True,
        "has_spec": True,
    }
    record_history(state, "build", key, verdict, f"score={avg} rounds={rounds}")
    save_state(state)
    return {"status": status, "score": avg, "rounds": rounds, "verdict": verdict}


def error_path_faults(lang: str, level: int, name: str) -> list[str]:
    """The promised errors that do not come out of a Python brick (errorpath/README.md).
    Other languages have no such check yet and give an empty list."""
    if lang != "python":
        return []
    sys.path.insert(0, str(REPO))
    try:
        from errorpath.check import brick_faults
    finally:
        sys.path.remove(str(REPO))
    return brick_faults(REPO, level, name)


def build_primitive(state: dict, lang: str, level: int, name: str) -> dict:
    """Build and evaluate a single primitive using council_runner.
    For reasoning primitives, delegates to build_reasoning_primitive.
    Returns result dict with status, score, rounds."""
    if lang == "reasoning":
        return build_reasoning_primitive(state, level, name)

    key = f"{lang}/L{level}/{name}"
    logger.info("BUILD  %s", key)

    # Check spec exists
    spec_path = SPECS_DIR / f"level-{level}" / name / "SPEC.md"
    if not spec_path.exists():
        logger.error("  No spec at %s", spec_path)
        record_history(state, "build", key, "SKIP", "no spec")
        return {"status": "pending", "detail": "no spec"}

    # Check if implementation already exists and is locked
    info = state.get("primitives", {}).get(key, {})
    if info.get("status") == "locked":
        logger.info("  Already locked, skipping")
        return {"status": "locked", "detail": "already locked"}

    # Mark as building
    state["primitives"][key] = {
        **state.get("primitives", {}).get(key, {}),
        "status": "building",
    }
    save_state(state)

    if not _import_council():
        logger.error("  council_runner not available")
        record_history(state, "build", key, "FAIL", "council_runner not importable")
        state["primitives"][key]["status"] = "pending"
        save_state(state)
        return {"status": "error", "detail": "council_runner not available"}

    # Run council_runner.process()
    try:
        result = council_runner.process(lang, level, name)
    except Exception as e:
        logger.error("  council_runner.process failed: %s", e)
        record_history(state, "build", key, "ERROR", str(e))
        state["primitives"][key]["status"] = "pending"
        save_state(state)
        return {"status": "error", "detail": str(e)}

    if result is None:
        # No implementation found — council_runner skipped it
        logger.warning("  No implementation found for %s", key)
        record_history(state, "build", key, "SKIP", "no implementation file")
        state["primitives"][key]["status"] = "pending"
        save_state(state)
        return {"status": "pending", "detail": "no implementation"}

    verdict = result.get("verdict", "FAIL")
    avg = result.get("avg", 0)
    rounds = result.get("rounds", 0)

    # One more held-out test kind (6 Dec 2026): an error the spec or a docstring promises must
    # really come out. A brick that hides one is not locked, whatever the council scored.
    hidden = error_path_faults(lang, level, name)
    if hidden:
        for line in hidden:
            logger.warning("  ERROR PATH  %s  %s", key, line)
        state["primitives"][key] = {"status": "evaluated", "score": avg, "rounds": rounds,
                                    "has_impl": True, "has_spec": True, "error_path": hidden}
        record_history(state, "build", key, "FAIL", f"error path: {len(hidden)} promised errors do not come out")
        save_state(state)
        return {"status": "evaluated", "score": avg, "rounds": rounds, "verdict": "FAIL", "error_path": hidden}

    if verdict == "PASS":
        status = "locked"
        logger.info("  LOCKED  %s  score=%.2f  rounds=%d", key, avg, rounds)
    elif rounds >= MAX_ROUNDS:
        status = "blocked"
        logger.warning("  BLOCKED  %s  score=%.2f after %d rounds", key, avg, rounds)
    else:
        status = "evaluated"
        logger.info("  EVALUATED  %s  score=%.2f  rounds=%d  verdict=%s", key, avg, rounds, verdict)

    state["primitives"][key] = {
        "status": status,
        "score": avg,
        "rounds": rounds,
        "has_impl": True,
        "has_spec": True,
    }
    record_history(state, "build", key, verdict, f"score={avg} rounds={rounds}")
    save_state(state)
    return {"status": status, "score": avg, "rounds": rounds, "verdict": verdict}


def check_level_escalation(state: dict, lang: str, level: int, specs: dict[int, list[str]]) -> bool:
    """Check if >50% of primitives at a level are blocked. Returns True if escalation needed."""
    prims = specs.get(level, [])
    if not prims:
        return False
    blocked = 0
    for name in prims:
        key = f"{lang}/L{level}/{name}"
        info = state.get("primitives", {}).get(key, {})
        if info.get("status") == "blocked":
            blocked += 1
    ratio = blocked / len(prims)
    if ratio > BLOCK_RATIO:
        logger.error(
            "ESCALATION: %s level %d has %.0f%% blocked (%d/%d). Pausing level.",
            lang, level, ratio * 100, blocked, len(prims),
        )
        state["levels"].setdefault(str(level), {})[lang] = "blocked"
        record_history(state, "escalate", f"{lang}/L{level}", "BLOCKED",
                       f"{blocked}/{len(prims)} primitives blocked")
        save_state(state)
        return True
    return False


# ── Approval Gate ────────────────────────────────────────────────────────────


def request_approval(lang: str, level: int) -> bool:
    """Create a GitHub issue requesting approval to advance to the next level.
    Returns True if issue was created successfully."""
    title = f"[Factory] Approve {lang} advancement to Level {level}"
    body = (
        f"## Level Advancement Request\n\n"
        f"All primitives at **Level {level - 1}** for **{lang}** are now locked.\n\n"
        f"The factory is ready to begin building **Level {level}** primitives.\n\n"
        f"### To approve:\n"
        f"```\n"
        f"python3 scripts/orchestrator.py approve --level {level} --lang {lang}\n"
        f"```\n\n"
        f"Or close this issue to deny.\n"
    )
    try:
        result = subprocess.run(
            ["gh", "issue", "create", "--title", title, "--body", body, "--label", "factory"],
            capture_output=True, text=True, cwd=str(REPO), timeout=30,
        )
        if result.returncode == 0:
            url = result.stdout.strip()
            logger.info("Approval issue created: %s", url)
            return True
        else:
            logger.warning("gh issue create failed: %s", result.stderr.strip())
            # Fall back to console prompt
            logger.info("Approval required for %s L%d. Run: orchestrator.py approve --level %d --lang %s",
                        lang, level, level, lang)
            return False
    except FileNotFoundError:
        logger.info("gh CLI not found. Manual approval required for %s L%d.", lang, level)
        logger.info("Run: python3 scripts/orchestrator.py approve --level %d --lang %s", level, lang)
        return False
    except subprocess.TimeoutExpired:
        logger.warning("gh issue create timed out")
        return False


def approve_level(state: dict, lang: str, level: int):
    """Manually approve a language to progress to a level."""
    state["levels"].setdefault(str(level), {})[lang] = "queued"
    # Mark all primitives at this level as queued
    specs = discover_specs()
    for name in specs.get(level, []):
        key = f"{lang}/L{level}/{name}"
        info = state.get("primitives", {}).get(key, {})
        if info.get("status") in ("pending", None):
            state.setdefault("primitives", {})[key] = {
                **info,
                "status": "queued",
                "has_spec": (SPECS_DIR / f"level-{level}" / name / "SPEC.md").exists(),
            }
    record_history(state, "approve", f"{lang}/L{level}", "APPROVED")
    save_state(state)
    logger.info("APPROVED: %s may now build Level %d", lang, level)


# ── Build Runners ────────────────────────────────────────────────────────────


def build_specific(state: dict, lang: str, level: int, auto: bool = False):
    """Build all primitives at a specific level for a language."""
    specs = discover_specs()
    prims = specs.get(level, [])
    if not prims:
        logger.error("No specs found for level %d", level)
        return

    if not level_deps_met(state, lang, level):
        logger.error("Dependencies not met: %s needs lower levels locked before L%d", lang, level)
        return

    logger.info("Building %s Level %d: %d primitives", lang, level, len(prims))
    built = 0
    locked = 0
    blocked = 0

    for name in prims:
        key = f"{lang}/L{level}/{name}"
        info = state.get("primitives", {}).get(key, {})
        if info.get("status") == "locked":
            locked += 1
            continue
        if info.get("status") == "blocked":
            blocked += 1
            continue

        result = build_primitive(state, lang, level, name)
        built += 1
        if result.get("status") == "locked":
            locked += 1
        elif result.get("status") == "blocked":
            blocked += 1

        # Check escalation after each build
        if check_level_escalation(state, lang, level, specs):
            logger.error("Level %d %s escalated — halting builds for this level", level, lang)
            break

        time.sleep(0.5)  # rate limit

    logger.info("Level %d %s complete: %d built, %d locked, %d blocked", level, lang, built, locked, blocked)

    # Recompute level status
    level_status = compute_level_status(state, lang, level, prims)
    state["levels"].setdefault(str(level), {})[lang] = level_status
    save_state(state)

    # Auto-progression check
    if level_status == "locked":
        next_level = level + 1
        next_prims = specs.get(next_level, [])
        if next_prims:
            logger.info("Level %d %s COMPLETE. Next: Level %d (%d primitives)", level, lang, next_level, len(next_prims))
            if auto:
                logger.info("AUTO mode: progressing to Level %d %s", next_level, lang)
                approve_level(state, lang, next_level)
                build_specific(state, lang, next_level, auto=True)
            else:
                request_approval(lang, next_level)
        else:
            logger.info("Level %d %s COMPLETE. No specs for Level %d — factory done for this language.", level, lang, next_level)


def build_all(state: dict, auto: bool = False):
    """Build everything that's ready across all languages and levels."""
    specs = discover_specs()
    languages = discover_languages()
    build_levels = sorted(l for l in specs if l >= 0)

    for level in build_levels:
        for lang in sorted(languages):
            level_status = state.get("levels", {}).get(str(level), {}).get(lang, "pending")
            if level_status == "locked":
                continue
            if level_status == "blocked":
                logger.info("Skipping %s L%d — blocked", lang, level)
                continue
            if not level_deps_met(state, lang, level):
                continue

            # In non-auto mode, check if we have approval for this level
            if not auto and level > 0:
                if level_status not in ("queued", "building", "evaluating"):
                    prev_locked = level_is_locked(state, lang, level - 1)
                    if prev_locked and level_status == "pending":
                        logger.info("Requesting approval for %s L%d", lang, level)
                        request_approval(lang, level)
                        continue

            build_specific(state, lang, level, auto=auto)


# ── Status Display ───────────────────────────────────────────────────────────

STATUS_ICONS = {
    "locked": "LOCKED",
    "building": "BUILD ",
    "evaluating": "EVAL  ",
    "queued": "QUEUE ",
    "blocked": "BLOCK!",
    "pending": "----  ",
    "built": "BUILT ",
    "evaluated": "EVAL'D",
    "approved": "APPVD ",
}


def show_status(state: dict):
    """Print a human-readable status overview."""
    specs = discover_specs()
    languages = discover_languages()
    build_levels = sorted(l for l in specs if l >= 0)
    langs_sorted = sorted(languages.keys())

    # Header
    print("\n=== UNCODE.IT DARK FACTORY STATUS ===\n")
    if state.get("last_scan"):
        print(f"Last scan: {state['last_scan']}")
    print()

    # Level overview table
    header = f"{'Level':<8}" + "".join(f"{lang:<14}" for lang in langs_sorted)
    print(header)
    print("-" * len(header))
    for level in build_levels:
        row = f"L{level:<7}"
        for lang in langs_sorted:
            status = state.get("levels", {}).get(str(level), {}).get(lang, "pending")
            row += f"{STATUS_ICONS.get(status, status):<14}"
        print(row)
    print()

    # Primitive detail per level
    for level in build_levels:
        prims = specs.get(level, [])
        if not prims:
            continue
        print(f"--- Level {level} ---")
        header2 = f"  {'Primitive':<20}" + "".join(f"{lang:<20}" for lang in langs_sorted)
        print(header2)
        for name in prims:
            row = f"  {name:<20}"
            for lang in langs_sorted:
                key = f"{lang}/L{level}/{name}"
                info = state.get("primitives", {}).get(key, {})
                status = info.get("status", "pending")
                score = info.get("score")
                rounds = info.get("rounds", 0)
                if score is not None:
                    cell = f"{STATUS_ICONS.get(status, status)[:4]} {score:.1f} R{rounds}"
                else:
                    cell = STATUS_ICONS.get(status, status)
                row += f"{cell:<20}"
            print(row)
        print()

    # Summary counts
    prim_data = state.get("primitives", {})
    total = len(prim_data)
    locked = sum(1 for v in prim_data.values() if v.get("status") == "locked")
    blocked = sum(1 for v in prim_data.values() if v.get("status") == "blocked")
    evaluated = sum(1 for v in prim_data.values() if v.get("status") in ("evaluated", "built"))
    pending = total - locked - blocked - evaluated

    print(f"TOTAL: {total} primitives tracked")
    print(f"  Locked:    {locked}")
    print(f"  Evaluated: {evaluated}")
    print(f"  Blocked:   {blocked}")
    print(f"  Pending:   {pending}")

    # Recent history
    history = state.get("run_history", [])
    if history:
        print("\nRecent activity (last 10):")
        for entry in history[-10:]:
            ts = entry.get("timestamp", "?")[:19]
            action = entry.get("action", "?")
            target = entry.get("target", "?")
            result = entry.get("result", "?")
            print(f"  {ts}  {action:<10} {target:<30} {result}")
    print()


# ── CLI ──────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        prog="orchestrator.py",
        description="uncode.it Dark Factory Orchestration Engine",
    )
    sub = parser.add_subparsers(dest="command", help="Command to run")

    # status
    sub.add_parser("status", help="Show current factory state")

    # scan
    sub.add_parser("scan", help="Detect current state from filesystem")

    # build
    build_p = sub.add_parser("build", help="Build primitives")
    build_p.add_argument("--level", type=int, help="Specific level to build")
    build_p.add_argument("--lang", type=str, help="Specific language to build")
    build_p.add_argument("--all", action="store_true", help="Build everything that's ready")
    build_p.add_argument("--auto", action="store_true", help="Full autonomous mode (no approval gates)")
    build_p.add_argument("--require-approval", action="store_true", default=True,
                         help="Pause at level boundaries for approval (default: on)")
    build_p.add_argument("--reasoning-only", action="store_true",
                         help="Run only the reasoning pipeline (equivalent to --lang reasoning)")

    # approve
    approve_p = sub.add_parser("approve", help="Approve level progression")
    approve_p.add_argument("--level", type=int, required=True, help="Level to approve")
    approve_p.add_argument("--lang", type=str, required=True, help="Language to approve")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "scan":
        state = scan_filesystem()
        show_status(state)

    elif args.command == "status":
        state = load_state()
        if not state.get("primitives"):
            logger.info("No state found. Running initial scan...")
            state = scan_filesystem()
        show_status(state)

    elif args.command == "build":
        # Always scan first to get current state
        state = scan_filesystem()

        auto = args.auto
        if auto:
            logger.info("AUTONOMOUS MODE: approval gates disabled")

        # --reasoning-only narrows the build to the reasoning pipeline only
        effective_lang = args.lang
        if getattr(args, "reasoning_only", False):
            if effective_lang and effective_lang != "reasoning":
                logger.error("--reasoning-only conflicts with --lang %s; ignoring --lang", effective_lang)
            effective_lang = "reasoning"
            logger.info("REASONING-ONLY MODE: building reasoning pipeline only")

        if args.all or (args.level is None and effective_lang is None):
            build_all(state, auto=auto)
        elif args.level is not None and effective_lang is not None:
            build_specific(state, effective_lang, args.level, auto=auto)
        elif args.level is not None:
            # Build this level for all languages (or just reasoning if --reasoning-only)
            languages = discover_languages()
            target_langs = ["reasoning"] if getattr(args, "reasoning_only", False) else sorted(languages)
            for lang in target_langs:
                build_specific(state, lang, args.level, auto=auto)
        elif effective_lang is not None:
            # Build all ready levels for this language
            specs = discover_specs()
            for level in sorted(l for l in specs if l >= 0):
                if level_deps_met(state, effective_lang, level):
                    build_specific(state, effective_lang, level, auto=auto)

        # Final status
        state = load_state()
        show_status(state)

    elif args.command == "approve":
        state = load_state()
        if not state.get("primitives"):
            state = scan_filesystem()
        approve_level(state, args.lang, args.level)
        show_status(state)

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
