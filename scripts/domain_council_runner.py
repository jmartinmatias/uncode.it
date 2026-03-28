#!/usr/bin/env python3
"""
un*.it Domain Council Runner
Evaluates primitive spec files against domain-specific council dimensions.

Supports all 11 peer domain libraries:
  cooking, coaching, management, trading, investing, planning,
  assessing, mixology, brewing, writing, storytelling

Usage:
  python3 scripts/domain_council_runner.py --domain cooking
  python3 scripts/domain_council_runner.py --domain trading --level 0
  python3 scripts/domain_council_runner.py --domain coaching --primitive trust
  python3 scripts/domain_council_runner.py --domain all
  python3 scripts/domain_council_runner.py --domain all --auto
  python3 scripts/domain_council_runner.py --domain cooking --resume
"""

import os, json, re, sys, time, signal, threading
from pathlib import Path
from datetime import datetime, timezone

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()

# ── Domain registry ────────────────────────────────────────────────────────────

DOMAINS = {
    "cooking":     {"dir": "cooking",     "library": "uncooking.it"},
    "coaching":    {"dir": "coaching",    "library": "uncoach.it"},
    "management":  {"dir": "management",  "library": "unmanage.it"},
    "trading":     {"dir": "trading",     "library": "untrade.it"},
    "investing":   {"dir": "investing",   "library": "uninvest.it"},
    "planning":    {"dir": "planning",    "library": "unplan.it"},
    "assessing":   {"dir": "assessing",   "library": "unassess.it"},
    "mixology":    {"dir": "mixology",    "library": "unmix.it"},
    "brewing":     {"dir": "brewing",     "library": "unbrew.it"},
    "writing":     {"dir": "writing",     "library": "unwrite.it"},
    "storytelling":{"dir": "storytelling","library": "untell.it"},
}

# ── Colors ─────────────────────────────────────────────────────────────────────

class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"

def ts() -> str:
    return datetime.now().strftime("%H:%M:%S")

def status(msg: str) -> None:
    print(f"  {C.DIM}{ts()}{C.RESET}  {msg}", flush=True)

def progress(msg: str) -> None:
    print(f"  {C.DIM}{ts()}{C.RESET}    {C.DIM}{msg}{C.RESET}", flush=True)

def heading(msg: str) -> None:
    print(f"\n{C.BOLD}{C.CYAN}{'─' * 60}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}  {msg}{C.RESET}")
    print(f"{C.BOLD}{C.CYAN}{'─' * 60}{C.RESET}\n", flush=True)

def score_color(s):
    if s is None: return C.DIM
    if s >= 4.5: return C.GREEN
    if s >= 3.5: return C.YELLOW
    return C.RED

# ── Spinner ────────────────────────────────────────────────────────────────────

class Spinner:
    FRAMES = ["⠋","⠙","⠹","⠸","⠼","⠴","⠦","⠧","⠇","⠏"]

    def __init__(self, msg: str):
        self.msg = msg
        self._stop = threading.Event()
        self._thread = None

    def __enter__(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_):
        self._stop.set()
        if self._thread: self._thread.join()
        print(f"\r{' ' * 80}\r", end="", flush=True)

    def _spin(self):
        i = 0
        start = time.monotonic()
        while not self._stop.is_set():
            elapsed = time.monotonic() - start
            frame = self.FRAMES[i % len(self.FRAMES)]
            print(f"\r  {C.DIM}{frame} {self.msg} ({elapsed:.0f}s){C.RESET}", end="", flush=True)
            i += 1
            self._stop.wait(0.1)

# ── API ────────────────────────────────────────────────────────────────────────

client = None

def _init_api():
    global client
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        for f in [Path.home()/".config/anthropic/api_key",
                  Path.home()/"Projects/claude-navigator/.env.local"]:
            if f.exists():
                for line in f.read_text().splitlines():
                    if "ANTHROPIC_API_KEY" in line:
                        api_key = line.split("=", 1)[1].strip()
                        break
                if api_key: break
    if not api_key:
        print(f"{C.RED}ERROR: ANTHROPIC_API_KEY not found{C.RESET}")
        print("  Set via: export ANTHROPIC_API_KEY=sk-ant-...")
        sys.exit(1)
    try:
        import anthropic
    except ImportError:
        status("Installing anthropic SDK...")
        import subprocess
        subprocess.check_call([sys.executable, "-m", "pip", "install", "anthropic", "-q"])
        import anthropic
    client = anthropic.Anthropic(api_key=api_key)

