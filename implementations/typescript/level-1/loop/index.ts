/**
 * loop — Level 1 Primitive
 * Composable iteration: transform, filter, accumulate, iterate-until
 */

export function mapOver<T, U>(
  fn: (item: T, index: number) => U
): (items: T[]) => U[] {
  return (items: T[]): U[] => items.map((item, index) => fn(item, index))
}

export function filterBy<T>(
  pred: (item: T, index: number) => boolean
): (items: T[]) => T[] {
  return (items: T[]): T[] => items.filter((item, index) => pred(item, index))
}

export function reduceInto<T, A>(
  reducer: (accumulator: A, item: T, index: number) => A,
  initial: A
): (items: T[]) => A {
  return (items: T[]): A =>
    items.reduce((acc, item, index) => reducer(acc, item, index), initial)
}

export function iterateUntil<S>(
  step: (state: S) => S,
  done: (state: S) => boolean,
  maxIter: number = 10000
): (initial: S) => S {
  return (initial: S): S => {
    let state = initial
    let iterations = 0
    while (!done(state) && iterations < maxIter) {
      state = step(state)
      iterations++
    }
    return state
  }
}

export function mapOverAsync<T, U>(
  fn: (item: T, index: number) => U | Promise<U>
): (items: T[]) => Promise<U[]> {
  return async (items: T[]): Promise<U[]> =>
    Promise.all(items.map((item, index) => fn(item, index)))
}

export function filterByAsync<T>(
  pred: (item: T, index: number) => boolean | Promise<boolean>
): (items: T[]) => Promise<T[]> {
  return async (items: T[]): Promise<T[]> => {
    const results = await Promise.all(
      items.map((item, index) => pred(item, index))
    )
    return items.filter((_, index) => results[index])
  }
}

export function reduceIntoAsync<T, A>(
  reducer: (accumulator: A, item: T, index: number) => A | Promise<A>,
  initial: A
): (items: T[]) => Promise<A> {
  return async (items: T[]): Promise<A> => {
    let acc = initial
    for (let i = 0; i < items.length; i++) {
      acc = await reducer(acc, items[i], i)
    }
    return acc
  }
}

export default {
  mapOver,
  filterBy,
  reduceInto,
  iterateUntil,
  mapOverAsync,
  filterByAsync,
  reduceIntoAsync,
}
