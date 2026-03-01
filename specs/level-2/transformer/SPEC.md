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
