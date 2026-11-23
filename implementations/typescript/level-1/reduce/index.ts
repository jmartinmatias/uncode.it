/**
 * reduce -- Level 1 Primitive
 *
 * Accumulate a collection into a single value.
 * Curried and pipe-friendly: `reduce(reducer, init)` returns a reusable function.
 */

/**
 * Reduce with an initial value -- accumulator type `B` can differ from element type `A`.
 */
export function reduce<A, B>(
  reducer: (accumulator: B, element: A, index: number) => B,
  initialValue: B,
): (collection: readonly A[]) => B

/**
 * Reduce without an initial value -- accumulator and element share the same type.
 * Throws `TypeError` on empty collections. Single-element collections return
 * the element without calling the reducer.
 */
export function reduce<A>(
  reducer: (accumulator: A, element: A, index: number) => A,
): (collection: readonly A[]) => A

export function reduce<A, B>(
  reducer: (accumulator: A | B, element: A, index: number) => A | B,
  ...init: [B?]
): (collection: readonly A[]) => A | B {
  // Whether a start value was given is read from the call, not from the value: an explicit
  // `undefined` is a start value. Before, reduce(f, undefined) silently used the first element.
  const hasInitial = init.length > 0
  const initialValue = init[0] as B
  return (collection) => {
    if (!hasInitial) {
      if (collection.length === 0) {
        throw new TypeError('Reduce of empty array with no initial value')
      }
      if (collection.length === 1) return collection[0]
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
 * Async variant of `reduce`. The reducer is awaited sequentially.
 */
export function reduceAsync<A, B>(
  reducer: (accumulator: B, element: A, index: number) => B | Promise<B>,
  initialValue: B,
): (collection: readonly A[]) => Promise<B>

export function reduceAsync<A>(
  reducer: (accumulator: A, element: A, index: number) => A | Promise<A>,
): (collection: readonly A[]) => Promise<A>

export function reduceAsync<A, B>(
  reducer: (accumulator: A | B, element: A, index: number) => (A | B) | Promise<A | B>,
  ...init: [B?]
): (collection: readonly A[]) => Promise<A | B> {
  const hasInitial = init.length > 0
  const initialValue = init[0] as B
  return async (collection) => {
    if (!hasInitial) {
      if (collection.length === 0) {
        throw new TypeError('Reduce of empty array with no initial value')
      }
      if (collection.length === 1) return collection[0]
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
