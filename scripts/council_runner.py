#!/usr/bin/env python3
"""
uncode.it Council Runner v4
- Live progress feedback at every step
- Failure recovery options: auto-fix, retry, skip, save state
- Configurable max iterations per primitive
- State persistence: save/resume interrupted runs
- Covers all levels L0-L10
"""

import os, json, time, re, subprocess, sys, signal, threading
from pathlib import Path
from datetime import datetime, timezone

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
OUT_DIR = REPO / "council-scores"
OUT_DIR.mkdir(exist_ok=True)
STATE_FILE = OUT_DIR / "run_state.json"

# ── Colors ────────────────────────────────────────────────────────────────────

class C:
    """ANSI color helpers."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"

def status(msg: str) -> None:
    """Print a timestamped status message."""
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"  {C.DIM}{ts}{C.RESET}  {msg}", flush=True)

def progress(msg: str) -> None:
    """Print an indented progress message (sub-step)."""
    ts = datetime.now().strftime("%H:%M:%S")
    print(f"  {C.DIM}{ts}{C.RESET}    {C.DIM}{msg}{C.RESET}", flush=True)

def heading(msg: str) -> None:
    """Print a section heading."""
    print(f"\n{C.BOLD}{C.CYAN}{'─' * 60}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}  {msg}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}{'─' * 60}{C.RESET}\n", flush=True)

# ── Spinner for long operations ───────────────────────────────────────────────

class Spinner:
    """Animated spinner for operations that take >2 seconds."""
    FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def __init__(self, message: str):
        self.message = message
        self._stop = threading.Event()
        self._thread = None

    def __enter__(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        if self._thread:
            self._thread.join()
        # Clear the spinner line
        print(f"\r{' ' * 80}\r", end="", flush=True)

    def _spin(self):
        i = 0
        start = time.monotonic()
        while not self._stop.is_set():
            elapsed = time.monotonic() - start
            frame = self.FRAMES[i % len(self.FRAMES)]
            print(f"\r  {C.DIM}{frame} {self.message} ({elapsed:.0f}s){C.RESET}", end="", flush=True)
            i += 1
            self._stop.wait(0.1)

# ── API key ───────────────────────────────────────────────────────────────────

def _init_api():
    """Initialize API client. Called lazily so --help works without a key."""
    global client
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        for f in [Path.home()/".config/anthropic/api_key",
                  Path.home()/"Projects/claude-navigator/.env.local"]:
            if f.exists():
                for line in f.read_text().splitlines():
                    if "ANTHROPIC_API_KEY" in line:
                        api_key = line.split("=",1)[1].strip()
                        break
                if api_key: break

    if not api_key:
        print(f"{C.RED}ERROR: ANTHROPIC_API_KEY not found{C.RESET}")
        print("  Set it via: export ANTHROPIC_API_KEY=sk-ant-...")
        print("  Or put it in: ~/.config/anthropic/api_key")
        sys.exit(1)

    try:
        import anthropic
    except ImportError:
        status("Installing anthropic SDK...")
        subprocess.check_call([sys.executable,"-m","pip","install","anthropic","-q"])
        import anthropic

    client = anthropic.Anthropic(api_key=api_key)

client = None  # initialized lazily

# ── Primitive map ─────────────────────────────────────────────────────────────

LEVELS = {
    0: ["identity","constant","compose","apply","partial","flip","tap","memoize","curry","noop",
        "not","and","or","equals","compare","clone","is-type","pair","nothing","valid-text"],
    1: ["if-then","pipe","guard","select","loop","retry","timeout","filter","map","reduce",
        "merge","split","tap","fallback","race","join","memo","debounce","throttle","defer","try-catch"],
    2: ["option","result","list","iterator","validator","transformer","matcher","fetcher",
        "stream","emitter","circuit-breaker","scheduler","pool","lens","batch"],
    3: ["api-client","cache","middleware","monitor","pipeline","queue","router",
        "state-machine","store","worker"],
    4: ["api-gateway","auth-system","bug-detector","data-pipeline","event-bus",
        "notification-system","task-engine"],
    5: ["web-service","cli-tool","agent"],
    6: ["factory","council","evolver"],
    7: ["federation","registry","genesis"],
    8: ["observer","discoverer","governor"],
    9: ["synthesizer","philosopher","transcender"],
    10: ["mirror","empathy","narrative"],
}
LANGUAGES = {
    "typescript": list(range(11)),
    "python": list(range(11)),
    "go": list(range(11)),
    "reasoning": list(range(11)),
}
REASONING_CRITERIA_DIR = REPO / "council" / "reasoning"
REASONING_IMPL_DIR = REPO / "implementations" / "reasoning"

DIMS = ["correctness","performance","security","elegance","composability"]

# ── File helpers ──────────────────────────────────────────────────────────────

def snake(s): return s.replace("-","_")

def read_council(lang, dim):
    p = REPO/"council"/lang/f"{dim}.md"
    return p.read_text() if p.exists() else (REPO/"council"/f"{dim}.md").read_text()

def find_impl_path(lang, level, name):
    base = REPO/"implementations"/lang/f"level-{level}"/name
    if lang == "typescript":
        for f in [f"{name}.ts","index.ts"]:
            p = base/f
            if p.exists(): return p
    elif lang == "python":
        for f in [f"{snake(name)}.py","__init__.py"]:
            p = base/f
            if p.exists(): return p
    elif lang == "go":
        for p in base.glob("*.go"):
            if "_test" not in p.name: return p
    elif lang == "reasoning":
        p = base/"pattern.md"
        if p.exists(): return p
    return None

def find_test(lang, level, name):
    base = REPO/"implementations"/lang/f"level-{level}"/name
    if lang == "typescript":
        for f in [f"{name}.test.ts","scenarios.test.ts"]:
            p = base/f
            if p.exists(): return p.read_text()
    elif lang == "python":
        for f in [f"test_{snake(name)}.py",f"{snake(name)}_test.py"]:
            p = base/f
            if p.exists(): return p.read_text()
    elif lang == "go":
        for p in base.glob("*_test.go"):
            return p.read_text()
    return None

def find_spec(level, name):
    p = REPO/"specs"/f"level-{level}"/name/"SPEC.md"
    return p.read_text() if p.exists() else ""

# ── State persistence ─────────────────────────────────────────────────────────

def save_state(results: dict, completed: list, run_config: dict) -> None:
    """Save current run state for later resumption."""
    state = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
        "completed": completed,
        "config": run_config,
    }
    STATE_FILE.write_text(json.dumps(state, indent=2))
    status(f"{C.GREEN}State saved{C.RESET} → {STATE_FILE.name} ({len(completed)} primitives)")

def load_state() -> dict | None:
    """Load previously saved run state."""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return None
    return None

def clear_state() -> None:
    """Remove saved state file."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()

