/**
 * split — Level 1 Primitive
 * Fan-out: send one input to multiple functions in parallel. The "broadcast" primitive.
 */

export function split<A>(
  ...fns: Array<(input: A) => unknown>
): (input: A) => unknown[] {
  return (input: A): unknown[] => {
    const result: unknown[] = []
    for (const fn of fns) {
      result.push(fn(input))
    }
    return result
  }
}

export function splitAsync<A>(
  ...fns: Array<(input: A) => unknown | Promise<unknown>>
): (input: A) => Promise<unknown[]> {
  return async (input: A): Promise<unknown[]> => {
    const promises = fns.map(fn => Promise.resolve(fn(input)))
    return Promise.all(promises)
  }
}

export default { split, splitAsync }
