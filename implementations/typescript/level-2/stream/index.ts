/**
 * stream — Level 2 Primitive
 * Lazy infinite sequences with map, filter, take, merge, buffer.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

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

function createStream<T>(generatorFn: () => globalThis.Iterator<T>): Stream<T> {
  return {
    take(n: number): T[] {
      const result: T[] = []
      const gen = generatorFn()
      for (let i = 0; i < n; i++) {
        const { value, done } = gen.next()
        if (done) break
        result.push(value)
      }
      return result
    },

    map<U>(fn: (value: T) => U): Stream<U> {
      const parent = generatorFn
      return createStream(function* () {
        const gen = parent()
        while (true) {
          const { value, done } = gen.next()
          if (done) return
          yield fn(value)
        }
      })
    },

    filter(predicate: (value: T) => boolean): Stream<T> {
      const parent = generatorFn
      return createStream(function* () {
        const gen = parent()
        while (true) {
          const { value, done } = gen.next()
          if (done) return
          if (predicate(value)) yield value
        }
      })
    },

    takeWhile(predicate: (value: T) => boolean): Stream<T> {
      const parent = generatorFn
      return createStream(function* () {
        const gen = parent()
        while (true) {
          const { value, done } = gen.next()
          if (done) return
          if (!predicate(value)) return
          yield value
        }
      })
    },

    skip(n: number): Stream<T> {
      const parent = generatorFn
      return createStream(function* () {
        const gen = parent()
        let skipped = 0
        while (true) {
          const { value, done } = gen.next()
          if (done) return
          if (skipped < n) { skipped++; continue }
          yield value
        }
      })
    },

    zip<U>(other: Stream<U>): Stream<[T, U]> {
      const parentA = generatorFn
      return createStream(function* () {
        const genA = parentA()
        const genB = other[Symbol.iterator]()
        while (true) {
          const a = genA.next()
          const b = genB.next()
          if (a.done || b.done) return
          yield [a.value, b.value] as [T, U]
        }
      })
    },

    scan<U>(fn: (acc: U, value: T) => U, initial: U): Stream<U> {
      const parent = generatorFn
      return createStream(function* () {
        const gen = parent()
        let acc = initial
        yield acc
        while (true) {
          const { value, done } = gen.next()
          if (done) return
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

/** Create an infinite lazy stream: initial, nextFn(initial), nextFn(nextFn(initial)), ... */
export function stream<T>(initial: T, nextFn: (current: T) => T): Stream<T> {
  return createStream(function* () {
    let current = initial
    while (true) {
      yield current
      current = nextFn(current)
    }
  })
}

/** Infinite stream repeating a single value. */
export function repeat<T>(value: T): Stream<T> {
  return createStream(function* () {
    while (true) yield value
  })
}

/** Create a stream from an iterable (finite). */
export function fromIterable<T>(iterable: Iterable<T>): Stream<T> {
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
 *
 * Uses a flag array to mark exhausted generators instead of splice(),
 * avoiding O(n) array shifts on each exhausted stream. A final-pass
 * check exits when all generators are done.
 */
export function merge<T>(...streams: Stream<T>[]): Stream<T> {
  return createStream(function* () {
    const gens = streams.map((s) => s[Symbol.iterator]())
    const done = new Array<boolean>(gens.length).fill(false)
    let activeCount = gens.length

    while (activeCount > 0) {
      for (let i = 0; i < gens.length; i++) {
        if (done[i]) continue
        const result = gens[i].next()
        if (result.done) {
          done[i] = true
          activeCount--
        } else {
          yield result.value
        }
      }
    }
  })
}

/** Functional take — consume first n from a stream. */
export function take<T>(s: Stream<T>, n: number): T[] {
  return s.take(n)
}

export default { stream, repeat, fromIterable, fromGenerator, merge, take }