# ── API helpers ───────────────────────────────────────────────────────────────

def call_api(prompt: str, max_tokens: int = 600, context: str = "") -> str:
    """Call the Anthropic API with a spinner showing what's happening."""
    with Spinner(f"API call{f': {context}' if context else ''}"):
        for attempt in range(2):
            try:
                msg = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=max_tokens,
                    messages=[{"role":"user","content":prompt}]
                )
                return msg.content[0].text
            except Exception as e:
                if attempt == 0:
                    progress(f"API error (retrying in 2s): {e}")
                    time.sleep(2)
                else:
                    raise

def parse_score(text, dim):
    m = re.search(r"SCORE:\s*([\d.]+)/5", text)
    return float(m.group(1)) if m else None

def parse_issues(text):
    m = re.search(r"ISSUES:(.*?)(?:VERDICT:|$)", text, re.DOTALL)
    return m.group(1).strip() if m else ""

# ── Council evaluation ────────────────────────────────────────────────────────

EVAL_PROMPT = """{council_rules}

## Universal Spec
{spec}

## Language Spec (test file — this defines correct behavior for {lang})
{test}

## Implementation ({lang})
```
{impl}
```

Score 1.0–5.0. Be strict — reserve 5.0 for genuinely excellent, idiomatic production code.
Format:
SCORE: X.X/5
ISSUES:
- [issue]: [line/logic] — [fix]
VERDICT: PASS or FAIL"""

FIX_PROMPT = """Fix this {lang} implementation to score 5.0/5.0 on {dim}.

Issues to fix:
{issues}

Universal Spec:
{spec}

Current implementation:
```
{impl}
```

Return ONLY the fixed implementation code, nothing else. No markdown fences."""

def evaluate_reasoning_pattern(level: str, primitive: str, criterion_name: str) -> dict:
    """Read a reasoning pattern and a council criterion, return a prompt dict for LLM evaluation."""
    pattern_path = REASONING_IMPL_DIR / level / primitive / "pattern.md"
    criterion_path = REASONING_CRITERIA_DIR / f"{criterion_name}.md"
    pattern_content = pattern_path.read_text() if pattern_path.exists() else ""
    criterion_content = criterion_path.read_text() if criterion_path.exists() else ""
    return {
        "pattern": pattern_content,
        "criterion": criterion_content,
        "level": level,
        "primitive": primitive,
        "criterion_name": criterion_name,
    }

