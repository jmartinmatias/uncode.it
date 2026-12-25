---
reviewed: 2026-11-23
---

# Map — Reasoning Pattern

## Pattern
Apply the same transformation to every item in a collection, preserving the structure while changing every element.

## Structure
```
Given: [a collection of items + a transformation]
Apply: [the transformation to each item independently]
Yield: [a new collection of the same size and structure, with every element transformed]
```

## When to Use
- When you have a list of things and need to process each one the same way
- When converting between representations (raw data to insights, observations to questions)
- When applying a consistent lens across diverse inputs
- When the operation is the same but the data varies

## How It Works
1. Define the transformation: what does it do to a single item?
2. Apply it to each item in the collection, independently
3. Collect all results in the same order as the inputs
4. The output collection has exactly the same number of elements as the input

## Example
You have 10 customer complaints. Map the operation "identify the root cause" across all 10. Each complaint is analyzed independently using the same methodology. The result: 10 root cause analyses. You haven't filtered or ranked — you've transformed each complaint into its root cause. The structure (10 items) is preserved; the content has changed.

## Failure Modes
- Letting results from one item influence the analysis of another (map should be independent per item)
- Using map when you need reduce (transforming each item when you actually need to aggregate)
- Assuming every item can be transformed the same way — some may need special handling (use select)
- Generating output without checking if the transformation was meaningful for each case

## Composes With
- **filter**: First map to transform, then filter to keep what matters (or vice versa)
- **reduce**: Map transforms each item; reduce aggregates the results
- **pipe**: Map is a stage in a pipeline — transform all, then pass the collection downstream
- **compose**: Map a composed transformation across a collection

## Concurrent & Async Execution
Map is inherently parallelizable: each item is transformed independently, so all transformations can run concurrently without coordination.

- **Sequential map**: Process items one at a time. Use when transformations have side effects that must not overlap, or when order of execution matters beyond order of output.
- **Concurrent map**: Dispatch all transformations simultaneously and collect results in input order. Use when transformations are pure and latency matters (e.g., parallel API calls, parallel analysis passes).
- **The result is always ordered by input position**, regardless of which transformation finishes first. Concurrent map is not race — it returns all results, not just the first.

When a transformation can fail, decide upfront: fail-fast (stop on first error) or fail-tolerant (collect all results including errors, then decide).

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` on a model; implementations are tested against them.
- **Same number of items, same order.** Each result sits where its source sat.
- **Each item is looked at exactly once.** No skipping, no doing one twice.
- **Applying "leave as it is" changes nothing; two passes in a row are one pass that does both.**
- **A collection in parts can be handled part by part** and the results joined.

## Antidote
**reduce** — When mapping produces a collection but you need a single answer, reduce collapses the mapped results into one conclusion.
