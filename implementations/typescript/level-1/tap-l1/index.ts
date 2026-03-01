/**
 * tap — Level 1 Primitive
 * Execute a side-effect function without altering the data flow. The "peek" primitive.
 */

export function tap<A>(fn: (value: A) => unknown): (value: A) => A {
  return (value: A): A => {
    fn(value)
    return value
  }
}

export function tapAsync<A>(fn: (value: A) => unknown | Promise<unknown>): (value: A) => Promise<A> {
  return async (value: A): Promise<A> => {
    await fn(value)
    return value
  }
}

export default { tap, tapAsync }
