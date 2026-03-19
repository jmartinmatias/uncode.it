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

## Antidote
**split** — When joining collapses too aggressively into one answer, split reopens the analysis to multiple perspectives you may have lost.
