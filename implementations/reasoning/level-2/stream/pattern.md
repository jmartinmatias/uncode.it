---
reviewed: 2026-11-24
---

# Stream — Reasoning Pattern

## Pattern
Processing a flow of observations one at a time, lazily, without needing to hold everything in mind at once.

## Structure
```
Given: A potentially unbounded sequence of observations, facts, or inputs
Apply: Process each element as it arrives, transforming or filtering without materializing the whole set
Yield: Conclusions drawn incrementally, consuming only what's needed
```

## When to Use
- When dealing with more information than you can hold in working memory simultaneously
- When you don't know in advance how much data you'll need to process
- When early results can inform whether you need to continue
- When observations arrive over time rather than all at once

## How It Works
1. Define the source: where observations come from and how to get the next one
2. Apply transformations lazily: map, filter, or combine without consuming everything
3. Take only what you need: stop processing once you have enough for a conclusion
4. Never force the full sequence: let the stream remain lazy until results are demanded

## Example
You're reading a long research paper to find whether it supports or contradicts your hypothesis.

- **Without stream-thinking:** Read the entire 40-page paper cover to cover, hold all points in mind, then form a judgment.
- **With stream-thinking:** Process section by section. Map each section to "supports / contradicts / irrelevant." Filter to only relevant sections. As soon as you have enough evidence (take), stop reading. You might reach a strong conclusion by page 12 and never need pages 13-40.

Another example: monitoring a conversation for when someone changes their mind. You don't replay the entire conversation history each time — you process each new statement as it arrives, updating your understanding incrementally.

## Failure Modes
- Premature consumption: forcing the entire stream into memory when you only needed the first few elements
- Infinite processing: forgetting to set a stopping condition on an unbounded stream
- Over-filtering: filtering so aggressively that no useful signal gets through
- Ignoring order: streams are ordered; shuffling or re-sorting defeats the purpose of incremental processing

## Composes With
- **Filter** — Remove irrelevant observations from the stream before processing
- **Map** — Transform each observation as it flows through
- **Reduce** — Accumulate stream elements into a running summary
- **Take/Batch** — Consume a fixed chunk from the stream for discrete analysis

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`stream_*`) about a model; implementations are tested against them.
- **Take what you asked for and look no further.** What lies beyond the part you read cannot change your answer.
- **Asking for more only adds at the end.** What you already read stays as it was.
- **Reading does not use the source up.** Whoever reads next starts at the beginning too.
- **A filter lets through only what passes, in the original order.** It invents nothing and reorders nothing.
- **A filter on an endless source may never finish.** Decide how far you are willing to look before you start.

## Antidote
Stream-thinking can become an excuse for shallow processing — skimming instead of deeply engaging. When a problem requires seeing the full picture before concluding (e.g., understanding a mathematical proof), don't force stream-style incremental processing. Some things need to be held whole.
