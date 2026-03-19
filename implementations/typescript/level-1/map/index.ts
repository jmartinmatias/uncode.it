/**
 * map -- Level 1 Primitive
 *
 * Apply a transformation function to each element in a collection.
 * Curried and pipe-friendly: `map(fn)` returns a reusable function.
 */

/**
 * Create a curried map that applies `fn` to each element.
 * Pre-allocates the result array for optimal performance.
 *
 * @param fn - Transform function receiving `(element, index)`
 * @returns A function that maps `A[]` to `B[]`
 */
export const map = <A, B>(
  fn: (element: A, index: number) => B,
): (collection: readonly A[]) => B[] =>
  (collection) => {
    const len = collection.length
    const result = new Array<B>(len)
    for (let i = 0; i < len; i++) {
      result[i] = fn(collection[i], i)
    }
    return result
  }

/**
 * Async variant of `map`. All transforms run concurrently via `Promise.all`.
 *
 * @param fn - Async transform function receiving `(element, index)`
 * @returns A function that maps `A[]` to `Promise<B[]>`
 */
export const mapAsync = <A, B>(
  fn: (element: A, index: number) => B | Promise<B>,
): (collection: readonly A[]) => Promise<B[]> =>
  (collection) => {
    const len = collection.length
    const promises = new Array<B | Promise<B>>(len)
    for (let i = 0; i < len; i++) {
      promises[i] = fn(collection[i], i)
    }
    return Promise.all(promises)
  }

export default { map, mapAsync }
