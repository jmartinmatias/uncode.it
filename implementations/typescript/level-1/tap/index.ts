/**
 * tap -- Level 1 Primitive
 *
 * Execute a side-effect function without altering the data flow.
 * The "peek" primitive: observe, log, debug, or trigger effects
 * while the value passes through unchanged.
 */

/**
 * Create a pass-through function that executes a side effect.
 *
 * Calls `fn(value)` for the side effect, then returns `value` unchanged.
 * If `fn` throws, the error propagates naturally.
 * `fn` is called exactly once per invocation.
 *
 * @param fn - Side-effect function; its return value is ignored
 * @returns A function that passes its input through after calling `fn`
 */
export function tap<A>(fn: (value: A) => unknown): (value: A) => A {
  return (value: A): A => {
    fn(value)
    return value
  }
}

/**
 * Async variant of `tap`. Awaits `fn` before returning the original value.
 *
 * @param fn - Sync or async side-effect function; its return value is ignored
 * @returns An async function that passes its input through after awaiting `fn`
 */
export function tapAsync<A>(
  fn: (value: A) => unknown | Promise<unknown>,
): (value: A) => Promise<A> {
  return async (value: A): Promise<A> => {
    await fn(value)
    return value
  }
}

export default { tap, tapAsync }
