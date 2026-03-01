/**
 * filter — Level 1 Primitive
 * Keep only elements that satisfy a predicate
 */

export function filter<A>(
  predicate: (element: A, index: number) => unknown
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

export function filterAsync<A>(
  predicate: (element: A, index: number) => unknown | Promise<unknown>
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
