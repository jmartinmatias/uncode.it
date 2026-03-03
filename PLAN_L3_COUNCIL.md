# Plan: L3 Council-Verified Rebuild
*Created: 2026-03-03 18:35 CET*

## Context
L3 implementations built earlier today scored 3.0–3.33/5 on language-native council.
These are not council-quality. Rebuilding from scratch with council embedded in the build loop.

## Objective
Every L3 primitive in TypeScript AND Python scores 5.0/5.0 across all 5 council dimensions:
correctness, performance, security, elegance, composability.

## Approach: Council-in-the-Loop
For each primitive:
1. Read SPEC.md deeply — understand the behavioral contract
2. Read language-specific council rules (council/typescript/*.md or council/python/*.md)
3. Build the implementation with council criteria actively in mind
4. Run council evaluation (5 dimensions via API)
5. Read scores + issues carefully
6. Fix each failing dimension
7. Re-evaluate — repeat until all 5 dimensions = 5.0/5.0
8. Commit the primitive, move to next

## Build Order (simpler → complex, both TS and PY for each before moving on)
1.  store         — key-value + undo + subscriptions (clearest spec)
2.  cache         — store + TTL + eviction
3.  queue         — FIFO with backpressure + drain
4.  router        — pattern matching + dispatch table
5.  middleware    — chain of responsibility, composable
6.  monitor       — metrics + health checks + emitter
7.  state-machine — FSM with guards/actions/context
8.  worker        — background processor + concurrency
9.  pipeline      — multi-stage + rollback + observability
10. api-client    — full HTTP client (most complex, built last)

## Per-Primitive Checklist
- [ ] Read specs/level-3/{name}/SPEC.md
- [ ] Read council/typescript/*.md (or python)
- [ ] Build implementation (TypeScript first, then Python)
- [ ] Council evaluation round 1
- [ ] Fix all issues identified
- [ ] Council evaluation round 2
- [ ] Fix remaining issues
- [ ] Council evaluation round 3 (if needed)
- [ ] Confirm 5.0/5.0 avg
- [ ] git commit "impl: L3 {name} (TS+PY) council-verified 5.0/5.0 ✅"
- [ ] Continue to next

## Quality Bar Per Dimension

### Correctness
- Full spec coverage (every interface method)
- All edge cases handled (null/undefined/None, empty inputs, boundary values)
- Error paths typed and explicit

### Performance
- O(1) or O(log n) where possible
- No unnecessary allocations in hot paths
- Async operations properly parallelized

### Security
- No mutation of caller input
- DoS vectors addressed (unbounded queues, recursion depth)
- Error messages don't leak internals

### Elegance
- Idiomatic to the language (not ported)
- Clean API surface, minimal exports
- Readable without comments

### Composability
- Returns typed results (Result<T,E>) not exceptions where composable
- Dependencies injected
- Pure core logic, side effects at edges

## Pacing
- 3-5 minutes per evaluation round
- 30 second pause between primitives
- No rushing — take the night (target: done by 06:00 CET)

## Council Script
scripts/council_runner.py handles evaluation.
Env: ANTHROPIC_API_KEY from ~/Projects/claude-navigator/.env.local

## Commit Pattern
Each primitive individually: "impl: L3 {name} (TS+PY) council-verified 5.0/5.0 ✅"
Final summary: "eval: L3 COMPLETE — 10/10 primitives, 5.0/5.0 council-verified ✅"

## Progress Tracking
Update this file as each primitive completes:
- [ ] store
- [ ] cache
- [ ] queue
- [ ] router
- [ ] middleware
- [ ] monitor
- [ ] state-machine
- [ ] worker
- [ ] pipeline
- [ ] api-client

## Notification
When all 10 primitives complete:
openclaw system event --text "L3 REBUILD COMPLETE: 10/10 at 5.0/5.0 council-verified. Delta report in council-scores/REPORT.md" --mode now
