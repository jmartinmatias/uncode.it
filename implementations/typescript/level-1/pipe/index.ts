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
 * Typed for up to eight functions, each step's output the next one's input. Until 29 Nov 2026
 * every step was `(arg: unknown) => unknown`, so under strict type checking no typed function, such
 * as `(x: number) => x + 1`, could be passed at all; the result was always `unknown`.
 *
 * @param fns - Functions to compose in left-to-right order
 * @returns A single function that applies all `fns` in sequence
 */
export function pipe<T = unknown>(): (input: T) => T
export function pipe<A, B>(f1: Fn<A, B>): (input: A) => B
export function pipe<A, B, C>(f1: Fn<A, B>, f2: Fn<B, C>): (input: A) => C
export function pipe<A, B, C, D>(f1: Fn<A, B>, f2: Fn<B, C>, f3: Fn<C, D>): (input: A) => D
export function pipe<A, B, C, D, E>(f1: Fn<A, B>, f2: Fn<B, C>, f3: Fn<C, D>, f4: Fn<D, E>): (input: A) => E
export function pipe<A, B, C, D, E, F>(f1: Fn<A, B>, f2: Fn<B, C>, f3: Fn<C, D>, f4: Fn<D, E>, f5: Fn<E, F>): (input: A) => F
export function pipe<A, B, C, D, E, F, G>(f1: Fn<A, B>, f2: Fn<B, C>, f3: Fn<C, D>, f4: Fn<D, E>, f5: Fn<E, F>, f6: Fn<F, G>): (input: A) => G
export function pipe<A, B, C, D, E, F, G, H>(f1: Fn<A, B>, f2: Fn<B, C>, f3: Fn<C, D>, f4: Fn<D, E>, f5: Fn<E, F>, f6: Fn<F, G>, f7: Fn<G, H>): (input: A) => H
export function pipe<A, B, C, D, E, F, G, H, I>(f1: Fn<A, B>, f2: Fn<B, C>, f3: Fn<C, D>, f4: Fn<D, E>, f5: Fn<E, F>, f6: Fn<F, G>, f7: Fn<G, H>, f8: Fn<H, I>): (input: A) => I
export function pipe(...fns: Fn<any, any>[]): (input: any) => any
export function pipe(...fns: Fn<any, any>[]): (input: any) => any {
  if (fns.length === 0) return (input: unknown) => input
  if (fns.length === 1) return fns[0]
  return (input: unknown) => fns.reduce((acc, fn) => fn(acc), input)
}

/**
 * Async variant of `pipe`. Each step is awaited before passing to the next,
 * enabling mixed sync/async function chains. A step may take any input (until 29 Nov 2026 it had
 * to take `unknown`, so typed steps could not be passed under strict type checking).
 *
 * @param fns - Functions to compose (may return values or Promises)
 * @returns An async function that applies all `fns` in sequence
 */
export const pipeAsync = <T = unknown>(
  ...fns: Array<(arg: any) => unknown>
): ((input: T) => Promise<unknown>) =>
  async (input: T) => {
    let acc: unknown = input
    for (const fn of fns) {
      acc = await fn(acc)
    }
    return acc
  }

export default { pipe, pipeAsync }
