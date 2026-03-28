# Reasoning Implementation Improvements

Tracked improvements made on branch `enhance/reasoning-patterns`. Six areas addressed.

---

## 1. Async & Concurrency Sections

**Problem**: TypeScript and Python have async variants for several primitives (`mapAsync`, `tryCatchAsync`, `retryWithContext`, etc.) but the reasoning patterns made no mention of async semantics. Implementations were extending the spec silently.

**Files updated**: `map`, `retry`, `try-catch`, `timeout`, `race`, `join`, `defer`, `debounce`, `throttle`

**What was added** per pattern:

| Pattern | Section added | Key content |
|---------|--------------|-------------|
| `map` | Concurrent & Async Execution | Sequential vs concurrent map; ordering guarantee; fail-fast vs fail-tolerant |
| `retry` | Backoff Strategies + Cancellation & Context | Fixed/linear/exponential formulas; max cap; cancellation contract with timeout |
| `try-catch` | Error Model Variations + Async Execution | Exception/error-return/panic models; async application |
| `timeout` | Cancellation Contract | Two-part contract (timeout fires, operation must honor); scoping (total vs per-attempt) |
| `race` | Loser Cancellation + First-Finish vs First-Success | Cancellation requirement; two race variants |
| `join` | Concurrent & Async Execution | Wait-for-all semantics; ordering; partial join handling |
| `defer` | Lazy Evaluation & Async Scheduling | Commitment model; cancellation; ordering with multiple deferred tasks |
| `debounce` | Concurrent & Async Execution | Timer ownership; latest-value semantics; max wait cap; leading/trailing edge |
| `throttle` | Concurrent & Async Execution | Leading/trailing edge; dropped inputs; critical bypass mechanism |

---

## 2. level-neg3 Reasoning Patterns

**Problem**: TypeScript has proof files for `boolean-algebra`, `category-theory`, `lambda-calculus`, and `set-theory` at `level-neg3`. Reasoning had nothing — despite being the most natural home for mathematical foundations.

**Files created**:

| Pattern | Core concept | Key ops |
|---------|-------------|---------|
| `set-theory` | Collections, membership, containment | ∈, ⊆, ∪, ∩, \, complement |
| `boolean-algebra` | Binary logic, condition combination | AND, OR, NOT, XOR, implication; De Morgan's laws |
| `lambda-calculus` | Universal computation as function application | Abstraction, application, beta reduction, currying |
| `category-theory` | Structure and composition independent of content | Objects, morphisms, composition, functors, natural transformations |

Each pattern includes the standard sections (Pattern, Structure, When to Use, How It Works, Example, Failure Modes, Composes With, Antidote) and explicitly connects to the L0 primitives that implement them.

---

## 3. L6–L10 Safety & Convergence Specs

**Problem**: Self-modifying patterns (`evolver`, `factory`, `governor`, `genesis`, `federation`, `observer`, `discoverer`) described *what* they do but not *when they stop* or *what prevents runaway behavior*. The `council/reasoning/security.md` criteria called this out — but the patterns themselves didn't address it.

**Files updated**:

| Pattern | Section added | Key constraints |
|---------|--------------|-----------------|
| `evolver` | Convergence & Safety Bounds | Max generations; improvement threshold (< 0.5% = stop); regression guard before adoption |
| `factory` | Quality Gates & Termination | Pass condition; max attempts → "spec unachievable" report; threshold immutability |
| `genesis` | Resource Limits & Spawning Bounds | Gap confidence threshold; reuse-check-first rule; deprecation obligation on superseded capabilities |
| `federation` | Stability & Circuit Breaking | Cascade failure prevention; routing loop detection; circuit breaking (half-open → permanent); governance independence |
| `governor` | Stability Bounds & Anti-Oscillation | Bounded adjustment (±0.2 weights, ±0.1 thresholds); minimum evidence window; rollback capability; governor self-governance |
| `observer` | Observation Horizon & Bias Mitigation | Evidence decay window; minimum sample size; observer effect awareness; descriptive vs prescriptive boundary |
| `discoverer` | Confidence Thresholds & Over-Discovery Prevention | Confidence minimum; deduplication check; proposal rate limiting (K per cycle) |

