# batch — Batching/Chunking Operations

## Core Operations

#### `batch(items, batchSize) → list<list>`
Split into chunks.
```
batch([1..10], 3) → [[1,2,3], [4,5,6], [7,8,9], [10]]
```

#### `batchBy(items, batchSize, processFn) → promise<list>`
Process in batches with concurrency control.
```
batchBy(items, 5, processItems) → batched results
```

#### `take(items, n) → list`
Take first n items.
```
take([1,2,3,4,5], 2) → [1, 2]
```

## Holdout Scenarios
1. Exact chunks
2. Remainder handling
3. Large datasets
4. Empty input
5. Single item


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`batch_*` and `take_is_the_start` in `proofs/lean/Uncode/Level2.lean`): a list, a size above zero, and work done one chunk at a time. The code is tested against these rules, not proved. Nothing here is about work on several chunks at once.

- **Nothing is lost.** The chunks put end to end are the list that went in: nothing dropped, added or moved.
- **No chunk is empty and none is larger than the size.** Every chunk but the last is full. The k-th chunk starts at item k × size.
- **The number of chunks is the length divided by the size, rounded up.** Nothing to cut gives no chunks, not one empty chunk. A list that fits is one chunk.
- **`take` gives the start of the list**, and never more than there is.
- **Work done one chunk at a time stops at the first chunk that fails.** Its error comes out, and no later chunk is worked on. The work only ever sees the chunks from the start, in order, none skipped.
- **When every chunk succeeds, the results are in chunk order.** This is `all` from the result brick, applied to each chunk's result (proved as a theorem, so batch stands on result here).

### The scenarios describe a different shape
This file gives `batch(items, size)`, `batchBy(items, size, fn)` and `take`. SCENARIOS.md gives `batch(fn, size, options)`: a function that returns a batching function, with a `concurrency` option and an `onBatch` progress callback, and results joined into one flat list. All three implementations built what this file describes. The curried shape, the concurrency limit and the progress callback exist in no language.

### Fixed (each was reproduced before the fix)
- **TypeScript: a size that is not a whole number gave wrong chunks.** `batch([1,2,3,4,5], NaN)` gave one empty chunk and lost every item; a size of 2.5 gave a chunk of three; 0.5 gave empty chunks. Such a size is now refused with an error. Infinity still means "all in one chunk".
- **TypeScript: a batch processor whose work failed on an automatic flush ended the program** as an unhandled rejection, and the items of that batch were gone without a trace. An automatic flush no longer throws into nowhere; the new `onError(error, items)` option is told. A flush you call yourself still rejects to you.
- **Go: appending to one chunk overwrote the caller's list and the next chunk**, because the chunks shared the list's memory. The same for `Take`. Chunks and the result of `Take` are now copies, as in TypeScript and Python.
- **Python: `batch_by` refused a plain function** with a TypeError; it took only async ones. It now takes both.

### Still different between languages, not changed
- **Unified on 24 Nov 2026, at the owner's word:** Python's `batch_by` now works one chunk at a time and stops at the first failure, as TypeScript and Go do and as the proved rule says. Before, it started every chunk at once and a failure did not stop the others. Two of its tests asserted the old behaviour and were changed. `batch_by(..., concurrent=True)` keeps the all-at-once way for whoever wants it.
- **Go joins the results into one flat list; TypeScript and Python give one result per chunk.** The scenarios show the flat list.
- **A size of zero or less: TypeScript and Python refuse it; Go counts it as 1.** Go's comment said it panics; the comment was wrong and is corrected.
- **Python has `take_while`, `skip`, `chunk_by`, `windowed` and `batch_iter`; TypeScript has the batch processor.** None of these is in this file.

Rust and lunna hold the model: chunks, take, and work one chunk at a time.