def call_api(prompt: str, context: str = "", max_tokens: int = 800) -> str:
    with Spinner(f"Evaluating{f': {context}' if context else ''}"):
        for attempt in range(2):
            try:
                msg = client.messages.create(
                    model="claude-sonnet-4-6",
                    max_tokens=max_tokens,
                    messages=[{"role": "user", "content": prompt}]
                )
                return msg.content[0].text
            except Exception as e:
                if attempt == 0:
                    progress(f"API error (retrying): {e}")
                    time.sleep(2)
                else:
                    raise

# ── Council loader ─────────────────────────────────────────────────────────────

def load_council(domain_dir: Path) -> dict:
    """Load council dimensions and detect hard gates from the domain's council/ dir."""
    council_dir = domain_dir / "council"
    if not council_dir.exists():
        print(f"{C.RED}ERROR: No council/ directory found at {council_dir}{C.RESET}")
        sys.exit(1)

    dimensions = {}
    for f in sorted(council_dir.glob("*.md")):
        if f.stem == "README":
            continue
        dimensions[f.stem] = f.read_text()

    if not dimensions:
        print(f"{C.RED}ERROR: No council dimension files found in {council_dir}{C.RESET}")
        sys.exit(1)

    # Detect hard gates from README
    hard_gates = set()
    readme = council_dir / "README.md"
    if readme.exists():
        text = readme.read_text()
        # Look for lines mentioning "hard gate" near a dimension name
        for dim in dimensions:
            if re.search(rf"\b{re.escape(dim)}\b.*hard gate|hard gate.*\b{re.escape(dim)}\b", text, re.IGNORECASE):
                hard_gates.add(dim)

    return {"dimensions": dimensions, "hard_gates": hard_gates}

# ── Spec discovery ─────────────────────────────────────────────────────────────

def discover_specs(domain_dir: Path, level_filter=None, primitive_filter=None) -> list[dict]:
    """Discover all spec files in a domain library."""
    specs = []
    specs_dir = domain_dir / "specs"
    if not specs_dir.exists():
        return specs

    for level_dir in sorted(specs_dir.iterdir()):
        if not level_dir.is_dir():
            continue
        level_name = level_dir.name  # e.g. "level-0"
        level_num = int(level_name.split("-")[1]) if "-" in level_name else -1

        if level_filter is not None and level_num != level_filter:
            continue

        for item in sorted(level_dir.iterdir()):
            # Pattern A: level-N/{primitive}/spec.md  or  level-N/{primitive}/{primitive}.md
            if item.is_dir():
                prim_name = item.name
                if primitive_filter and prim_name != primitive_filter:
                    continue
                spec_file = None
                for candidate in [item / "spec.md", item / f"{prim_name}.md"]:
                    if candidate.exists():
                        spec_file = candidate
                        break
                if spec_file:
                    specs.append({
                        "level": level_num,
                        "level_name": level_name,
                        "primitive": prim_name,
                        "path": spec_file,
                        "content": spec_file.read_text(),
                    })

            # Pattern B: level-N/{primitive}.md  (flat file)
            elif item.is_file() and item.suffix == ".md":
                prim_name = item.stem
                if primitive_filter and prim_name != primitive_filter:
                    continue
                specs.append({
                    "level": level_num,
                    "level_name": level_name,
                    "primitive": prim_name,
                    "path": item,
                    "content": item.read_text(),
                })

    return specs

# ── Evaluation ─────────────────────────────────────────────────────────────────

EVAL_PROMPT = """{council_rules}

---

## Spec under evaluation

**Domain library:** {library}
**Level:** L{level} ({level_name})
**Primitive:** `{primitive}`

{spec_content}

---

Score this spec 1.0–5.0 on your dimension. Be strict — 5.0 is reserved for specs that are
precise, behaviorally complete, and would pass a practitioner's review without changes.

Format your response exactly as:
SCORE: X.X/5
ISSUES:
- [issue]: [specific problem] — [suggested fix]
VERDICT: PASS or FAIL"""

def parse_score(text: str) -> float | None:
    m = re.search(r"SCORE:\s*([\d.]+)/5", text)
    return float(m.group(1)) if m else None

