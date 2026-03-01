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