def evaluate_dim(lang, level, name, dim, impl_text, test_text, spec_text):
    progress(f"Evaluating {C.YELLOW}{dim}{C.RESET}...")
    council = read_council(lang, dim)
    prompt = EVAL_PROMPT.format(
        council_rules=council,
        spec=spec_text[:2000],
        test=test_text[:4000] if test_text else "(no test file found)",
        impl=impl_text[:8000],
        lang=lang,
        dim=dim,
    )
    raw = call_api(prompt, max_tokens=800, context=f"eval {dim}")
    score = parse_score(raw, dim)
    issues = parse_issues(raw)
    score_color = C.GREEN if score and score >= 5.0 else C.YELLOW if score and score >= 4.5 else C.RED
    progress(f"{dim}: {score_color}{score}/5{C.RESET}")
    return score, issues, raw

def evaluate_all(lang, level, name, impl_text, test_text, spec_text):
    scores = {}
    issues = {}
    for i, dim in enumerate(DIMS):
        progress(f"Dimension {i+1}/{len(DIMS)}: {dim}")
        try:
            s, iss, _ = evaluate_dim(lang, level, name, dim, impl_text, test_text, spec_text)
        except Exception as e:
            status(f"  {C.RED}⚠ {dim} eval failed: {e}{C.RESET}")
            s, iss = None, ""
        scores[dim] = s
        issues[dim] = iss
        time.sleep(0.3)
    valid = [v for v in scores.values() if v is not None]
    avg = sum(valid) / len(valid) if valid else 0.0
    return scores, issues, avg

def fix_impl(lang, level, name, dim, impl_text, issues_text, spec_text):
    progress(f"Generating fix for {C.YELLOW}{dim}{C.RESET}...")
    prompt = FIX_PROMPT.format(
        lang=lang, dim=dim, issues=issues_text,
        spec=spec_text[:1500], impl=impl_text[:4000]
    )
    return call_api(prompt, max_tokens=4000, context=f"fix {dim}")

# ── Failure recovery ──────────────────────────────────────────────────────────

def ask_failure_action(key: str, scores: dict, avg: float, round_num: int, max_rounds: int) -> str:
    """Ask user what to do when a primitive fails to reach 5.0."""
    below = {d: s for d, s in scores.items() if (s or 0) < 5.0}
    dims_str = ", ".join(f"{d}={s}" for d, s in below.items())

    print()
    print(f"  {C.YELLOW}{'─' * 50}{C.RESET}")
    print(f"  {C.YELLOW}⚠ {key} — avg {avg:.2f}/5 after round {round_num}/{max_rounds}{C.RESET}")
    print(f"  {C.DIM}Below 5.0: {dims_str}{C.RESET}")
    print()
    print(f"  {C.BOLD}Options:{C.RESET}")
    print(f"    {C.CYAN}[a]{C.RESET} Auto-fix — let the council fix it automatically (default)")
    print(f"    {C.CYAN}[r]{C.RESET} Retry — run a fresh evaluation (new round)")
    print(f"    {C.CYAN}[n]{C.RESET} New run — reset this primitive and start from scratch")
    print(f"    {C.CYAN}[c]{C.RESET} Continue — accept current scores and move on")
    print(f"    {C.CYAN}[s]{C.RESET} Save & quit — save state for later resumption")
    print(f"    {C.CYAN}[+N]{C.RESET} Add N more rounds (e.g. +3 for 3 more iterations)")
    print()

    try:
        choice = input(f"  {C.BOLD}Choice [a]: {C.RESET}").strip().lower() or "a"
    except (EOFError, KeyboardInterrupt):
        return "save"

    if choice.startswith("+"):
        try:
            return f"add:{int(choice[1:])}"
        except ValueError:
            return "auto"
    return {"a": "auto", "r": "retry", "n": "new", "c": "continue", "s": "save"}.get(choice, "auto")

# ── Main process ──────────────────────────────────────────────────────────────