def parse_issues(text: str) -> str:
    m = re.search(r"ISSUES:(.*?)(?:VERDICT:|$)", text, re.DOTALL)
    return m.group(1).strip() if m else ""

def evaluate_spec(spec: dict, council: dict, library: str) -> dict:
    """Run a spec through all council dimensions. Return scores + verdict."""
    dimensions = council["dimensions"]
    hard_gates = council["hard_gates"]

    dim_results = {}
    hard_gate_failures = []

    for dim_name, dim_rules in dimensions.items():
        prompt = EVAL_PROMPT.format(
            council_rules=dim_rules,
            library=library,
            level=spec["level"],
            level_name=spec["level_name"],
            primitive=spec["primitive"],
            spec_content=spec["content"][:6000],
        )
        context = f"{spec['primitive']}/{dim_name}"
        raw = call_api(prompt, context=context)
        score = parse_score(raw)
        issues = parse_issues(raw)

        col = score_color(score)
        progress(f"{dim_name}: {col}{score}/5{C.RESET}")

        is_hard_gate = dim_name in hard_gates
        passed = score is not None and score >= 3.0
        hard_gate_failed = is_hard_gate and not passed

        if hard_gate_failed:
            hard_gate_failures.append(dim_name)

        dim_results[dim_name] = {
            "score": score,
            "issues": issues,
            "hard_gate": is_hard_gate,
            "passed": passed,
        }
        time.sleep(0.2)

    valid_scores = [r["score"] for r in dim_results.values() if r["score"] is not None]
    avg = sum(valid_scores) / len(valid_scores) if valid_scores else 0.0
    all_pass = all(r["passed"] for r in dim_results.values())

    if hard_gate_failures:
        verdict = "REJECTED"
        reason = f"hard gate failure: {', '.join(hard_gate_failures)}"
    elif avg >= 4.0 and all_pass:
        verdict = "LOCKED"
        reason = f"avg {avg:.2f}/5, all dimensions ≥ 3.0"
    else:
        verdict = "REJECTED"
        below = [d for d, r in dim_results.items() if not r["passed"]]
        reason = f"avg {avg:.2f}/5" + (f", below threshold: {', '.join(below)}" if below else "")

    return {
        "dimensions": dim_results,
        "avg": round(avg, 2),
        "verdict": verdict,
        "reason": reason,
        "hard_gate_failures": hard_gate_failures,
    }

# ── State persistence ──────────────────────────────────────────────────────────

def state_file(domain_dir: Path) -> Path:
    return domain_dir / "council-scores" / "run_state.json"

def save_state(domain_dir: Path, results: dict, completed: list) -> None:
    out = domain_dir / "council-scores"
    out.mkdir(exist_ok=True)
    state = {
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "results": results,
        "completed": completed,
    }
    state_file(domain_dir).write_text(json.dumps(state, indent=2))
    status(f"{C.GREEN}State saved{C.RESET} ({len(completed)} evaluated)")

def load_state(domain_dir: Path) -> dict | None:
    f = state_file(domain_dir)
    if f.exists():
        try:
            return json.loads(f.read_text())
        except Exception:
            return None
    return None

def clear_state(domain_dir: Path) -> None:
    f = state_file(domain_dir)
    if f.exists():
        f.unlink()

# ── Report writer ──────────────────────────────────────────────────────────────

