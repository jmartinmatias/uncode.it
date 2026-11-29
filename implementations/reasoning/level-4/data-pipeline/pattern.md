---
reviewed: 2026-03-27
---

# Data Pipeline — Reasoning Pattern

## Pattern
Process a stream of information through a sequence of transformation stages, handling errors at each stage without corrupting the overall flow.

## Structure
```
Given: [a collection of raw observations, facts, or data points]
Apply: [pass each through ordered stages of filtering, transformation, and synthesis]
Yield: [refined, structured output ready for use in decisions]
```

## When to Use
- When raw information needs multiple stages of processing before it becomes useful
- When you need to separate the stages of understanding: gathering, cleaning, interpreting, concluding
- When handling messy real-world input that requires systematic cleanup
- When the same data needs to be processed differently for different audiences

## How It Works
1. Define sources — where is the raw information coming from?
2. Define stages — what transformations must happen and in what order?
3. Feed each input through the stages sequentially
4. At each stage, handle errors according to policy: skip the bad input, quarantine it for review, or stop processing entirely
5. Collect the outputs and track what was processed, what failed, and why

## Example
A researcher reviews 50 papers on a topic. Stage 1 (filter): discard papers that aren't peer-reviewed — 40 remain. Stage 2 (extract): pull out key findings and methodology from each — 2 are too vague, quarantined for later. Stage 3 (normalize): convert all findings to comparable units and frameworks. Stage 4 (synthesize): identify patterns across the 38 clean results. The pipeline ensures no paper is double-counted, every rejection is tracked, and the final synthesis rests on clean data.

## Failure Modes
- Garbage in, garbage out — no amount of pipeline stages fixes fundamentally bad sources
- Over-filtering — removing legitimate outliers because they don't fit the expected pattern
- Stage coupling — when one stage's assumptions break another stage's logic
- Losing provenance — after many transformations, forgetting where the data originally came from

## Composes With
- **bug-detector**: Monitor each pipeline stage for anomalies
- **event-bus**: Emit events as data passes through stages so other processes can react
- **task-engine**: Orchestrate the pipeline stages as a formal workflow

## Antidote
**identity** — When over-processing obscures the original signal, stop transforming and look at the raw data directly.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level4.lean` (`dp_*`) on a model; implementations are tested against them.
- **Do the steps in their order,** and a step that rejects something ends it there.
- **Every item ends in one place:** done, failed or set aside, never two and never none.
- **When the rule is to stop at the first failure, stop:** nothing after it is touched.
- **The failure pile holds exactly what failed.**
- **Take each item in once.**
