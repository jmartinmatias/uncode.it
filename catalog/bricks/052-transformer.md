# 052 · transformer

Level 2 (Compounds) · family: Text and shape · introduced 2026-03-03

## What it is

Composable data transformers that chain naturally via pipe, enabling readable ETL and data processing.

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

12 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `transformer_no_steps_is_identity`: A transformer with no steps gives back what it was given.
- `transformer_steps_chain`: Steps chain: running two rows one after the other is running them joined.
- `transformer_two_maps_are_one`: Two maps in a row are one map with both changes.
- `transformer_two_filters_are_one`: Two filters in a row are one filter that asks for both.
- `transformer_map_then_filter`: A map followed by a filter is a filter on the changed value followed by the map.
- `transformer_tap_changes_nothing`: Looking changes nothing: a `tap` can be taken out of the row and the result is the same.
- `transformer_tap_sees_its_place`: A `tap` sees the items as they are at its place: after every step before it, before any step after it.
- `transformer_never_adds_items`: No step adds items: what comes out is never longer than what went in.
- `transformer_map_then_reduce`: A map followed by a final combining step is one combining step that changes each item as it goes.
- `transformer_batches_give_the_same`: Working in batches gives the same as working on everything at once, whatever the batch size, when the work is done item by item.
- `transformer_parallel_order_of_finishing_does_not_matter`: Whatever the order of finishing, the result filed at a position is the work done on the item at that position.
- `transformer_parallel_gives_the_plain_map`: When every position has finished, the results read off in input order are the plain map: doing the work at once and doing it in turn give the same list.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/transformer` |
| Python | `implementations/python/level-2/transformer` |
| Go | `implementations/go/level-2/transformer` |
| Rust | `implementations/rust/level-2/src/transformer.rs` |
| lunna | `implementations/lunna/level-2/transformer.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/transformer` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

11 rows in `BUGS.md`: 0 failed the spec as it stood, 8 were choices where the spec was silent, 2 were missing parts, 1 were wrong statements in the spec. Rows 155 to 163, 166, 675.

## Spec

`specs/level-2/transformer/SPEC.md`, `specs/level-2/transformer/SCENARIOS.md`
