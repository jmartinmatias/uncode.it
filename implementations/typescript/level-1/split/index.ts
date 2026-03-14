/**
 * split — Level 1 Primitive
 *
 * Fan-out: send one input to multiple functions in parallel. The "broadcast" primitive.
 *
 * **Design decisions:**
 * - Returns `unknown[]` intentionally. Each function in the spread can return
 *   a different type, and TypeScript's variadic generics cannot express
 *   "tuple of return types from a rest parameter of heterogeneous functions"
 *   without overloads for every arity. The intended usage pattern is
 *   `split(...fns)` followed by `join(joiner)` which provides the type
 *   narrowing at the recombination point.
 * - For type-safe fan-out with known arity, use explicit tuple construction.
 */

/**
 * Create a fan-out function that sends `input` to all `fns` and collects results.
 *
 * @param fns - Functions to broadcast the input to
 * @returns A function that returns an array of all results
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

/** Async variant of `split` — all functions run concurrently via `Promise.all`. */
export function splitAsync<A>(
  ...fns: Array<(input: A) => unknown | Promise<unknown>>
): (input: A) => Promise<unknown[]> {
  return async (input: A): Promise<unknown[]> => {
    const promises = fns.map(fn => Promise.resolve(fn(input)))
    return Promise.all(promises)
  }
}

export default { split, splitAsync }
