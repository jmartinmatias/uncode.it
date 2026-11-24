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

1. **Composition:** `filter(map(it, f), g)` gives the same elements as `map(filter(it, x => g(f(x))), f)`. Filtering after a map is mapping after a filter that tests the mapped value. (Corrected 24 Nov 2026. The law used to read `next(filter(map(it, f), g)) === next(map(filter(it, g), f))`, which is false: doubling 1, 2, 3 and keeping what is above 2 gives 4, 6, while keeping first and doubling gives 6. The two orders agree only when the test cannot tell a value from its mapped value.)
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


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`iterator_*` in `proofs/lean/Uncode/Level2.lean`): an iterator is a list and a position in it. The code is tested against these rules, not proved. Two readers sharing one iterator are outside the model.

- **`hasNext` and `next` agree.** There is a next element exactly when `hasNext` says so; once it says no, `next` gives nothing (law 2).
- **`next` gives the first element left**, and what is left afterwards is the rest: in order, none skipped.
- **Reset brings everything back**, in the middle or after the end. Twice is once (law 3).
- **`take(n)` never gives more than n, and gives the first ones.** Take and drop of the same n split the elements: nothing lost, nothing read twice. Take after drop skips n and gives the next m (law 4).
- **Law 1 as first written is false**, with the counterexample above as a theorem. What holds: filter after map is map after a filter that tests the mapped value; the two orders agree when the test ignores the map.
- **`toList` is a fold that appends:** fold sees every element once, in order.

### The scenarios describe a different shape
This file gives `hasNext`, `next` (an error when exhausted) and `reset`. SCENARIOS.md gives `next()` returning `{ value, done }`, with `range`, `generate`, `repeat`, `zip`, `takeWhile`, and no `hasNext` or `reset`. TypeScript and Python built what this file describes. Go built the scenarios' shape.

### Fixed (each was reproduced before the fix)
- **Go had no `hasNext` and no `reset`**, which this file's protocol requires. Both are added: `HasNext` reads at most one element ahead and keeps it for `Next`; `Reset` puts an iterator, and everything it reads from, back at the start.
- **TypeScript and Python: building a filter already read the source and called the predicate.** A filter built and never used had eaten three of the source's four elements. It is now lazy: nothing is read until the first `hasNext` or `next`.
- **TypeScript: `iteratorFrom` started its generator when built.** It now starts on the first question.
- **TypeScript and Python: `take(2.5)` gave three elements**, more than asked; TypeScript's `drop(2.5)` dropped three and Python's crashed. A count is now a whole number: 2.5 counts as 2, NaN and negatives as 0.
- **TypeScript: a string with an emoji was cut into half-characters**: "a😀b" gave four pieces. It gives three.

### Still different between languages, not changed
- **Exhaustion:** TypeScript throws an Error; Go returns `Done`; Python raises `IteratorExhausted`. Until 24 Nov 2026 Python raised `StopIteration`, which Python's own loops and `list(...)` swallow without a word: asking five times from an iterator of two inside `list(map(...))` gave two and no error. Changed at the owner's word; three assertions in its tests were changed with it. A plain `for x in iterator` still ends cleanly.
- **Go has no `fold` or `toList` by those names** (`ReduceU`, `ToArray`), and TypeScript and Python have no `range`, `generate`, `repeat`, `zip` or `takeWhile`.
- **An iterator built on another shares its position.** Reading the source directly moves the derived one too. All three languages do this.

Rust holds the model with `has_next`, `next`, `reset` and `rest`; lunna holds the model as a value.
