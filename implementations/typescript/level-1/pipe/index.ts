/**
 * pipe — Level 1 Primitive
 *
 * Left-to-right function composition. The backbone of data flow.
 *
 * **Design decisions:**
 * - Return type is `any` intentionally. TypeScript cannot express variadic
 *   function composition with full type inference (each function's output
 *   type must match the next function's input type, across N functions).
 *   Overloads for 2-10 functions are possible but add significant code
 *   for marginal benefit — the individual primitives are already typed.
 *   Use explicit type annotations at call sites when type safety is needed:
 *   `const fn = pipe<number>(...) as (input: number) => string`
 * - Empty pipe returns identity function.
 * - Single-function pipe returns the function directly (no wrapper overhead).
 */

/**
 * Compose functions left-to-right: `pipe(f, g, h)(x)` === `h(g(f(x)))`.
 *
 * @param fns - Functions to compose
 * @returns A single function that applies all `fns` in sequence
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function pipe<T>(...fns: Array<(arg: any) => any>): (input: T) => any {
  if (fns.length === 0) return (input: T) => input
  if (fns.length === 1) return fns[0]
  return (input: T) => fns.reduce((acc, fn) => fn(acc), input)
}

/**
 * Async variant of `pipe`. Each step is awaited before the next runs.
 */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function pipeAsync<T>(...fns: Array<(arg: any) => any | Promise<any>>): (input: T) => Promise<any> {
  return async (input: T) => {
    let acc: unknown = input
    for (const fn of fns) {
      acc = await fn(acc)
    }
    return acc
  }
}

export default { pipe, pipeAsync }