def process(lang: str, level: int, name: str, max_rounds: int = 3, interactive: bool = True) -> dict | None:
    """Evaluate and fix a single primitive with live progress and failure recovery."""
    key = f"{lang}/L{level}/{name}"

    impl_path = find_impl_path(lang, level, name)
    if not impl_path:
        status(f"{C.DIM}⚠ skip — no implementation{C.RESET}")
        return None

    test = find_test(lang, level, name)
    spec = find_spec(level, name)
    impl = impl_path.read_text()

    status(f"Reading: {C.DIM}{impl_path.relative_to(REPO)}{C.RESET} ({len(impl)} chars)")
    if test:
        status(f"Test file: {C.GREEN}found{C.RESET}")
    else:
        status(f"Test file: {C.YELLOW}not found{C.RESET}")
    if spec:
        status(f"Spec: {C.GREEN}found{C.RESET}")
    else:
        status(f"Spec: {C.YELLOW}not found{C.RESET}")

    initial_scores = None
    current_impl = impl
    current_round = 0
    final_scores = None
    final_avg = None

    while current_round < max_rounds:
        current_round += 1
        status(f"{C.BOLD}Round {current_round}/{max_rounds}{C.RESET} — evaluating 5 dimensions...")

        scores, issues, avg = evaluate_all(lang, level, name, current_impl, test, spec)
        if initial_scores is None:
            initial_scores = scores.copy()
        final_scores = scores
        final_avg = avg

        below = {d: (scores[d], issues[d]) for d in DIMS if (scores[d] or 0) < 5.0}

        if not below:
            status(f"{C.GREEN}✅ PASS — avg {avg:.2f}/5, all dimensions 5.0{C.RESET}")
            break

        # Show current scores
        score_line = " | ".join(
            f"{d[:4]}={C.GREEN if (scores[d] or 0) >= 5.0 else C.YELLOW if (scores[d] or 0) >= 4.5 else C.RED}{scores[d]}{C.RESET}"
            for d in DIMS
        )
        status(f"R{current_round}: {score_line} — avg {avg:.2f}")

        if current_round >= max_rounds:
            # Max rounds reached — ask user
            if interactive:
                action = ask_failure_action(key, scores, avg, current_round, max_rounds)
            else:
                action = "continue"

            if action == "auto":
                max_rounds += 1  # one more round with auto-fix
            elif action == "retry":
                # Don't increment, just re-evaluate
                current_round -= 1
                continue
            elif action == "new":
                current_impl = impl
                current_round = 0
                initial_scores = None
                max_rounds = 3
                status(f"{C.CYAN}↻ Resetting to original implementation{C.RESET}")
                continue
            elif action == "continue":
                status(f"{C.YELLOW}→ Accepting current scores{C.RESET}")
                break
            elif action == "save":
                return "SAVE"  # Signal to save state
            elif action.startswith("add:"):
                extra = int(action.split(":")[1])
                max_rounds += extra
                status(f"{C.CYAN}+ {extra} more rounds (max now {max_rounds}){C.RESET}")
            else:
                break

        # Auto-fix: fix the worst dimension
        worst_dim = min(below, key=lambda d: below[d][0] or 0)
        worst_score, worst_issues = below[worst_dim]
        if not worst_issues.strip():
            status(f"{C.YELLOW}No actionable issues found — stopping{C.RESET}")
            break

        status(f"{C.MAGENTA}Fixing {worst_dim} ({worst_score}→5.0)...{C.RESET}")
        fixed = fix_impl(lang, level, name, worst_dim, current_impl, worst_issues, spec)
        if fixed and len(fixed) > 50:
            current_impl = fixed
            status(f"{C.GREEN}Fix applied{C.RESET} ({len(fixed)} chars)")
        else:
            status(f"{C.RED}Fix rejected (too short or empty){C.RESET}")
        time.sleep(0.3)

    # Write back if improved
    if current_impl != impl:
        impl_path.write_text(current_impl)
        status(f"{C.GREEN}✏ Implementation updated{C.RESET}")

    return {
        "initial": initial_scores,
        "final": final_scores,
        "avg": round(final_avg, 2) if final_avg else None,
        "rounds": current_round,
        "verdict": "PASS" if all((v or 0) >= 4.5 for v in (final_scores or {}).values()) else "FAIL"
    }

# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(description="uncode.it Council Runner v4")
    parser.add_argument("--limit", type=int, help="Max primitives to evaluate")
    parser.add_argument("--lang", type=str, help="Filter by language")
    parser.add_argument("--level", type=int, help="Filter by level")
    parser.add_argument("--name", type=str, help="Filter by primitive name")
    parser.add_argument("--max-rounds", type=int, default=3, help="Max fix iterations per primitive (default: 3)")
    parser.add_argument("--auto", action="store_true", help="Non-interactive mode (auto-continue on failure)")
    parser.add_argument("--resume", action="store_true", help="Resume from saved state")
    parser.add_argument("--reasoning", action="store_true", help="Run reasoning pattern evaluation pipeline")
    parser.add_argument("--reasoning-level", type=str, help="Level for --reasoning (e.g. level-1)")
    parser.add_argument("--reasoning-primitive", type=str, help="Primitive for --reasoning (e.g. map)")
    args = parser.parse_args()

    if args.reasoning:
        _init_api()
        criteria = [p.stem for p in REASONING_CRITERIA_DIR.glob("*.md")] if REASONING_CRITERIA_DIR.exists() else []
        if not criteria:
            print(f"{C.RED}No criteria found in {REASONING_CRITERIA_DIR}{C.RESET}")
            sys.exit(1)
        levels = [args.reasoning_level] if args.reasoning_level else [
            d.name for d in REASONING_IMPL_DIR.iterdir() if d.is_dir()
        ] if REASONING_IMPL_DIR.exists() else []
        heading(f"Reasoning evaluation — {len(levels)} level(s), {len(criteria)} criteria")
        for level in levels:
            level_dir = REASONING_IMPL_DIR / level
            if not level_dir.exists():
                continue
            primitives = [args.reasoning_primitive] if args.reasoning_primitive else [
                d.name for d in level_dir.iterdir() if d.is_dir()
            ]
            for primitive in primitives:
                for criterion_name in criteria:
                    prompt_dict = evaluate_reasoning_pattern(level, primitive, criterion_name)
                    if not prompt_dict["pattern"]:
                        status(f"{C.DIM}skip {level}/{primitive} — no pattern.md{C.RESET}")
                        continue
                    status(f"Evaluating {C.CYAN}{level}/{primitive}{C.RESET} on {C.YELLOW}{criterion_name}{C.RESET}")
                    prompt = (
                        f"## Criterion: {criterion_name}\n\n{prompt_dict['criterion']}\n\n"
                        f"## Pattern: {primitive} ({level})\n\n{prompt_dict['pattern']}\n\n"
                        f"Score 1.0–5.0. Format:\nSCORE: X.X/5\nISSUES:\n- [issue]\nVERDICT: PASS or FAIL"
                    )
                    raw = call_api(prompt, max_tokens=600, context=f"{primitive}/{criterion_name}")
                    score = parse_score(raw, criterion_name)
                    score_color = C.GREEN if score and score >= 5.0 else C.YELLOW if score and score >= 4.5 else C.RED
                    progress(f"{criterion_name}: {score_color}{score}/5{C.RESET}")
        return

    interactive = not args.auto
    _init_api()

    # ── Resume from saved state ───────────────────────────────────────────────
    results = {}
    completed = []

    if args.resume:
        saved = load_state()
        if saved:
            results = saved.get("results", {})
            completed = saved.get("completed", [])
            heading(f"Resuming — {len(completed)} primitives already done")
        else:
            status(f"{C.YELLOW}No saved state found, starting fresh{C.RESET}")

    # ── Build run order ───────────────────────────────────────────────────────
    run_order = []
    for level in sorted(LEVELS.keys()):
        if args.level is not None and level != args.level:
            continue
        for lang, levels in LANGUAGES.items():
            if args.lang and lang != args.lang:
                continue
            if level in levels:
                for name in LEVELS[level]:
                    if args.name and name != args.name:
                        continue
                    run_order.append((lang, level, name))

    # Filter out already completed
    if completed:
        run_order = [(l, lv, n) for l, lv, n in run_order if f"{l}/L{lv}/{n}" not in completed]

    total_remaining = len(run_order)
    total_done = len(completed)
    total_all = total_remaining + total_done

    heading(f"Council Runner v4 — {total_remaining} primitives to evaluate")
    if total_done:
        status(f"Previously completed: {total_done}")
    status(f"Max rounds per primitive: {args.max_rounds}")
    status(f"Mode: {'automatic' if args.auto else 'interactive'}")
    print()

    passed = sum(1 for r in results.values() if r and r.get("verdict") == "PASS")
    fixed_count = sum(1 for r in results.values() if r and r.get("rounds", 0) > 1)
    score_sum = sum(r.get("avg", 0) for r in results.values() if r and r.get("avg"))

    # ── Graceful interrupt ────────────────────────────────────────────────────
    interrupted = False
    def handle_interrupt(sig, frame):
        nonlocal interrupted
        if interrupted:
            print(f"\n{C.RED}Force quit{C.RESET}")
            sys.exit(1)
        interrupted = True
        print(f"\n{C.YELLOW}Interrupted — saving state...{C.RESET}")

    signal.signal(signal.SIGINT, handle_interrupt)

    # ── Process each primitive ────────────────────────────────────────────────
    for i, (lang, level, name) in enumerate(run_order):
        if interrupted:
            break

        key = f"{lang}/L{level}/{name}"
        done = total_done + i + 1
        pct = done / total_all * 100

        heading(f"[{done}/{total_all} — {pct:.0f}%] {key}")

        r = process(lang, level, name, max_rounds=args.max_rounds, interactive=interactive)

        if r == "SAVE":
            save_state(results, completed, {
                "lang": args.lang, "level": args.level, "max_rounds": args.max_rounds
            })
            print(f"\n{C.GREEN}State saved. Resume later with: --resume{C.RESET}")
            return

        results[key] = r
        completed.append(key)

        if r:
            if r["verdict"] == "PASS": passed += 1
            if r.get("avg"): score_sum += r["avg"]
            if r.get("rounds", 0) > 1: fixed_count += 1

        # Auto-save every 10 primitives
        if (i + 1) % 10 == 0:
            save_state(results, completed, {
                "lang": args.lang, "level": args.level, "max_rounds": args.max_rounds
            })

        time.sleep(0.3)

    # ── Handle interrupt ──────────────────────────────────────────────────────
    if interrupted:
        save_state(results, completed, {
            "lang": args.lang, "level": args.level, "max_rounds": args.max_rounds
        })
        print(f"\n{C.YELLOW}State saved. Resume with: python3 {sys.argv[0]} --resume{C.RESET}")
        return

    # ── Final report ──────────────────────────────────────────────────────────
    total = len(results)
    avg = score_sum / total if total else 0

    heading("Council Complete")
    print(f"  {C.BOLD}Evaluated:{C.RESET}    {total}")
    print(f"  {C.BOLD}Passed:{C.RESET}       {C.GREEN}{passed}{C.RESET}/{total}")
    print(f"  {C.BOLD}Needed fixes:{C.RESET} {fixed_count}")
    print(f"  {C.BOLD}Average:{C.RESET}      {avg:.2f}/5")
    print()

    # Write REPORT.md
    lines = [
        "# Council Scores — uncode.it\n",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC  \n",
        "## Summary\n",
        f"- Evaluated: {total}",
        f"- Passed (avg >= 4.5): {passed}/{total}",
        f"- Needed fixes: {fixed_count}",
        f"- Overall average: {avg:.2f}/5\n",
        "## Results\n",
        "| Primitive | Lang | L | Correct | Perf | Sec | Elegant | Compose | Avg | Rounds |",
        "|-----------|------|---|---------|------|-----|---------|---------|-----|--------|",
    ]
    for key, r in results.items():
        parts = key.split("/")
        lang_k = parts[0]
        level_k = parts[1][1:]
        name_k = parts[2]
        if r:
            f = r["final"]
            def fmt(d, r=r):
                i_score = (r["initial"] or {}).get(d)
                f_score = f.get(d)
                if i_score and f_score and i_score < f_score: return f"{i_score}->{f_score}"
                return str(f_score) if f_score else "?"
            rounds_str = "PASS" if r['rounds'] == 1 else f"FIX x{r['rounds']}"
            row = (f"| {name_k} | {lang_k} | {level_k} | {fmt('correctness')} | {fmt('performance')} | "
                   f"{fmt('security')} | {fmt('elegance')} | {fmt('composability')} | "
                   f"**{r['avg']}** | {rounds_str} |")
        else:
            row = f"| {name_k} | {lang_k} | {level_k} | - | - | - | - | - | - | SKIP |"
        lines.append(row)

    (OUT_DIR/"REPORT.md").write_text("\n".join(lines))
    (OUT_DIR/"scores.json").write_text(json.dumps({
        "generated": datetime.now(timezone.utc).isoformat(),
        "summary": {"total":total,"passed":passed,"fixed":fixed_count,"avg":round(avg,3)},
        "results": results
    }, indent=2))

    status(f"Report written to {OUT_DIR/'REPORT.md'}")
    status(f"Scores written to {OUT_DIR/'scores.json'}")

    # Clean up state file on successful completion
    clear_state()

    print(f"\n{C.GREEN}{C.BOLD}Done.{C.RESET}\n")

if __name__ == "__main__":
    main()
