/**
 * map — Level 1 Primitive
 *
 * Apply a transformation function to each element in a collection.
 * Pre-allocates the result array for optimal performance.
 */

/**
 * Create a curried map that applies `fn` to each element.
 *
 * @param fn - Transform function receiving (element, index)
 * @returns A function that maps `A[]` to `B[]`
 */
export function map<A, B>(
  fn: (element: A, index: number) => B
): (collection: A[]) => B[] {
  return (collection: A[]): B[] => {
    const len = collection.length
    const result = new Array<B>(len)
    for (let i = 0; i < len; i++) {
      result[i] = fn(collection[i], i)
    }
    return result
  }
}

/**
 * Async variant of `map`. All transforms run concurrently via `Promise.all`.
 *
 * @param fn - Async transform function receiving (element, index)
 * @returns A function that maps `A[]` to `Promise<B[]>`
 */
export function mapAsync<A, B>(
  fn: (element: A, index: number) => B | Promise<B>
): (collection: A[]) => Promise<B[]> {
  return (collection: A[]): Promise<B[]> => {
    const len = collection.length
    const promises = new Array<Promise<B>>(len)
    for (let i = 0; i < len; i++) {
      promises[i] = Promise.resolve(fn(collection[i], i))
    }
    return Promise.all(promises)
  }
}

export default { map, mapAsync }
