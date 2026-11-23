/**
 * loop -- Level 1 Primitive
 *
 * Composable iteration: transform, filter, accumulate, iterate-until.
 * All functions are curried for pipe compatibility.
 */

/** Maximum iterations safety cap for `iterateUntil`. */
const MAX_ITER_CAP = 1_000_000

/**
 * Curried map over a readonly array.
 *
 * @param fn - Transform function receiving `(item, index)`
 * @returns A function that maps `T[]` to `U[]`
 */
export const mapOver = <T, U>(
  fn: (item: T, index: number) => U,
): (items: readonly T[]) => U[] =>
  (items) => items.map((item, i) => fn(item, i))

/**
 * Curried filter over a readonly array.
 *
 * @param pred - Predicate receiving `(item, index)`
 * @returns A function that filters `T[]`
 */
export const filterBy = <T>(
  pred: (item: T, index: number) => boolean,
): (items: readonly T[]) => T[] =>
  (items) => items.filter((item, i) => pred(item, i))

/**
 * Curried reduce over a readonly array with an initial accumulator.
 *
 * @param reducer - Reducer receiving `(accumulator, item, index)`
 * @param initial - Starting accumulator value
 * @returns A function that reduces `T[]` to `A`
 */
export const reduceInto = <T, A>(
  reducer: (accumulator: A, item: T, index: number) => A,
  initial: A,
): (items: readonly T[]) => A =>
  (items) => items.reduce((acc, item, i) => reducer(acc, item, i), initial)

/**
 * Repeatedly apply `step` to state until `done` returns true or `maxIter` is reached.
 *
 * @param step - State transition function
 * @param done - Termination predicate
 * @param maxIter - Safety limit to prevent infinite loops (default 10000, capped at 1M)
 * @returns A function that iterates from an initial state to a final state
 */
export const iterateUntil = <S>(
  step: (state: S) => S,
  done: (state: S) => boolean,
  maxIter = 10_000,
): (initial: S) => S => {
  const report = iterateUntilReport(step, done, maxIter)
  return (initial) => report(initial).state
}

/** How an iteration ended. `done` is false exactly when the limit stopped it. */
export interface IterationReport<S> {
  readonly state: S
  readonly done: boolean
  readonly steps: number
}

/**
 * Like `iterateUntil`, and also says how it ended. `iterateUntil` alone cannot tell
 * "finished" from "gave up at the limit".
 *
 * The limit: a number that is not finite falls back to the default (before, NaN meant no step
 * at all was taken, silently); zero or less means no step is taken; the cap is one million.
 */
export const iterateUntilReport = <S>(
  step: (state: S) => S,
  done: (state: S) => boolean,
  maxIter = 10_000,
): (initial: S) => IterationReport<S> => {
  const wanted = Number.isFinite(maxIter) ? Math.floor(maxIter) : 10_000
  const limit = Math.min(Math.max(0, wanted), MAX_ITER_CAP)
  return (initial) => {
    let state = initial
    let steps = 0
    while (steps < limit && !done(state)) {
      state = step(state)
      steps++
    }
    return { state, done: Boolean(done(state)), steps }
  }
}

/**
 * Async variant of `mapOver` -- all transforms run concurrently.
 *
 * @param fn - Async transform function receiving `(item, index)`
 * @returns A function that maps `T[]` to `Promise<U[]>`
 */
export const mapOverAsync = <T, U>(
  fn: (item: T, index: number) => U | Promise<U>,
): (items: readonly T[]) => Promise<U[]> =>
  // Each call is started inside a promise, so a plain function that throws straight away gives
  // a rejected promise and not an exception thrown past .catch().
  (items) => Promise.all(items.map((item, i) => new Promise<U>((resolve) => resolve(fn(item, i)))))

/**
 * Async variant of `filterBy` -- predicates run concurrently.
 *
 * @param pred - Async predicate receiving `(item, index)`
 * @returns A function that filters `T[]` via `Promise<T[]>`
 */
export const filterByAsync = <T>(
  pred: (item: T, index: number) => boolean | Promise<boolean>,
): (items: readonly T[]) => Promise<T[]> =>
  async (items) => {
    const results = await Promise.all(items.map((item, i) => pred(item, i)))
    return items.filter((_, i) => results[i])
  }

/**
 * Async variant of `reduceInto` -- sequential reduction for ordered accumulation.
 *
 * @param reducer - Async reducer receiving `(accumulator, item, index)`
 * @param initial - Starting accumulator value
 * @returns A function that reduces `T[]` to `Promise<A>`
 */
export const reduceIntoAsync = <T, A>(
  reducer: (accumulator: A, item: T, index: number) => A | Promise<A>,
  initial: A,
): (items: readonly T[]) => Promise<A> =>
  async (items) => {
    let acc = initial
    for (let i = 0; i < items.length; i++) {
      acc = await reducer(acc, items[i], i)
    }
    return acc
  }

export default {
  mapOver,
  filterBy,
  reduceInto,
  iterateUntil,
  iterateUntilReport,
  mapOverAsync,
  filterByAsync,
  reduceIntoAsync,
}
