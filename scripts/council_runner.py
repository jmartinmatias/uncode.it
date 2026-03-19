#!/usr/bin/env python3
"""
uncode.it Council Runner v3
- Language-native councils (council/typescript/, council/python/, council/go/)
- Evaluate-fix loop: iterates until 5.0/5.0 (max 3 rounds per primitive)
- Delta report: shows initial → final scores
"""

import os, json, time, re, subprocess, sys
from pathlib import Path
from datetime import datetime

REPO = Path(os.environ.get("REPO", Path(__file__).parent.parent)).resolve()
OUT_DIR = REPO / "council-scores"
OUT_DIR.mkdir(exist_ok=True)

API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
if not API_KEY:
    for f in [Path.home()/".config/anthropic/api_key",
              Path.home()/"Projects/claude-navigator/.env.local"]:
        if f.exists():
            for line in f.read_text().splitlines():
                if "ANTHROPIC_API_KEY" in line:
                    API_KEY = line.split("=",1)[1].strip()
                    break
            if API_KEY: break

if not API_KEY:
    sys.exit("ERROR: ANTHROPIC_API_KEY not found")

try:
    import anthropic
except ImportError:
    subprocess.check_call([sys.executable,"-m","pip","install","anthropic","-q"])
    import anthropic

client = anthropic.Anthropic(api_key=API_KEY)

# ── Primitive map ─────────────────────────────────────────────────────────────

LEVELS = {
    0: ["identity","constant","compose","apply","partial","flip","tap","memoize","curry","noop",
        "not","and","or","equals","compare","clone","is-type","pair","nothing"],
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
LANGUAGES = {"typescript":[0,1,2,3,4,5,6,7,8,9,10], "python":[0,1,2,3,4,5,6,7,8,9,10], "go":[0,1,2,3,4,5,6,7,8,9,10], "reasoning":[0,1,2,3,4,5,6,7,8,9,10]}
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

# ── API helpers ───────────────────────────────────────────────────────────────

def call_api(prompt, max_tokens=600):
    for attempt in range(2):
        try:
            msg = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=max_tokens,
                messages=[{"role":"user","content":prompt}]
            )
            return msg.content[0].text
        except Exception as e:
            if attempt == 0: time.sleep(2)
            else: raise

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

def evaluate_dim(lang, level, name, dim, impl_text, test_text, spec_text):
    council = read_council(lang, dim)
    prompt = EVAL_PROMPT.format(
        council_rules=council,
        spec=spec_text[:2000],
        test=test_text[:4000] if test_text else "(no test file found)",
        impl=impl_text[:8000],
        lang=lang,
        dim=dim,
    )
    raw = call_api(prompt, max_tokens=800)
    score = parse_score(raw, dim)
    issues = parse_issues(raw)
    return score, issues, raw

def evaluate_all(lang, level, name, impl_text, test_text, spec_text):
    scores = {}
    issues = {}
    for dim in DIMS:
        try:
            s, iss, _ = evaluate_dim(lang, level, name, dim, impl_text, test_text, spec_text)
        except Exception as e:
            print(f"    ⚠️  {dim} eval failed: {e}")
            s, iss = None, ""
        scores[dim] = s
        issues[dim] = iss
        time.sleep(0.3)
    valid = [v for v in scores.values() if v is not None]
    avg = sum(valid) / len(valid) if valid else 0.0
    return scores, issues, avg

def fix_impl(lang, level, name, dim, impl_text, issues_text, spec_text):
    prompt = FIX_PROMPT.format(
        lang=lang, dim=dim, issues=issues_text,
        spec=spec_text[:1500], impl=impl_text[:4000]
    )
    return call_api(prompt, max_tokens=4000)

# ── Main loop ─────────────────────────────────────────────────────────────────

def process(lang, level, name):
    impl_path = find_impl_path(lang, level, name)
    if not impl_path:
        print(f"    ⚠️  skip — no impl")
        return None
    test = find_test(lang, level, name)
    spec = find_spec(level, name)
    impl = impl_path.read_text()

    initial_scores = None
    current_impl = impl
    rounds = 0
    final_scores = None
    final_avg = None

    for rnd in range(1, 4):  # max 3 rounds
        rounds = rnd
        scores, issues, avg = evaluate_all(lang, level, name, current_impl, test, spec)
        if initial_scores is None:
            initial_scores = scores.copy()
        final_scores = scores
        final_avg = avg

        below = {d: (scores[d], issues[d]) for d in DIMS if (scores[d] or 0) < 5.0}
        verdict = "✅" if not below else f"🔧 ({len(below)} dims)"
        print(f"    R{rnd}: avg={avg:.2f} {verdict}")

        if not below:
            break

        # Fix the worst dimension first
        worst_dim = min(below, key=lambda d: below[d][0] or 0)
        worst_score, worst_issues = below[worst_dim]
        if not worst_issues.strip():
            break  # no actionable issues
        print(f"    Fixing {worst_dim} ({worst_score}→5.0)...")
        fixed = fix_impl(lang, level, name, worst_dim, current_impl, worst_issues, spec)
        if fixed and len(fixed) > 50:
            current_impl = fixed
        time.sleep(0.3)

    # Write back if improved
    if current_impl != impl:
        impl_path.write_text(current_impl)
        print(f"    ✏️  implementation updated")

    return {
        "initial": initial_scores,
        "final": final_scores,
        "avg": round(final_avg, 2) if final_avg else None,
        "rounds": rounds,
        "verdict": "PASS" if all((v or 0) >= 4.5 for v in final_scores.values()) else "FAIL"
    }

