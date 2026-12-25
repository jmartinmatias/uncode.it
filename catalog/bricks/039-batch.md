# 039 · batch

Level 2 (Compounds) · family: Collections · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

14 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `batch_of_nothing_is_no_chunks`: Nothing to cut gives no chunks, not one empty chunk.
- `batch_first_chunk_then_the_rest`: The first chunk is the first `n` items; the rest are the chunks of what remains.
- `batch_loses_nothing`: Putting the chunks back end to end gives the list that went in: nothing lost, added or moved.
- `batch_no_chunk_is_too_big`: No chunk is larger than the batch size.
- `batch_no_chunk_is_empty`: No chunk is empty.
- `batch_kth_chunk`: The k-th chunk (counting from 0) is the items from `k * n` on, at most `n` of them.
- `batch_all_but_the_last_are_full`: Every chunk before the last one is full.
- `batch_number_of_chunks`: How many chunks: the length divided by the size, rounded up.
- `batch_that_fits_is_one_chunk`: A list no longer than the batch size is one chunk: the list itself.
- `take_is_the_start`: `take` gives the start of the list, and never more than there is.
- `batch_calls_are_the_first_chunks`: The work is only ever called on the chunks from the start, in order, with none skipped.
- `batch_all_succeed`: When every chunk succeeds, every chunk was worked on once and the results are in chunk order.
- `batch_stops_at_the_first_failure`: The first chunk that fails ends the run: its error comes out, and no later chunk is worked on.
- `batch_result_is_all_of_the_chunk_results`: What comes out is `all` from the result brick, applied to each chunk's own result: every value in order, or the first error.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/batch` |
| Python | `implementations/python/level-2/batch` |
| Go | `implementations/go/level-2/batch` |
| Rust | `implementations/rust/level-2/src/batch.rs` |
| lunna | `implementations/lunna/level-2/batch.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/batch` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

7 rows in `BUGS.md`: 1 failed the spec as it stood, 5 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 108 to 112, 146, 715.

## Spec

`specs/level-2/batch/SPEC.md`, `specs/level-2/batch/SCENARIOS.md`
