---
reviewed: 2026-11-23
---

# Join — Reasoning Pattern

## Pattern
Combine multiple parallel results into a single unified conclusion using a synthesis function.

## Structure
```
Given: [multiple results (typically from a split) + a combining function]
Apply: [feed all results into the combiner]
Yield: [a single synthesized output]
```

## When to Use
- When you've gathered multiple perspectives and need to converge on one answer
- When parallel analyses need to be reconciled
- When a decision requires weighing inputs from multiple sources
- After any fan-out reasoning (split), join brings the threads back together

## How It Works
1. Receive the collection of results from parallel analyses
2. Apply the combining function, which has access to all results simultaneously
3. The combiner synthesizes — it doesn't just pick a winner; it creates something new from all inputs
4. Return the unified result

## Example
After a split evaluation of a job candidate (technical skills: strong, cultural fit: moderate, experience: junior), the join function synthesizes: "Strong technical foundation with growth potential; recommend hire with structured mentorship plan." No single evaluation produced this conclusion — it emerged from combining all three. The join is where insight lives.

## Failure Modes
- Picking one result and ignoring the others (that's select, not join)
- Averaging when you should be synthesizing — the mean of good and bad is mediocre, not insightful
- Giving all inputs equal weight when some are more reliable or relevant
- Joining prematurely before all parallel analyses are complete

## Composes With
- **split**: Split fans out; join fans in — they're natural partners
- **reduce**: Join combines a fixed set of results; reduce accumulates a variable-length collection
- **pipe**: Join is the convergence stage after a split stage in a pipeline
- **guard**: Validate the joined result before passing it downstream

## Concurrent & Async Execution
Join is the synchronization point for concurrent operations. Its behavioral contract changes depending on whether inputs can arrive at different times:

- **Synchronous join**: All inputs are already available. Apply the combining function immediately. No waiting.
- **Async join (wait-for-all)**: Inputs arrive at different times from concurrent operations. Wait until every input has arrived before invoking the combiner. The join does not begin until the last input lands — this is the fundamental difference from race, which begins as soon as the first arrives.
- **Ordering**: Join does not impose an order on when inputs arrive, but the combining function receives all inputs in a defined, stable order — typically the order they were declared, not the order they completed.

A join that times out before all inputs arrive is a partial join — explicitly not the same as a full join. Partial results should be surfaced as incomplete, not silently passed to the combiner. If partial joining is needed, compose join with timeout and handle the incomplete case explicitly.

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` (`join_*`) on a model; implementations are tested against them.
- **After splitting work into lines, the combining step sees one answer per line, in the order the lines were listed.**
- **Combining by "keep them all as they are" loses nothing**: it gives back what the split produced.
- **Summing up one by one is one way of combining.**
- **If one of the lines failed, there is nothing to combine**: the failure passes through and the combining step is never reached.
- **Check you have all the answers before combining.** A missing answer must stop the step, not be filled in silently.

## Antidote
**split** — When joining collapses too aggressively into one answer, split reopens the analysis to multiple perspectives you may have lost.
