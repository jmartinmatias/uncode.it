/**
 * iterator — Level 2 Primitive
 * Lazy iterator with map, filter, take, reduce.
 * Unified interface for iterating over any collection or sequence.
 *
 * Design notes:
 * - The `Iter<T>` interface deliberately differs from `globalThis.Iterator`
 *   (the ES iterator protocol) by providing `hasNext()/next()/reset()` —
 *   a pull-based cursor pattern common in functional libraries.
 * - `filter` eagerly primes the first matching element on construction
 *   so that `hasNext()` returns a correct answer immediately. This is
 *   inherent to the hasNext/next protocol — the filter must look ahead
 *   to know whether a next value exists. The eager prime only consumes
 *   a single matching element, not the whole source.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

export interface Iter<T> {
  hasNext(): boolean
  next(): T
  reset(): void
}

/**
 * @deprecated Use `Iter<T>` instead. Kept for backward compatibility.
 * Shadows `globalThis.Iterator` — prefer the `Iter` alias in new code.
 */
export type Iterator<T> = Iter<T>

// ─── Core factory ────────────────────────────────────────────────────────────

/** Create an iterator from an array (or string as characters). */
export function iterator<T>(collection: T[] | string): Iterator<T> {
  const items: T[] = typeof collection === 'string'
    ? (collection.split('') as unknown as T[])
    : collection
  let index = 0

  return {
    hasNext(): boolean {
      return index < items.length
    },
    next(): T {
      if (index >= items.length) {
        throw new Error('Iterator exhausted')
      }
      return items[index++]
    },
    reset(): void {
      index = 0
    },
  }
}

/** Create an iterator from a generator function (supports reset by re-calling). */
export function iteratorFrom<T>(generatorFn: () => globalThis.Iterator<T>): Iterator<T> {
  let gen = generatorFn()
  let current: IteratorResult<T> = gen.next()

  return {
    hasNext(): boolean {
      return !current.done
    },
    next(): T {
      if (current.done) throw new Error('Iterator exhausted')
      const value = current.value
      current = gen.next()
      return value
    },
    reset(): void {
      gen = generatorFn()
      current = gen.next()
    },
  }
}

// ─── Lazy transforms ─────────────────────────────────────────────────────────

export function map<T, U>(it: Iterator<T>, fn: (value: T) => U): Iterator<U> {
  return {
    hasNext(): boolean {
      return it.hasNext()
    },
    next(): U {
      return fn(it.next())
    },
    reset(): void {
      it.reset()
    },
  }
}

export function filter<T>(it: Iterator<T>, predicate: (value: T) => boolean): Iterator<T> {
  let buffer: T | undefined
  let hasBuffer = false

  function advance(): void {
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

  // Prime the first match
  advance()

  return {
    hasNext(): boolean {
      return hasBuffer
    },
    next(): T {
      if (!hasBuffer) throw new Error('Iterator exhausted')
      const val = buffer as T
      advance()
      return val
    },
    reset(): void {
      it.reset()
      advance()
    },
  }
}

export function take<T>(it: Iterator<T>, n: number): Iterator<T> {
  let taken = 0
  const limit = n

  return {
    hasNext(): boolean {
      return taken < limit && it.hasNext()
    },
    next(): T {
      if (taken >= limit) throw new Error('Iterator exhausted')
      taken++
      return it.next()
    },
    reset(): void {
      it.reset()
      taken = 0
    },
  }
}

export function drop<T>(it: Iterator<T>, n: number): Iterator<T> {
  let dropped = false

  function ensureDropped(): void {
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

export function fold<T, R>(it: Iterator<T>, initial: R, fn: (acc: R, value: T) => R): R {
  let acc = initial
  while (it.hasNext()) {
    acc = fn(acc, it.next())
  }
  return acc
}

export function toArray<T>(it: Iterator<T>): T[] {
  const result: T[] = []
  while (it.hasNext()) {
    result.push(it.next())
  }
  return result
}

export function forEach<T>(it: Iterator<T>, fn: (value: T) => void): void {
  while (it.hasNext()) {
    fn(it.next())
  }
}

export default {
  iterator, iteratorFrom,
  map, filter, take, drop,
  fold, toArray, forEach,
}
