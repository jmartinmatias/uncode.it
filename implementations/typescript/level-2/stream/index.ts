/**
 * stream — Level 2 Primitive
 * Lazy infinite sequences with map, filter, take, merge, scan.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** A lazy, potentially infinite sequence. */
export interface Stream<T> {
  /** Take the first n elements, consuming them into an array. */
  take(n: number): T[]
  /** Lazily transform each element. */
  map<U>(fn: (value: T) => U): Stream<U>
  /** Lazily skip elements that don't match the predicate. */
  filter(predicate: (value: T) => boolean): Stream<T>
  /** Take elements while predicate holds. */
  takeWhile(predicate: (value: T) => boolean): Stream<T>
  /** Skip the first n elements. */
  skip(n: number): Stream<T>
  /** Zip with another stream. */
  zip<U>(other: Stream<U>): Stream<[T, U]>
  /** Running accumulation (like reduce but yields intermediates). */
  scan<U>(fn: (acc: U, value: T) => U, initial: U): Stream<U>
  /** Get an ES iterator. */
  [Symbol.iterator](): globalThis.Iterator<T>
}

// ─── Internal constructor ────────────────────────────────────────────────────

/** A count of elements: a whole number, zero or more. 2.5 counts as 2; NaN and negatives as 0. */
function wholeCount(n: number): number {
  if (!(n > 0)) return 0
  return n === Infinity ? n : Math.floor(n)
}

/**
 * A source that can be read once only (a generator object, say) made readable again and again:
 * what has been read is kept, and a later reader gets it replayed before the source is asked for more.
 */
function replay<T>(source: globalThis.Iterator<T>): () => globalThis.Iterator<T> {
  const seen: T[] = []
  let ended = false
  return function* () {
    let i = 0
    while (true) {
      if (i < seen.length) { yield seen[i++]; continue }
      if (ended) return
      const next = source.next()
      if (next.done) { ended = true; return }
      seen.push(next.value)
    }
  }
}

function createStream<T>(generatorFn: () => globalThis.Iterator<T>): Stream<T> {
  return {
    take(n: number): T[] {
      const result: T[] = []
      const limit = wholeCount(n)
      if (limit === 0) return result
      const gen = generatorFn()
      try {
        for (let i = 0; i < limit; i++) {
          const { value, done } = gen.next()
          if (done) break
          result.push(value)
        }
      } finally {
        // Tell the source we are done, so a generator's own clean-up runs.
        gen.return?.()
      }
      return result
    },

    map<U>(fn: (value: T) => U): Stream<U> {
      const parent = generatorFn
      return createStream(function* () {
        for (const v of { [Symbol.iterator]: parent }) {
          yield fn(v)
        }
      })
    },

    filter(predicate: (value: T) => boolean): Stream<T> {
      const parent = generatorFn
      return createStream(function* () {
        for (const v of { [Symbol.iterator]: parent }) {
          if (predicate(v)) yield v
        }
      })
    },

    takeWhile(predicate: (value: T) => boolean): Stream<T> {
      const parent = generatorFn
      return createStream(function* () {
        for (const v of { [Symbol.iterator]: parent }) {
          if (!predicate(v)) return
          yield v
        }
      })
    },

    skip(n: number): Stream<T> {
      const parent = generatorFn
      const count = wholeCount(n)
      return createStream(function* () {
        let skipped = 0
        for (const value of { [Symbol.iterator]: parent }) {
          if (skipped < count) { skipped++; continue }
          yield value
        }
      })
    },

    zip<U>(other: Stream<U>): Stream<[T, U]> {
      const parentA = generatorFn
      return createStream(function* () {
        const genA = parentA()
        const genB = other[Symbol.iterator]()
        try {
          while (true) {
            const a = genA.next()
            const b = genB.next()
            if (a.done || b.done) return
            yield [a.value, b.value] as [T, U]
          }
        } finally {
          genA.return?.()
          genB.return?.()
        }
      })
    },

    scan<U>(fn: (acc: U, value: T) => U, initial: U): Stream<U> {
      const parent = generatorFn
      return createStream(function* () {
        let acc = initial
        yield acc
        for (const value of { [Symbol.iterator]: parent }) {
          acc = fn(acc, value)
          yield acc
        }
      })
    },

    [Symbol.iterator](): globalThis.Iterator<T> {
      return generatorFn()
    },
  }
}

// ─── Public factories ────────────────────────────────────────────────────────

/**
 * Create an infinite lazy stream: initial, nextFn(initial), nextFn(nextFn(initial)), ...
 *
 * @example
 * const naturals = stream(1, x => x + 1)
 * naturals.take(5) // [1, 2, 3, 4, 5]
 */
export function stream<T>(initial: T, nextFn: (current: T) => T): Stream<T> {
  return createStream(function* () {
    let current = initial
    while (true) {
      yield current
      current = nextFn(current)
    }
  })
}

/**
 * Infinite stream repeating a single value.
 *
 * @example
 * repeat(42).take(3) // [42, 42, 42]
 */
export function repeat<T>(value: T): Stream<T> {
  return createStream(function* () {
    while (true) yield value
  })
}

/**
 * Create a stream from an iterable. A stream is a value, so reading it twice gives the same
 * elements twice, also when the iterable itself can be read only once (a generator object).
 */
export function fromIterable<T>(iterable: Iterable<T>): Stream<T> {
  const first = iterable[Symbol.iterator]()
  if ((first as unknown) === iterable) return createStream(replay(first))
  return createStream(function* () {
    yield* iterable
  })
}

/** Create a stream from a generator function (re-callable). */
export function fromGenerator<T>(generatorFn: () => globalThis.Iterator<T>): Stream<T> {
  return createStream(generatorFn)
}

/**
 * Merge multiple streams by interleaving elements round-robin.
 * Uses a done-flag array instead of splice for O(1) per-generator bookkeeping.
 */
export function merge<T>(...streams: Stream<T>[]): Stream<T> {
  return createStream(function* () {
    const gens = streams.map((s) => s[Symbol.iterator]())
    const done = new Uint8Array(gens.length)
    let activeCount = gens.length

    try {
      while (activeCount > 0) {
        for (let i = 0; i < gens.length; i++) {
          if (done[i]) continue
          const result = gens[i].next()
          if (result.done) {
            done[i] = 1
            activeCount--
          } else {
            yield result.value
          }
        }
      }
    } finally {
      for (const gen of gens) gen.return?.()
    }
  })
}

/** Functional take -- consume first n from a stream. */
export function take<T>(s: Stream<T>, n: number): T[] {
  return s.take(n)
}

export default { stream, repeat, fromIterable, fromGenerator, merge, take }
