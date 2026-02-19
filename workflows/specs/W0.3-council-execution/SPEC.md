# WORKFLOW SPEC: W0.3 Council Execution

## Purpose
How the 5 council agents evaluate builder output.

## Forks

### Fork A: Full Parallel (baseline)
- All 5 agents run independently, same input, no shared context
- Fastest wall-clock time
- No cross-contamination of opinions

### Fork B: Sequential Chain
- Correctness → Performance → Security → Elegance → Composability
- Each sees previous agents' feedback
- Hypothesis: later agents build on earlier insights, deeper analysis
- Risk: herding effect (everyone agrees with first agent)

### Fork C: Hybrid (3+2)
- Phase 1 (parallel): Correctness + Performance + Security
- Phase 2 (sequential): Elegance + Composability see Phase 1 results
- Hypothesis: hard checks first (correct? fast? safe?), then soft checks informed by hard results
- Balance: some independence, some cross-pollination

### Fork D: Weighted Council
- All parallel, but composability score counts 2x at Level 0
- Rationale: Level 0 amino acids exist ONLY to be composed. Composability is their primary virtue.
- At Level 1: weight shifts toward correctness
- At Level 2+: equal weights

## Compound Test
Build the SAME amino acid with each fork. Then attempt Level 1 molecule using each result.
- Which council fork produces code that composes most cleanly at Level 1?
- That's the winner, regardless of individual metrics.