---

## 4. Cross-Language Divergence Registry

**Problem**: Deliberate divergences between reasoning specs and language implementations existed only in the code. No document recorded *why* Go has 4 `try-catch` variants, or why Python's `map` has 11 helpers, or why Go has no `Result` type.

**File created**: `implementations/reasoning/LANGUAGE_NOTES.md`

Documents intentional divergences for:
- `map` — Python's 11 variants; TS async; Go's `MapSimple`
- `try-catch` — Go's 4 variants (error tuple, panic, plain, handler-returns-error); TS/Python async
- `retry` — Go's `RetryWithContext`; Python's named convenience variants
- `result` — Go's error tuple equivalence; TS discriminated union; Python dataclass
- `debounce / throttle` — Leading/trailing edge variants across languages
- `L6–L8` — Implementations extend specs with I/O, API calls, state persistence (by design)
- `level-neg3` — TypeScript-only currently; reasoning now has all 4

---

## 5. Recipes Library Expansion

**Problem**: Only 2 recipes existed (`is-this-startup-idea-good`, `should-i-quit-my-job`). Recipes are the "tests" for the reasoning layer — they prove primitives compose correctly in real scenarios.

**Files created** in `examples/reasoning-recipes/`:

| Recipe | Primitives used | Scenario |
|--------|----------------|----------|
| `how-to-debug-a-production-incident.md` | `pipe(timeout, split, map, race, try-catch, reduce, tap, result)` | Production system down; 30-minute investigation budget; parallel hypothesis tracks |
| `should-i-hire-this-candidate.md` | `pipe(guard, clone, split, map, reduce, circuit-breaker, result)` | Post-interview hire/no-hire decision with weighted scoring and anti-pattern detection |
| `build-vs-buy-vs-partner.md` | `pipe(identity, split, map, reduce, fallback, result)` | Capability acquisition decision across three paths with explicit trade-off narrative |

Each recipe follows the same format: primitive chain stated upfront, step-by-step walkthrough with code-style pseudocode, key insight at the end.

---

## 6. Pattern Freshness Tracking

**Problem**: No mechanism to detect when reasoning patterns drift out of sync with code implementations. As the codebase evolves, patterns can become stale with no visibility.

**Files created**:

- `scripts/check_reasoning_freshness.py` — CLI tool that scans all `pattern.md` files for a `reviewed: YYYY-MM-DD` frontmatter field and reports missing or stale entries
- `implementations/reasoning/FRESHNESS.md` — Documents the frontmatter spec, CLI usage, review triggers, and freshness SLAs by level tier

**Frontmatter format**:
```markdown
---
reviewed: 2026-03-27
---

# PatternName — Reasoning Pattern
...
```

**CLI usage**:
```bash
# Patterns with no reviewed date
python3 scripts/check_reasoning_freshness.py --missing-only

# Patterns not reviewed since a cutoff
python3 scripts/check_reasoning_freshness.py --before 2025-01-01
```

**SLA by tier**:
- L0–L2 (stable): annual review
- L3–L5 (moderate change): semi-annual
- L6–L10 (actively evolving): quarterly

---

## Summary

| Area | Files changed | Net new files |
|------|--------------|---------------|
| Async sections (L1) | 9 modified | 0 |
| level-neg3 patterns | 0 | 4 |
| L6–L8 safety specs | 7 modified | 0 |
| Language notes | 0 | 1 |
| Recipes | 0 | 3 |
| Freshness tracking | 0 | 2 |
| **Total** | **16 modified** | **10 new** |

---

## 7. L9/L10 Safety & Interpretation Bounds

**Problem**: Levels 9 and 10 had no safety or convergence constraints. L10 in particular (`empathy`, `narrative`) deals with modeling user minds and constructing stories — the highest-risk layer for misrepresentation.

**Files updated**: `synthesizer`, `philosopher`, `transcender`, `mirror`, `empathy`, `narrative`

