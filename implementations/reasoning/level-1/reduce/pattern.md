---
reviewed: 2026-11-23
---

# Reduce — Reasoning Pattern

## Pattern
Synthesize a collection of items into a single conclusion by accumulating through a combining operation.

## Structure
```
Given: [a collection of items + a combining operation + an optional starting point]
Apply: [combine items one by one into an accumulating result]
Yield: [a single synthesized conclusion]
```

## When to Use
- When you have many data points and need one conclusion
- When summarizing: turning a discussion into a decision
- When aggregating evidence into a verdict
- When building consensus from individual perspectives

## How It Works
1. Start with an initial value (or the first item as the seed)
2. Take the next item and combine it with the accumulator using the combining operation
3. The result becomes the new accumulator
4. Repeat until all items are consumed
5. The final accumulator is your conclusion

## Example
A jury deliberates. The accumulator starts as "undecided." Each piece of evidence is combined: "Given what we've established so far, plus this new testimony, what do we now believe?" After processing all evidence, the accumulator is the verdict. No single piece of evidence IS the verdict — it emerged from the sequential accumulation.

## Failure Modes
- Order dependence: if combining the same evidence in a different order yields a different conclusion, your combining operation may be biased
- Losing the thread: after many accumulations, forgetting what early items contributed
- Premature convergence: letting the accumulator "settle" early and then rubber-stamping remaining items
- Using reduce when you need map: not every collection needs to become one thing

## Composes With
- **map**: Transform each item before reducing (map-reduce)
- **filter**: Reduce only the relevant items
- **pair**: Reduce can build pairs of (conclusion, confidence) at each step
- **identity**: Reduce with identity as the combiner yields the last item — a useful degenerate case

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` on a model; implementations are tested against them.
- **With a starting point, an empty collection gives the starting point back.** Without one, an empty collection has no answer, and a single item is the answer as it stands.
- **A collection in parts can be combined part by part**: combine the first part, then carry on from there.
- **Counting, transforming each item and keeping some items are all forms of combining.**
- **"No starting point" and "an empty starting point" are different things.** Say which you mean.

## Antidote
**split** — When reduce collapses too eagerly into one conclusion, split forces you to maintain multiple parallel conclusions before deciding.
