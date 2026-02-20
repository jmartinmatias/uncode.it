# SPEC: iterator

## Purpose
Lazy, pull-based evaluation over sequences. Values are computed on demand, not upfront. The "lazy list" protein — enables infinite sequences and memory-efficient processing.

## Composed From (Level 0-1)
- `loop` (Level 1) — step-by-step iteration
- `defer` (Level 1) — delayed computation
- `map`, `filter` (Level 1) — lazy transforms
- `guard` (Level 1) — termination conditions

## Interface (pseudocode)
```
iterator(stepFn) → Iterator<A>

Where:
  stepFn: (state) → { value: A, done: boolean, nextState }

iterator.map(fn)         → Iterator<B>     (lazy transform)
iterator.filter(pred)    → Iterator<A>     (lazy filter)
iterator.take(n)         → Iterator<A>     (limit to N values)
iterator.skip(n)         → Iterator<A>     (skip first N)
iterator.takeWhile(pred) → Iterator<A>     (take while predicate holds)
iterator.zip(other)      → Iterator<[A,B]> (pair elements from two iterators)
iterator.toArray()       → A[]             (force all values — careful with infinite!)
iterator.forEach(fn)     → void            (consume all values)
iterator.reduce(fn, init) → B             (consume and accumulate)
iterator.next()          → { value: A, done: boolean }

Constructors:
  iter.range(start, end?, step?)  → Iterator<number>
  iter.from(array)                → Iterator<A>
  iter.repeat(value)              → Iterator<A>    (infinite)
  iter.generate(fn, seed)         → Iterator<A>    (infinite, fn(prev) → next)
```

## Behavior
- Lazy: no computation until next()/toArray()/forEach() is called
- Pull-based: consumer controls pace (call next() when ready)
- Operators (map, filter, take) return new iterators — chainable
- Infinite sequences are safe as long as consumer limits (take, takeWhile)
- toArray() on infinite iterator: hangs forever (user's responsibility to limit)
- Consumed iterators are exhausted — calling next() returns { done: true }
- Iterators are single-pass (cannot restart without creating new iterator)
- Compatible with for-of loops (implements iterable protocol where language supports it)
