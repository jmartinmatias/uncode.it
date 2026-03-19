/**
 * pipe -- Level 1 Primitive
 *
 * Left-to-right function composition. The backbone of data flow.
 * `pipe(f, g, h)(x)` === `h(g(f(x)))`.
 */

/** A unary function from A to B. */
type Fn<A = unknown, B = unknown> = (arg: A) => B

/**
 * Compose functions left-to-right. Each function's output feeds the next.
 *
 * - Empty pipe returns the identity function.
 * - Single-function pipe returns that function directly (no wrapper overhead).
 * - Errors propagate naturally; subsequent functions are not called.
 *
 * @param fns - Functions to compose in left-to-right order
 * @returns A single function that applies all `fns` in sequence
 */
export const pipe = <T = unknown>(...fns: Fn[]): ((input: T) => unknown) => {
  if (fns.length === 0) return (input: T) => input
  if (fns.length === 1) return fns[0] as (input: T) => unknown
  return (input: T) => fns.reduce((acc, fn) => fn(acc), input as unknown)
}

/**
 * Async variant of `pipe`. Each step is awaited before passing to the next,
 * enabling mixed sync/async function chains.
 *
 * @param fns - Functions to compose (may return values or Promises)
 * @returns An async function that applies all `fns` in sequence
 */
export const pipeAsync = <T = unknown>(
  ...fns: Array<(arg: unknown) => unknown | Promise<unknown>>
): ((input: T) => Promise<unknown>) =>
  async (input: T) => {
    let acc: unknown = input
    for (const fn of fns) {
      acc = await fn(acc)
    }
    return acc
  }

export default { pipe, pipeAsync }
