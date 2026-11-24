---
reviewed: 2026-11-24
---

# Batch — Reasoning Pattern

## Pattern
Grouping similar problems for collective processing rather than handling each one individually.

## Structure
```
Given: Many similar items or problems that need the same type of processing
Apply: Group them into right-sized batches and process each batch as a unit
Yield: Efficient throughput by amortizing setup costs and enabling group-level insights
```

## When to Use
- When you have many similar tasks and per-task overhead is significant
- When context-switching between different types of work is expensive
- When processing items together reveals patterns invisible in isolation
- When you need to balance throughput against responsiveness

## How It Works
1. Collect items until you have a batch-sized group (or a time window closes)
2. Process the batch as a unit — shared context, one setup cost
3. Handle remainders: the last batch may be smaller than the batch size
4. Return results aligned to inputs — each item gets its result even though processing was grouped

## Example
You're a teacher grading 60 student essays.

- **Without batching:** Grade essay 1 completely, then essay 2, then essay 3. Each time you re-establish grading criteria from scratch.
- **With batching:** Read all 60 essays quickly, group them into quality tiers (batch by similarity). Grade all the "strong" essays together, then all the "needs work" essays together. Within each batch, your criteria are calibrated and consistent. You notice patterns across the batch ("everyone struggled with the third prompt") that you'd miss grading one at a time.

Batch size matters: batches of 5-10 essays are manageable. A batch of all 60 overwhelms. A batch of 1 is just individual grading with extra steps.

## Failure Modes
- Batch too large: overwhelms processing capacity, losing the benefit of grouping
- Batch too small: overhead of batching exceeds the overhead of individual processing
- Heterogeneous batching: grouping dissimilar items that don't benefit from shared processing
- Losing individual context: treating all items in a batch identically when they have important differences
- Starvation: waiting for a full batch when a partial batch should be processed now

## Composes With
- **Stream** — Streams provide the input; batching groups stream elements for processing
- **Pool** — Process batches using pooled resources
- **Map** — Apply the same transformation to every item in the batch
- **Scheduler** — Trigger batch processing on a schedule or when batch size is reached

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`batch_*`) about a model; implementations are tested against them.
- **Grouping loses nothing.** Put the groups back end to end and you have what you started with, in the same order.
- **No group is empty and none is over the limit.** Only the last may be short.
- **Nothing to group means no groups**, not one empty group to process.
- **One group at a time, stop at the first that fails.** Later groups are not touched, so you know exactly how far you got.
- **Results come back in the order of the groups**, whichever finished first.

## Antidote
Batching assumes items are similar enough to benefit from group processing. If each item is truly unique and requires deep individual attention (a medical diagnosis, a legal case), batching sacrifices quality for speed. Know when to process one at a time with full care.
