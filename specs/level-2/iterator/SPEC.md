# iterator — Generic Iteration Protocol

## Purpose
Unified interface for iterating over any collection or sequence, enabling composable iteration patterns.

## Semantics

### Protocol
```
iterator<T> = {
  hasNext() → boolean,
  next() → T,
  reset() → void
}
```

### Core Operations

#### `iterator(collection) → iterator`
Create iterator from array, list, string, or custom collection.
```
iterator([1, 2, 3]) → iterator with hasNext/next/reset
iterator("abc") → character iterator
```

#### `hasNext(it) → boolean`
Check if more elements exist.
```
hasNext(iter) → true/false
```

#### `next(it) → T`
Get next element or error if exhausted.
```
next(iter) → element
next(exhausted) → ERROR
```

#### `reset(it) → void`
Return iterator to start.
```
reset(iter) → (iter now at beginning)
```

#### `map(it, fn) → iterator`
Create iterator that applies function to each element.
```
map(iterator([1,2,3]), x => x * 2) → iterator yielding 2,4,6
```

#### `filter(it, predicate) → iterator`
Create iterator that skips non-matching elements.
```
filter(iterator([1,2,3,4]), x => x > 2) → iterator yielding 3,4
```

#### `take(it, n) → iterator`
Create iterator that yields first n elements.
```
take(iterator([1,2,3,4]), 2) → iterator yielding 1,2
```

#### `drop(it, n) → iterator`
Create iterator that skips first n elements.
```
drop(iterator([1,2,3,4]), 2) → iterator yielding 3,4
```

#### `fold(it, initial, fn) → T`
Consume iterator and reduce to value.
```
fold(it, 0, (acc, x) => acc + x) → sum
```

#### `toList(it) → list`
Consume iterator into list.
```
toList(it) → [elements]
```

## Laws

1. **Composition:** `next(filter(map(it, f), g)) === next(map(filter(it, g), f))` (for compatible operations)
2. **Exhaustion:** After hasNext returns false, next throws/errors
3. **Reset idempotence:** `reset(it); reset(it)` same as single reset
4. **Take+drop:** `take(drop(it, n), m)` skips n, takes m

## Holdout Scenarios

1. Empty iterator
2. Single-element iterator
3. Map/filter/take/drop chains
4. Reset in middle of iteration
5. Reset after exhaustion
6. Nested iterators
7. fold consumption
8. toList on various sizes
9. Iterator over custom collections
10. hasNext/next pairing
