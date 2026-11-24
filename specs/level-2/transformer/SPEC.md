# transformer — Data Transformation Pipelines

## Purpose
Composable data transformers that chain naturally via pipe, enabling readable ETL and data processing.

## Core Operations

#### `transform(input, fn) → output`
Apply transformation function.
```
transform(data, parseJSON) → parsed
```

#### `pipe(value, ...fns) → result`
Apply transformers sequentially (already in Level 1, compose here).
```
pipe(data, parse, validate, enrich) → enriched
```

#### `batch(data, size, batchFn) → list`
Transform in batches.
```
batch([1..100], 10, processBatch) → [results]
```

#### `parallel(data, transformFn, concurrency) → list`
Transform with concurrency limit.
```
parallel(items, expensiveTransform, 4) → transformed
```

#### `map(transformer, fn) → transformer`
Compose transformers.
```
map(parseJSON, validate) → combined
```

#### `chainable` 
Transformers support method chaining naturally.

## Holdout Scenarios

1. Simple transforms
2. Chained transformations
3. Error propagation
4. Empty input
5. Large datasets
6. Parallel batching
7. Null/undefined handling
8. Type preservation


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`transformer_*` in `proofs/lean/Uncode/Level2.lean`): a transformer is a row of steps over a list of items, where a step changes each item, keeps some, or only looks. The code is tested against these rules, not proved. Work on several items at once (`parallel`) is outside the model; its two rules (results in the order of the input, never more at once than allowed) are tested, not proved.

- **A transformer with no steps gives back what it was given.**
- **Steps chain.** Running two rows one after the other is running them joined, so adding a step never changes what the steps before it do.
- **Two maps in a row are one map with both changes. Two filters are one filter that asks for both.** A map followed by a filter is a filter on the changed value followed by the map (taken from the iterator brick).
- **Looking changes nothing.** A `tap` can be taken out and the result is the same, and it sees the items as they are at its place in the row.
- **No step adds items.** What comes out is never longer than what went in.
- **A map followed by a final combining step is one combining step.**
- **Working in batches gives the same as working on everything at once**, whatever the batch size, when the work is done item by item (taken from the batch brick: the chunks lose nothing).

### The scenarios describe a different shape
This file gives functions: `transform`, `pipe`, `batch`, `parallel`, `map`. SCENARIOS.md gives a builder: `transformer().map(...).filter(...).reduce(...).tap(...).build()`. TypeScript built only the builder. Python built this file's functions and a chainable of its own. Go built the builder, `Transform`, `Pipe` and `Batch`, and no `parallel`.

### Fixed (each was reproduced before the fix)
- **TypeScript and Go: a `tap` could change what flowed on.** It was handed the working list itself, so a tap that sorted or wrote into it changed the result, and in TypeScript the caller's own input as well. A tap now gets a copy.
- **Go: a batch function that appended to its chunk overwrote the caller's data**, the fault the batch brick had. Each chunk is now a copy.
- **Python: `parallel` reported a failure two ways.** With few items the work's own error came out; with many, a `TransformationError`. It is now a `TransformationError` at any size.
- **Python: `parallel_async` with a limit of zero waited for ever.** Zero or less is now refused, as `parallel` already did.
- **Python: `parallel_async` refused a plain function.** It takes both kinds now.
- **Python: two chainables built from one read-once source ate each other's data.** The second to run got nothing. Such a source is now read once and kept.
- **Python: a batch size below 1 gave an empty result without a word** in `chainable(...).batch` and `batch_parallel`, losing every item. It is now refused.
- **Python: `chainable(...).reduce` ignored a starting value of `None` given on purpose.**

### Still different between languages, not changed
- **`parallel` exists only in Python.** TypeScript has none of this file's functions; Go has no `parallel` and no `map` of transformers.
- **TypeScript's `map` and `filter` steps hand the position to the function**, as its built-in ones do, so the trap with number parsing remains (as at level 1).
- **Go's `Reduce` gives a list of one item**, because its transformer keeps one type throughout.
- **After a failure in Go's `Batch`, the results so far come back with the error;** Python raises and gives nothing.

Rust holds the row of steps and reuses its batch module for batches, as the proofs do; lunna holds the model.
