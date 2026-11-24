/**
 * iterator — Level 2 Primitive
 * Lazy iterator with map, filter, take, drop, fold, toArray.
 * Unified interface for iterating over any collection or sequence.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** Pull-based iterator with hasNext/next/reset. */
export interface Iter<T> {
  /** Check if more elements exist. */
  hasNext(): boolean
  /** Get next element. Throws if exhausted. */
  next(): T
  /** Return iterator to start. */
  reset(): void
}

/**
 * @deprecated Use `Iter<T>` instead. Kept for backward compatibility.
 */
export type Iterator<T> = Iter<T>

// ─── Core factory ────────────────────────────────────────────────────────────

/**
 * Create an iterator from an array or string (as characters).
 *
 * @example
 * const it = iterator([1, 2, 3])
 * while (it.hasNext()) console.log(it.next())
 */
export function iterator<T>(collection: readonly T[] | string): Iter<T> {
  // A string is walked character by character, not by half-characters: "a😀b" is three.
  const items: readonly T[] = typeof collection === 'string'
    ? (Array.from(collection) as unknown as T[])
    : collection
  let index = 0

  return {
    hasNext: () => index < items.length,
    next(): T {
      if (index >= items.length) throw new Error('Iterator exhausted')
      return items[index++]
    },
    reset(): void {
      index = 0
    },
  }
}

/**
 * Create an iterator from a generator function (supports reset by re-calling).
 *
 * @example
 * const it = iteratorFrom(function*() { yield 1; yield 2 })
 */
export function iteratorFrom<T>(generatorFn: () => globalThis.Iterator<T>): Iter<T> {
  // Nothing is started until the first question is asked: building an iterator does no work.
  let gen: globalThis.Iterator<T> | undefined
  let current: IteratorResult<T> | undefined
  const peek = (): IteratorResult<T> => {
    if (!gen) gen = generatorFn()
    if (!current) current = gen.next()
    return current
  }

  return {
    hasNext: () => !peek().done,
    next(): T {
      const now = peek()
      if (now.done) throw new Error('Iterator exhausted')
      current = undefined
      return now.value
    },
    reset(): void {
      gen = undefined
      current = undefined
    },
  }
}

// ─── Lazy transforms ─────────────────────────────────────────────────────────

/** A count of elements: a whole number, zero or more. 2.5 counts as 2; NaN and negatives as 0. */
function wholeCount(n: number): number {
  if (!(n > 0)) return 0
  return n === Infinity ? n : Math.floor(n)
}

/** Create an iterator that applies `fn` to each element lazily. */
export function map<T, U>(it: Iter<T>, fn: (value: T) => U): Iter<U> {
  return {
    hasNext: () => it.hasNext(),
    next: () => fn(it.next()),
    reset: () => { it.reset() },
  }
}

/**
 * Create an iterator that skips elements not matching the predicate.
 * Lazy: the source is not read and the predicate is not called until the first
 * `hasNext()` or `next()`. From then on it looks one match ahead, so `hasNext()` is accurate.
 */
export function filter<T>(it: Iter<T>, predicate: (value: T) => boolean): Iter<T> {
  let buffer: T | undefined
  let hasBuffer = false

  const advance = (): void => {
    hasBuffer = false
    while (it.hasNext()) {
      const val = it.next()
      if (predicate(val)) {
        buffer = val
        hasBuffer = true
        return
      }
    }
  }

  let primed = false
  const prime = (): void => {
    if (primed) return
    primed = true
    advance()
  }

  return {
    hasNext(): boolean {
      prime()
      return hasBuffer
    },
    next(): T {
      prime()
      if (!hasBuffer) throw new Error('Iterator exhausted')
      const val = buffer as T
      primed = false // look for the following match only when it is asked for
      hasBuffer = false
      buffer = undefined
      return val
    },
    reset(): void {
      it.reset()
      buffer = undefined
      hasBuffer = false
      primed = false
    },
  }
}

/** Create an iterator that yields at most `n` elements. */
export function take<T>(it: Iter<T>, count: number): Iter<T> {
  const n = wholeCount(count)
  let taken = 0

  return {
    hasNext: () => taken < n && it.hasNext(),
    next(): T {
      if (taken >= n) throw new Error('Iterator exhausted')
      taken++
      return it.next()
    },
    reset(): void {
      it.reset()
      taken = 0
    },
  }
}

/** Create an iterator that skips the first `n` elements. */
export function drop<T>(it: Iter<T>, count: number): Iter<T> {
  const n = wholeCount(count)
  let dropped = false

  const ensureDropped = (): void => {
    if (dropped) return
    dropped = true
    let remaining = n
    while (remaining > 0 && it.hasNext()) {
      it.next()
      remaining--
    }
  }

  return {
    hasNext(): boolean {
      ensureDropped()
      return it.hasNext()
    },
    next(): T {
      ensureDropped()
      return it.next()
    },
    reset(): void {
      it.reset()
      dropped = false
    },
  }
}

// ─── Consumers ───────────────────────────────────────────────────────────────

/**
 * Consume an iterator and reduce to a single value (left fold).
 *
 * @example
 * fold(iterator([1, 2, 3]), 0, (acc, x) => acc + x) // 6
 */
export function fold<T, R>(it: Iter<T>, initial: R, fn: (acc: R, value: T) => R): R {
  let acc = initial
  while (it.hasNext()) acc = fn(acc, it.next())
  return acc
}

/** Consume an iterator into an array. */
export function toArray<T>(it: Iter<T>): T[] {
  const result: T[] = []
  while (it.hasNext()) result.push(it.next())
  return result
}

/** Consume an iterator, calling `fn` for each element. */
export function forEach<T>(it: Iter<T>, fn: (value: T) => void): void {
  while (it.hasNext()) fn(it.next())
}

export default {
  iterator, iteratorFrom,
  map, filter, take, drop,
  fold, toArray, forEach,
}
