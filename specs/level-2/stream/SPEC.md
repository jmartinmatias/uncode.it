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


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`stream_*` in `proofs/lean/Uncode/Level2.lean`): a stream is a function from a position to the element there. The code is tested against these rules, not proved. A filter on a stream with no end may never find a match; the model looks at a bounded stretch only, so "this never ends" is outside it.

- **`take(n)` gives exactly n elements**, the k-th taken being the k-th of the stream, and never more than asked.
- **Lazy: `take(n)` looks at the first n elements and no further.** Two streams that agree there give the same answer. Taking more only adds at the end.
- **`stream(initial, next)` starts at initial and each element is next of the one before.** Its tail is `stream(next(initial), next)`.
- **`repeat(v)` gives v every time**, and is the stream that starts at v and never moves.
- **Map changes each element and nothing else.** Map then take is take then map; mapping with "do nothing" changes nothing; two maps are one map with both steps.
- **Skip k then take n is take k + n without the first k.** Skipping twice is skipping the sum.
- **Zip pairs the elements position by position.**
- **A filter lets through only what passes, in the stream's order, and never more than was asked.** Looking further only adds matches at the end. A filter that passes everything is no filter.

One rule is not a theorem because in the model it cannot be otherwise: **a stream is a value, and reading it does not use it up.** The code is tested for it, and that is where most of the faults below were.

### The scenarios describe a different brick
This file describes a lazy sequence you pull from: `stream(initial, next)`, `take`, `map`, `filter`, `repeat`. SCENARIOS.md describes a source that pushes to subscribers: `stream((emit, end, error) => ...)`, `subscribe`, `unsubscribe` with teardown, `interval`, `merge` in time, `toArray` as a promise. All three implementations built what this file describes; the pushing kind is built in no language.

### Fixed (each was reproduced before the fix)
- **Go: reading a stream used it up.** Taking three elements twice gave 1, 2, 3 and then 4, 5, 6. A stream built on another (a map, say) used up the one it was built on, and `Zip` lost one element of the longer stream. Every read now starts from the first element, as in TypeScript and Python.
- **Go: the zero value crashed** although its comment called it an empty stream. It is now an empty stream.
- **TypeScript and Python: a stream made from something that can be read only once** (a generator, an iterator) gave different elements on the second read: 1, 2 and then 3. What has been read is now kept and replayed.
- **TypeScript: `take(2.5)` gave three elements**, more than asked, and `skip(2.5)` skipped three. A count is now a whole number: 2.5 counts as 2, NaN and negatives as 0.
- **TypeScript: `take` never told the source it was done**, so a generator's own clean-up (its `finally`) did not run.
- **TypeScript: `zip`, `scan` and `merge` did not tell the source they were done either** (25 Dec 2026, `scripts/stream_diff.py`). They do now.
- **Python: `cycle` of a stream with no end never gave a single element**, because it read the whole stream first. It now hands elements on as they come.

### Choices made where this spec was silent
- **Go streams can be read again.** This is the largest change: it reverses how the Go code behaved, though no existing Go test relied on the old behaviour and none was changed. A stream that wraps one stateful generator through the internal `newStream` is still read-once.
- **Python's `cycle` now reads its source once and replays it**, where it used to read the source again on every round.

### Still different between languages, not changed
- **A negative count for `take`: Python refuses it with an error; TypeScript and Go give no elements.**
- **`zip` when the left stream ends:** TypeScript and Go ask the right stream once more, and wait for ever if it never answers. Python and Rust do not.
- **A source that can be read once and fails** (TypeScript, Python): the first read gives the error, a second read ends quietly at that place.
- **Go's `Zip` gives pairs as `[2]any`; TypeScript and Python give typed pairs.**
- **Each language has extras the others lack:** Go has Reduce, Tap, TakeWhile, DropWhile, Merge, Concat, FlatMap; TypeScript has takeWhile, scan, merge; Python has take_while, enumerate, cycle, scan, concat, fibonacci, primes.

Rust holds a lazy stream that can be read again; lunna holds the model, a function from a position to the element.