def write_report(domain_dir: Path, library: str, results: dict, council: dict) -> None:
    out_dir = domain_dir / "council-scores"
    out_dir.mkdir(exist_ok=True)

    dims = list(council["dimensions"].keys())
    hard_gates = council["hard_gates"]

    total = len(results)
    locked = sum(1 for r in results.values() if r["verdict"] == "LOCKED")
    rejected = total - locked
    avgs = [r["avg"] for r in results.values() if r["avg"]]
    overall_avg = sum(avgs) / len(avgs) if avgs else 0.0

    # Header
    lines = [
        f"# Council Scores — {library}\n",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC  \n",
        "## Summary\n",
        f"- Total evaluated: {total}",
        f"- Locked: {locked}/{total}",
        f"- Rejected: {rejected}/{total}",
        f"- Overall average: {overall_avg:.2f}/5",
        f"- Hard gates: {', '.join(f'**{d}**' for d in sorted(hard_gates)) or 'none'}\n",
        "## Results\n",
    ]

    # Table header
    dim_headers = " | ".join(d[:6] for d in dims)
    dim_sep = " | ".join("------" for _ in dims)
    lines.append(f"| Level | Primitive | {dim_headers} | Avg | Verdict |")
    lines.append(f"|-------|-----------|{dim_sep}|-----|---------|")

    for key, r in sorted(results.items()):
        parts = key.split("/", 1)
        level_name, primitive = parts[0], parts[1]
        dim_scores = " | ".join(
            str(r["dimensions"].get(d, {}).get("score", "?")) for d in dims
        )
        verdict_str = f"**{r['verdict']}**" if r["verdict"] == "LOCKED" else r["verdict"]
        lines.append(f"| {level_name} | {primitive} | {dim_scores} | {r['avg']} | {verdict_str} |")

    # Rejected section
    rejected_entries = {k: v for k, v in results.items() if v["verdict"] == "REJECTED"}
    if rejected_entries:
        lines.append("\n## Rejected Primitives\n")
        for key, r in rejected_entries.items():
            lines.append(f"### {key}")
            lines.append(f"**Reason:** {r['reason']}\n")
            for dim_name, dr in r["dimensions"].items():
                if not dr["passed"] and dr["issues"]:
                    hg = " ⚠ hard gate" if dr["hard_gate"] else ""
                    lines.append(f"**{dim_name}** ({dr['score']}/5){hg}:")
                    for issue_line in dr["issues"].splitlines():
                        if issue_line.strip():
                            lines.append(f"  {issue_line}")
                    lines.append("")

    report_path = out_dir / "REPORT.md"
    report_path.write_text("\n".join(lines))

    scores_path = out_dir / "scores.json"
    scores_path.write_text(json.dumps({
        "generated": datetime.now(timezone.utc).isoformat(),
        "library": library,
        "summary": {
            "total": total,
            "locked": locked,
            "rejected": rejected,
            "avg": round(overall_avg, 3),
            "hard_gates": sorted(hard_gates),
        },
        "results": results,
    }, indent=2))

    status(f"Report → {report_path.relative_to(REPO)}")
    status(f"Scores → {scores_path.relative_to(REPO)}")

# ── Domain runner ──────────────────────────────────────────────────────────────

def run_domain(domain_key: str, level_filter=None, primitive_filter=None,
               auto: bool = False, resume: bool = False) -> dict:
    """Evaluate all specs in a domain library. Returns result dict."""
    cfg = DOMAINS[domain_key]
    domain_dir = REPO / cfg["dir"]
    library = cfg["library"]

    if not domain_dir.exists():
        print(f"{C.RED}ERROR: Domain directory not found: {domain_dir}{C.RESET}")
        return {}

    council = load_council(domain_dir)
    dims = list(council["dimensions"].keys())
    hard_gates = council["hard_gates"]

    heading(f"{library} — Council Evaluation")
    status(f"Domain dir:   {domain_dir.relative_to(REPO)}")
    status(f"Dimensions:   {', '.join(dims)}")
    status(f"Hard gates:   {', '.join(sorted(hard_gates)) or 'none'}")

    specs = discover_specs(domain_dir, level_filter=level_filter, primitive_filter=primitive_filter)
    if not specs:
        status(f"{C.YELLOW}No spec files found{C.RESET}")
        return {}

    results = {}
    completed = []

    if resume:
        saved = load_state(domain_dir)
        if saved:
            results = saved.get("results", {})
            completed = saved.get("completed", [])
            heading(f"Resuming — {len(completed)} already done")

    specs_to_run = [s for s in specs if f"{s['level_name']}/{s['primitive']}" not in completed]
    total = len(specs_to_run) + len(completed)

    status(f"Specs found:  {total} ({len(completed)} already done, {len(specs_to_run)} to evaluate)")
    print()

    interrupted = False

    def handle_interrupt(sig, frame):
        nonlocal interrupted
        if interrupted:
            sys.exit(1)
        interrupted = True
        print(f"\n{C.YELLOW}Interrupted — saving state...{C.RESET}")

    signal.signal(signal.SIGINT, handle_interrupt)

    for i, spec in enumerate(specs_to_run):
        if interrupted:
            break

        key = f"{spec['level_name']}/{spec['primitive']}"
        done = len(completed) + i + 1
        pct = done / total * 100

        heading(f"[{done}/{total} — {pct:.0f}%] {library} / {key}")

        try:
            result = evaluate_spec(spec, council, library)
        except Exception as e:
            status(f"{C.RED}Error evaluating {key}: {e}{C.RESET}")
            result = {"dimensions": {}, "avg": None, "verdict": "ERROR", "reason": str(e), "hard_gate_failures": []}

        results[key] = result
        completed.append(key)

        col = C.GREEN if result["verdict"] == "LOCKED" else C.RED
        status(f"{col}{result['verdict']}{C.RESET} — {result['reason']}")

        if (i + 1) % 10 == 0:
            save_state(domain_dir, results, completed)

        time.sleep(0.3)

    if interrupted:
        save_state(domain_dir, results, completed)
        print(f"\n{C.YELLOW}Resume with: --domain {domain_key} --resume{C.RESET}")
        return results

    # Final report
    total_done = len(results)
    locked = sum(1 for r in results.values() if r["verdict"] == "LOCKED")
    rejected = total_done - locked
    avgs = [r["avg"] for r in results.values() if r.get("avg")]
    overall_avg = sum(avgs) / len(avgs) if avgs else 0.0

    heading(f"{library} — Complete")
    print(f"  {C.BOLD}Evaluated:{C.RESET}  {total_done}")
    print(f"  {C.BOLD}Locked:{C.RESET}     {C.GREEN}{locked}{C.RESET}/{total_done}")
    print(f"  {C.BOLD}Rejected:{C.RESET}   {C.RED}{rejected}{C.RESET}/{total_done}")
    print(f"  {C.BOLD}Average:{C.RESET}    {overall_avg:.2f}/5")
    print()

    write_report(domain_dir, library, results, council)
    clear_state(domain_dir)

    return results

# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="un*.it Domain Council Runner — evaluates primitive specs against domain-native councils"
    )
    parser.add_argument(
        "--domain",
        required=True,
        choices=list(DOMAINS.keys()) + ["all"],
        help="Domain to evaluate, or 'all' for every domain"
    )
    parser.add_argument("--level", type=int, help="Filter to a specific level (0-9)")
    parser.add_argument("--primitive", type=str, help="Filter to a specific primitive name")
    parser.add_argument("--auto", action="store_true", help="Non-interactive mode")
    parser.add_argument("--resume", action="store_true", help="Resume from saved state")
    parser.add_argument("--dry-run", action="store_true", help="Discover specs but do not call API")
    args = parser.parse_args()

    if args.dry_run:
        domains = [args.domain] if args.domain != "all" else list(DOMAINS.keys())
        for d in domains:
            cfg = DOMAINS[d]
            domain_dir = REPO / cfg["dir"]
            specs = discover_specs(domain_dir, level_filter=args.level, primitive_filter=args.primitive)
            council = load_council(domain_dir)
            print(f"\n{C.BOLD}{cfg['library']}{C.RESET}")
            print(f"  Dimensions: {', '.join(council['dimensions'].keys())}")
            print(f"  Hard gates: {', '.join(sorted(council['hard_gates'])) or 'none'}")
            print(f"  Specs found: {len(specs)}")
            for s in specs[:5]:
                print(f"    {s['level_name']}/{s['primitive']}")
            if len(specs) > 5:
                print(f"    ... and {len(specs) - 5} more")
        return

    _init_api()

    domains_to_run = list(DOMAINS.keys()) if args.domain == "all" else [args.domain]

    all_results = {}
    for domain_key in domains_to_run:
        results = run_domain(
            domain_key,
            level_filter=args.level,
            primitive_filter=args.primitive,
            auto=args.auto,
            resume=args.resume,
        )
        all_results[domain_key] = results

    if args.domain == "all":
        heading("Full Family Summary")
        total_locked = 0
        total_all = 0
        for domain_key, results in all_results.items():
            lib = DOMAINS[domain_key]["library"]
            locked = sum(1 for r in results.values() if r.get("verdict") == "LOCKED")
            total = len(results)
            total_locked += locked
            total_all += total
            col = C.GREEN if locked == total else C.YELLOW
            print(f"  {lib:<20} {col}{locked}/{total} locked{C.RESET}")
        print()
        pct = total_locked / total_all * 100 if total_all else 0
        print(f"  {C.BOLD}Total: {total_locked}/{total_all} locked ({pct:.0f}%){C.RESET}")

    print(f"\n{C.GREEN}{C.BOLD}Done.{C.RESET}\n")

if __name__ == "__main__":
    main()
