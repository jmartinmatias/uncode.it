/**
 * split -- Level 1 Primitive
 *
 * Fan-out: send one input to multiple functions, collect all results.
 * The "broadcast" primitive -- inverse of join.
 */

/**
 * Create a fan-out function that sends `input` to all `fns` and collects results.
 * Results are ordered by function index, not completion time.
 *
 * @param fns - Functions to broadcast the input to
 * @returns A composable function that returns a tuple of all results
 */
export const split = <A>(
  ...fns: ReadonlyArray<(input: A) => unknown>
): (input: A) => unknown[] =>
  (input) => fns.map((fn) => fn(input))

/**
 * Async variant of `split`. All functions run concurrently via `Promise.all`,
 * preserving order by function index.
 *
 * @param fns - Async (or sync) functions to broadcast the input to
 * @returns A composable async function that returns a tuple of all results
 */
export const splitAsync = <A>(
  ...fns: ReadonlyArray<(input: A) => unknown | Promise<unknown>>
): (input: A) => Promise<unknown[]> =>
  // Each function is started inside a promise, so one that throws straight away gives a rejected
  // promise like any other failure. Before, such a throw escaped from the call itself, past any
  // .catch() on the result.
  (input) => Promise.all(fns.map((fn) => new Promise((resolve) => resolve(fn(input)))))

export default { split, splitAsync }
