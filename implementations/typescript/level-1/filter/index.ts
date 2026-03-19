/**
 * filter -- Level 1 Primitive
 *
 * Keep only elements that satisfy a predicate.
 * Curried and pipe-friendly: `filter(predicate)` returns a reusable function.
 */

/**
 * Create a curried filter that keeps elements where `predicate` returns truthy.
 *
 * @param predicate - Test function receiving `(element, index)`
 * @returns A function that filters any `Iterable<A>` into `A[]`
 */
export const filter = <A>(
  predicate: (element: A, index: number) => boolean,
): (collection: Iterable<A>) => A[] =>
  (collection) => {
    const result: A[] = []
    let index = 0
    for (const element of collection) {
      if (predicate(element, index)) {
        result.push(element)
      }
      index++
    }
    return result
  }

/**
 * Async variant of `filter`. Predicates are evaluated sequentially to
 * preserve deterministic ordering when predicates have side effects.
 *
 * @param predicate - Async test function receiving `(element, index)`
 * @returns A function that filters any `Iterable<A>` into `Promise<A[]>`
 */
export const filterAsync = <A>(
  predicate: (element: A, index: number) => boolean | Promise<boolean>,
): (collection: Iterable<A>) => Promise<A[]> =>
  async (collection) => {
    const result: A[] = []
    let index = 0
    for (const element of collection) {
      if (await predicate(element, index)) {
        result.push(element)
      }
      index++
    }
    return result
  }

export default { filter, filterAsync }