| Pattern | Section added | Key constraint |
|---------|--------------|----------------|
| `synthesizer` | Validity Bounds & False Isomorphism Prevention | Confidence tiers (high/medium/low); prediction requirement; domain integrity check |
| `philosopher` | Scope Limits & Paralysis Prevention | Question budget (10–15); actionability filter (load-bearing/interesting/decorative); simulation depth limit (3 levels) |
| `transcender` | Decomposition Validity & Circular Dependency Detection | Cycle detection; emergence vs composition distinction; max 6–7 layers |
| `mirror` | Non-Interference & Data Integrity | Read-only contract; append-only journal; scope defined at attach time |
| `empathy` | Model Validity & Manipulation Prevention | Observation-only inference; confidence decay; consent and use boundary |
| `narrative` | Narrative Fidelity & Interpretation Bounds | Event primacy; alternative narrative test; destination humility |

---

## 8. SCENARIOS.md — Behavioral Specs

**Problem**: No behavioral test specifications for reasoning patterns. SCENARIOS.md files serve as holdout test cases — what any implementation must satisfy, independent of language.

**Files created** (10 initial, covering highest-impact patterns):
`identity` (5), `compose` (6), `map` (7), `retry` (7), `try-catch` (7), `timeout` (6), `race` (7), `result` (7), `factory` (6), `governor` (6)

Full SCENARIOS.md coverage across all 84 primitives added in subsequent work.

---

## 9. Pattern Freshness Backfill

All 94 existing `pattern.md` files backfilled with `reviewed: 2026-03-27` frontmatter so `check_reasoning_freshness.py` has a baseline to compare against.

---

## 10. README Updates

- Languages: 3 → 4 (TypeScript, Python, Go, **Reasoning**)
- Total implementations: 252 → 336
- Levels: 9 (L0–L8) → 11 (L-3 to L10)
- Reasoning row added to language table and Language-Native Patterns section
- All `LOCKED` annotations updated to include Reasoning

---

## 11. Script Infrastructure

| Script | Purpose |
|--------|---------|
| `scripts/lint_reasoning_patterns.py` | Schema linter — validates required sections, frontmatter, Given/Apply/Yield, empty section detection |
| `scripts/check_reasoning_freshness.py` | Audits `reviewed:` frontmatter dates; reports missing or stale patterns by cutoff |
| `scripts/cross_verify.py --reasoning` | New flag: checks reasoning pattern coverage vs all code-language primitives |
| `.github/workflows/reasoning-quality.yml` | CI: runs linter, freshness check, coverage report, and all level-neg3 proofs on every push |

---

## 12. level-neg3 — Python and Go

Python proof files (4): `boolean_algebra_proof.py`, `lambda_calculus_proof.py`, `set_theory_proof.py`, `category_theory_proof.py`

Go proof test files (4): `boolean_algebra_proof_test.go`, `set_theory_proof_test.go`, `lambda_calculus_proof_test.go`, `category_theory_proof_test.go`

All proofs are self-contained executables/test files that verify mathematical laws exhaustively. Go uses `go test`, Python uses direct script execution.

---

## Updated Summary

| Area | Files changed | Net new files |
|------|--------------|---------------|
| Async sections (L1) | 9 modified | 0 |
| level-neg3 reasoning patterns | 0 | 4 |
| L6–L8 safety specs | 7 modified | 0 |
| Language notes | 0 | 1 |
| Recipes (L0–L4) | 0 | 3 |
| Freshness tracking | 0 | 2 |
| L9/L10 safety specs | 6 modified | 0 |
| SCENARIOS.md (full coverage) | 0 | 84 |
| Frontmatter backfill | 94 modified | 0 |
| README | 1 modified | 0 |
| Script infrastructure | 2 modified | 3 new |
| CI workflow | 0 | 1 |
| level-neg3 Python | 0 | 4 |
| level-neg3 Go | 0 | 4 |
| Recipes (L5–L8) | 0 | 2 |
| **Total** | **119 modified** | **108 new** |
