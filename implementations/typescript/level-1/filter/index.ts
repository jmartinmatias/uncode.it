/**
 * filter — Level 1 Primitive
 *
 * Keep only elements that satisfy a predicate.
 * Accepts any `Iterable<A>` and returns `A[]` — arrays are the universal
 * composable collection type in TypeScript pipelines.
 */

/**
 * Create a curried filter that keeps elements where `predicate` returns true.
 *
 * @param predicate - Test function; must return `boolean`
 * @returns A function that filters any `Iterable<A>` into `A[]`
 */
export function filter<A>(
  predicate: (element: A, index: number) => boolean
): (collection: Iterable<A>) => A[] {
  return (collection: Iterable<A>): A[] => {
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
}

/**
 * Async variant of `filter`. Predicates are evaluated sequentially to
 * preserve deterministic ordering when predicates have side effects.
 *
 * @param predicate - Async test function; must resolve to `boolean`
 * @returns A function that filters any `Iterable<A>` into `Promise<A[]>`
 */
export function filterAsync<A>(
  predicate: (element: A, index: number) => boolean | Promise<boolean>
): (collection: Iterable<A>) => Promise<A[]> {
  return async (collection: Iterable<A>): Promise<A[]> => {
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
}

export default { filter, filterAsync }
