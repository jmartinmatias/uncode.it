# Factory Orchestrator — Operating Manual

## How to Run a Factory Build

The factory is invoked manually or via cron. It takes a spec directory and produces working software.

### Manual Trigger
Send Nestor: "Factory build [spec-name]"
Example: "Factory build solana-wallet-monitor"

### Cron Trigger
The skill-factory cron (Wed/Sat 03:30) auto-picks from the build queue.

## Pipeline Stages

### Stage 1: Planner
- Reads: SPEC.md + CONSTRAINTS.md (NOT SCENARIOS.md)
- Produces: Implementation plan (files to create, approach, dependencies)
- Model: Sonnet, 90s timeout

### Stage 2: Builder
- Reads: SPEC.md + CONSTRAINTS.md + Planner output
- Produces: All code files (skill structure)
- Model: Sonnet, 180s timeout
- ⚠️ MUST NOT see SCENARIOS.md

### Stage 3: Internal Tester
- Reads: Builder output files
- Tests: Syntax check, security scan, dry-run where safe
- Produces: PASS/FAIL per file + issues list
- Model: Sonnet, 90s timeout

### Stage 4: Scenario Runner
- Reads: SCENARIOS.md + built software
- Runs: Each scenario against the built software
- Produces: Pass/fail per scenario + evidence
- Model: Sonnet, 120s timeout
- This is the HOLDOUT evaluation — the real test

### Stage 5: Verdict
- If all scenarios pass: write files, update registry, alert JL
- If scenarios fail: send failure summary to Builder (WITHOUT showing scenarios), retry once
- If retry fails: log, alert JL with partial results

## Isolation Rules

| File | Planner | Builder | Int. Tester | Scenario Runner |
|------|---------|---------|-------------|-----------------|
| SPEC.md | ✅ Read | ✅ Read | ❌ | ✅ Read |
| CONSTRAINTS.md | ✅ Read | ✅ Read | ✅ Read | ✅ Read |
| SCENARIOS.md | ❌ | ❌ NEVER | ❌ | ✅ Read |
| Built code | ❌ | ✅ Write | ✅ Read | ✅ Execute |

This isolation is the entire point. The builder can't game the scenarios.
