# SPEC: stream

## Purpose
Async iterable data flow — values that arrive over time. The "observable" protein. Push-based (producer controls pace) with backpressure support.

## Composed From (Level 0-1)
- `loop` (Level 1) — iterate over arriving values
- `defer` (Level 1) — schedule processing
- `split` (Level 1) — fan-out to subscribers
- `map`, `filter`, `reduce` (Level 1) — transform in-flight
- `tap` (Level 1) — observe without altering

## Interface (pseudocode)
```
stream(producer) → Stream<A>

Where producer: (emit, end, error) → teardown?

stream.map(fn)         → Stream<B>
stream.filter(pred)    → Stream<A>
stream.reduce(fn, init) → Promise<B>   (collapses when stream ends)
stream.take(n)         → Stream<A>     (first N values, then ends)
stream.skip(n)         → Stream<A>     (ignore first N)
stream.tap(fn)         → Stream<A>
stream.merge(other)    → Stream<A>     (interleave two streams)
stream.concat(other)   → Stream<A>     (append after end)
stream.subscribe(handler, onEnd?, onError?) → unsubscribe
stream.toArray()       → Promise<A[]>  (collect all values)
stream.pipe(operator)  → Stream<B>     (apply custom operator)

stream.from(iterable)  → Stream<A>     (from array/iterable)
stream.interval(ms)    → Stream<number> (tick every ms)
stream.of(a, b, c)     → Stream<A>     (fixed values)
```

## Behavior
- Lazy: no work happens until subscribe/toArray is called
- Producer pushes values via emit(), signals completion via end(), failures via error()
- Operators (map, filter, etc.) return new streams — original unaffected
- subscribe returns unsubscribe function for cleanup
- Producer can return a teardown function (called on unsubscribe)
- Backpressure: if consumer is slow, producer is paused (pull-based flow control)
- Error in stream propagates to subscriber's onError, stream ends
- Completed stream: further emits are ignored
- Composable: stream operators chain, interoperable with pipe
