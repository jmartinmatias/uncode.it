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

## Antidote
**constant** — When constant evolution creates instability, sometimes the right move is to freeze the current approach and commit to it fully, gaining depth instead of breadth.