def main():
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit")+1])

    lang_filter = None
    if "--lang" in sys.argv:
        lang_filter = sys.argv[sys.argv.index("--lang")+1]

    results = {}
    total = passed = fixed_count = 0
    score_sum = 0.0

    # L3 first, then L0→L2, then L4→L7
    run_order = []
    for level in [3, 0, 1, 2, 4, 5, 6, 7]:
        for lang, levels in LANGUAGES.items():
            if lang_filter and lang != lang_filter: continue
            if level in levels:
                for name in LEVELS[level]:
                    run_order.append((lang, level, name))

    for lang, level, name in run_order:
        if limit and total >= limit: break
        key = f"{lang}/L{level}/{name}"
        print(f"  📊 {key}")
        r = process(lang, level, name)
        results[key] = r
        total += 1
        if r:
            if r["verdict"] == "PASS": passed += 1
            if r["avg"]: score_sum += r["avg"]
            if r["rounds"] > 1: fixed_count += 1
        time.sleep(0.3)

    avg = score_sum / total if total else 0

    # ── REPORT.md ──────────────────────────────────────────────────────────────
    lines = [
        "# Council Scores — uncode.it\n",
        f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC  \n",
        "## Summary\n",
        f"- Evaluated: {total}",
        f"- Passed (avg ≥ 4.5): {passed}/{total}",
        f"- Needed fixes: {fixed_count}",
        f"- Overall average: {avg:.2f}/5\n",
        "## Results\n",
        "| Primitive | Lang | L | Correct | Perf | Sec | Elegant | Compose | Avg | Rounds |",
        "|-----------|------|---|---------|------|-----|---------|---------|-----|--------|",
    ]
    for (lang, level, name), r in [(k.split("/"), results[k]) for k in results]:
        lang, level, name = lang, level, name  # unpack from split
    # Better iteration:
    for key, r in results.items():
        parts = key.split("/")
        lang_k = parts[0]
        level_k = parts[1][1:]  # strip 'L'
        name_k = parts[2]
        if r:
            f = r["final"]
            def fmt(d):
                i = (r["initial"] or {}).get(d)
                fi = f.get(d)
                if i and fi and i < fi: return f"{i}→{fi}"
                return str(fi) if fi else "?"
            rounds_str = "✅" if r['rounds'] == 1 else f"🔧×{r['rounds']}"
            row = (f"| {name_k} | {lang_k} | {level_k} | {fmt('correctness')} | {fmt('performance')} | "
                   f"{fmt('security')} | {fmt('elegance')} | {fmt('composability')} | "
                   f"**{r['avg']}** | {rounds_str} |")
        else:
            row = f"| {name_k} | {lang_k} | {level_k} | — | — | — | — | — | — | ⚠️ |"
        lines.append(row)

    (OUT_DIR/"REPORT.md").write_text("\n".join(lines))
    (OUT_DIR/"scores.json").write_text(json.dumps({
        "generated": datetime.utcnow().isoformat()+"Z",
        "summary": {"total":total,"passed":passed,"fixed":fixed_count,"avg":round(avg,3)},
        "results": results
    }, indent=2))

    print(f"\n✅ Done — {total} evaluated, {passed} passed, {fixed_count} needed fixes, avg {avg:.2f}/5")

    subprocess.run([
        "openclaw","system","event",
        "--text", f"COUNCIL COMPLETE: {passed}/{total} PASS, avg {avg:.2f}/5, {fixed_count} primitives fixed. Delta in council-scores/REPORT.md",
        "--mode","now"
    ], capture_output=True)

    # Commit everything
    os.chdir(REPO)
    subprocess.run(["git","add","council/","implementations/","council-scores/","scripts/"], capture_output=True)
    subprocess.run(["git","commit","-m",
        f"eval: Language-native council — {passed}/{total} PASS, avg {avg:.2f}/5, {fixed_count} fixed ✅"],
        capture_output=True)
    subprocess.run(["git","push"], capture_output=True)
    print("Committed and pushed.")

if __name__ == "__main__":
    main()
