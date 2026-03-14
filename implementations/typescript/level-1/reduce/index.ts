/**
 * reduce — Level 1 Primitive
 *
 * Accumulate a collection into a single value.
 *
 * Provides two overloads:
 * - With `initialValue`: `B` can differ from `A`
 * - Without `initialValue`: operates as `A -> A` (same type), matching
 *   native `Array.prototype.reduce` behavior. Single-element arrays
 *   return the element directly without calling the reducer.
 */

/**
 * Reduce with an initial value — accumulator type `B` can differ from element type `A`.
 */
export function reduce<A, B>(
  reducer: (accumulator: B, element: A, index: number) => B,
  initialValue: B
): (collection: A[]) => B

/**
 * Reduce without an initial value — accumulator and element must be the same type.
 * Throws `TypeError` on empty arrays.
 */
export function reduce<A>(
  reducer: (accumulator: A, element: A, index: number) => A
): (collection: A[]) => A

export function reduce<A, B>(
  reducer: (accumulator: A | B, element: A, index: number) => A | B,
  initialValue?: B
): (collection: A[]) => A | B {
  return (collection: A[]): A | B => {
    if (initialValue === undefined) {
      if (collection.length === 0) {
        throw new TypeError('Reduce of empty array with no initial value')
      }
      if (collection.length === 1) {
        return collection[0]
      }
      let acc: A | B = collection[0]
      for (let i = 1; i < collection.length; i++) {
        acc = reducer(acc, collection[i], i)
      }
      return acc
    }
    let acc: A | B = initialValue
    for (let i = 0; i < collection.length; i++) {
      acc = reducer(acc, collection[i], i)
    }
    return acc
  }
}

/**
 * Async variant of `reduce`. The reducer is awaited on each step (sequential).
 */
export function reduceAsync<A, B>(
  reducer: (accumulator: B, element: A, index: number) => B | Promise<B>,
  initialValue: B
): (collection: A[]) => Promise<B>

export function reduceAsync<A>(
  reducer: (accumulator: A, element: A, index: number) => A | Promise<A>
): (collection: A[]) => Promise<A>

export function reduceAsync<A, B>(
  reducer: (accumulator: A | B, element: A, index: number) => (A | B) | Promise<A | B>,
  initialValue?: B
): (collection: A[]) => Promise<A | B> {
  return async (collection: A[]): Promise<A | B> => {
    if (initialValue === undefined) {
      if (collection.length === 0) {
        throw new TypeError('Reduce of empty array with no initial value')
      }
      if (collection.length === 1) {
        return collection[0]
      }
      let acc: A | B = collection[0]
      for (let i = 1; i < collection.length; i++) {
        acc = await reducer(acc, collection[i], i)
      }
      return acc
    }
    let acc: A | B = initialValue
    for (let i = 0; i < collection.length; i++) {
      acc = await reducer(acc, collection[i], i)
    }
    return acc
  }
}

export default { reduce, reduceAsync }
