# SPEC: batch

## Purpose
Process collections in bounded chunks. Prevents memory/resource exhaustion on large inputs by splitting work into fixed-size groups. The "chunked work" protein.

## Composed From (Level 0-1)
- `loop` (Level 1) — iterate through chunks
- `map` (Level 1) — transform each chunk
- `reduce` (Level 1) — accumulate results across chunks

## Interface (pseudocode)
```
batch(fn, size) → function(collection) → Promise<results[]>

Where:
  fn: chunk[] → Promise<result[]>  (process one batch)
  size: number (max items per batch)
```

## Behavior
- Splits input collection into chunks of `size` items
- Last chunk may be smaller than `size`
- Calls fn(chunk) for each batch sequentially (default) or concurrently
- Returns flattened results in original order
- Options: { concurrency: number } — how many batches run in parallel (default: 1 = sequential)
- If fn throws on any batch: stops remaining batches, returns error
- Empty collection → empty results (fn never called)
- Single item → one batch of size 1
- Composable: batch(fn, size) returns a function, pipeable
- Progress callback: onBatch(batchIndex, totalBatches) for monitoring
