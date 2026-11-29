---
reviewed: 2026-03-27
---

# Factory — Reasoning Pattern

## Pattern
Systematically produce new reasoning capabilities by defining a specification, building candidate implementations, evaluating them against quality criteria, and locking in the ones that pass.

## Structure
```
Given: [a specification for a reasoning capability that doesn't yet exist]
Apply: [generate candidate approaches, evaluate each against quality thresholds, iterate until one passes]
Yield: [a validated, locked reasoning capability ready for use]
```

## When to Use
- When you need to create a new thinking tool rather than just using existing ones
- When the quality of a reasoning approach must be verified before it's trusted
- When you want to systematically try multiple approaches and keep the best one
- When building a library of validated reasoning patterns from specifications

## How It Works
1. Accept a specification — what should this reasoning capability do, and how will quality be measured?
2. Generate a candidate approach — a first attempt at meeting the spec
3. Evaluate the candidate against the quality threshold using defined criteria
4. If it passes, lock it — this approach is now trusted and ready for use
5. If it fails, retry with adjustments, incorporating feedback from the evaluation

## Example
A team needs a new decision framework for evaluating acquisitions. The factory process: Specification says the framework must handle financial analysis, cultural fit, and strategic alignment. Attempt 1 produces a weighted scorecard — but evaluation reveals it collapses all dimensions into a single number, losing nuance. Score: 0.4, threshold: 0.7. Attempt 2 produces a multi-lens assessment with separate scores per dimension and explicit trade-off documentation. Score: 0.85. Locked. The factory doesn't just create — it creates and validates, refusing to ship reasoning tools that don't meet the bar.

## Failure Modes
- Low thresholds — accepting mediocre reasoning capabilities because the bar is too easy to clear
- Infinite iteration — never locking because the threshold is unreachably high
- Specification drift — the spec changes during building, so evaluation becomes inconsistent
- Skipping evaluation — trusting that the generated approach works without actually testing it

## Composes With
- **council**: Use multi-lens evaluation to assess factory output quality
- **evolver**: Feed factory results into evolutionary improvement cycles
- **agent**: Use an agent to autonomously build reasoning capabilities to spec

## Quality Gates & Termination
Factory must terminate. Two conditions determine termination:

1. **Pass condition**: A candidate scores above the defined threshold on all evaluation dimensions. The factory locks this candidate and stops.
2. **Maximum attempts**: After a defined number of failed attempts, the factory stops and reports "spec unachievable" with the highest-scoring candidate seen. This is not failure — it is information. The spec may be too strict, the evaluation criteria inconsistent, or the problem fundamentally harder than expected.

The threshold is the factory's most critical parameter. Set it too low and you ship mediocre reasoning tools. Set it too high and the factory iterates forever or gives up on achievable goals. The threshold should be set once per quality level and never adjusted mid-build — adjusting thresholds to pass failing candidates defeats the purpose.

A candidate that passes on the fifth attempt is exactly as valid as one that passes on the first. The number of attempts is an efficiency concern, not a quality signal.

## Antidote
**identity** — When the factory's production process over-engineers a reasoning capability, sometimes the simplest, most direct approach — just looking at the thing — is the right answer.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level6.lean` (`factory_*`) on a model; implementations are tested against them.
- **What is done and accepted is not redone.**
- **Try a bounded number of times, and stop at the first good result.**
- **Call it failed only when every try was spent.**
- **Do not build on a floor that is not finished.**
