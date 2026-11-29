---
reviewed: 2026-03-27
---

# Evolver — Reasoning Pattern

## Pattern
Improve a reasoning approach through controlled experimentation — test a variant against the current approach, measure the difference, adopt the winner, and track which improvement strategies work over time.

## Structure
```
Given: [a current reasoning approach and a hypothesis for improving it]
Apply: [run a controlled experiment comparing the current approach against the variant]
Yield: [evidence-based adoption of the better approach, with regression checks]
```

## When to Use
- When you have a working reasoning approach but suspect it can be improved
- When you want to validate improvements rigorously rather than assuming they help
- When you need to guard against "improvements" that actually introduce regressions
- When building a track record of which kinds of changes tend to produce real gains

## How It Works
1. Establish the control — the current reasoning approach with its measured performance
2. Define the variant — the hypothesized improvement, applied to the same inputs
3. Run both, measure results using the same evaluation criteria
4. Compare: if the variant wins clearly, adopt it; if it's a tie or the control wins, keep the current approach
5. Check for regressions — even if the variant wins overall, did it degrade any specific capability?

## Example
A hiring manager currently evaluates candidates through unstructured interviews (control). Hypothesis: structured behavioral interviews will produce better hires. Experiment: run both formats for three months, measure new-hire performance at 6 months. Results — structured interviews score 0.82, unstructured score 0.65. But regression check reveals: for senior creative roles, unstructured performed better (0.9 vs 0.7). Decision: adopt structured interviews as default, but keep unstructured for creative roles. The evolver doesn't just find winners — it finds where each approach excels and regresses.

## Failure Modes
- Premature adoption — declaring a winner before enough evidence accumulates
- Ignoring regressions — adopting a variant that improves the average but destroys specific capabilities
- Hypothesis fixation — running experiments only to confirm what you already believe
- Evolution fatigue — changing approaches so frequently that nothing stabilizes long enough to work

## Composes With
- **council**: Use multi-lens evaluation as the measurement system for experiments
- **factory**: Generate variant approaches for testing
- **data-pipeline**: Process experimental results through systematic analysis

## Convergence & Safety Bounds
Evolver must converge — it cannot run indefinitely. Three mechanisms ensure this:

1. **Maximum generations**: Define a hard limit on how many improvement cycles can run before the current best approach is locked regardless of whether further improvement is theoretically possible.
2. **Improvement threshold**: If the performance delta between the current approach and the best candidate falls below a minimum threshold (e.g., < 0.5% improvement), evolution stops. Marginal improvements don't justify continued experimentation.
3. **Regression guard**: Before adopting any variant, verify it doesn't regress any capability that the current approach satisfies. A variant that gains on the aggregate but loses on any specific capability is not a safe adoption.

Without these bounds, evolver is a positive feedback loop: it will always find something to improve, and the system never stabilizes. Stability is a prerequisite for trust — a reasoning approach that's constantly changing cannot be relied upon.

## Antidote
**constant** — When constant evolution creates instability, sometimes the right move is to freeze the current approach and commit to it fully, gaining depth instead of breadth.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level6.lean` (`evolver_*`) on a model; implementations are tested against them.
- **A change wins only when it is clearly better,** by more than the margin; otherwise it is a tie.
- **Measure the change for what it does, not for having run.**
- **Name every part that got worse by more than the margin.**
- **Adopt a change only while its latest trial was a win.**
