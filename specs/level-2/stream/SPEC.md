# stream — Lazy Infinite Sequences

## Core Operations

#### `stream(initial, nextFn) → stream`
Create infinite lazy stream.
```
stream(1, x => x + 1) → [1, 2, 3, ...]
```

#### `take(stream, n) → list`
Consume first n elements.
```
take(stream(1, x => x + 1), 5) → [1, 2, 3, 4, 5]
```

#### `map(stream, fn) → stream`
Apply function lazily to each element.
```
map(stream(1, x => x + 1), x => x * 2) → [2, 4, 6, ...]
```

#### `filter(stream, predicate) → stream`
Skip non-matching elements.
```
filter(stream(1, x => x + 1), x => x % 2 === 0) → [2, 4, 6, ...]
```

#### `repeat(value) → stream`
Infinite repeat of single value.
```
repeat(42) → [42, 42, 42, ...]
```

## Holdout Scenarios
1. Lazy evaluation (not consumed until needed)
2. Infinite streams don't hang
3. Take limits consumption
4. Map/filter chains
5. Repeat patterns
