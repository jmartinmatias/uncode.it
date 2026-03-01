/**
 * tryCatch — Level 1 Primitive
 * Structured error capture and recovery.
 * Wraps a function so failures are caught and transformed rather than propagated.
 */

export function tryCatch<A, B, C>(
  fn: (input: A) => B,
  handler: (error: unknown, input: A) => C
): (input: A) => B | C {
  return (input: A): B | C => {
    try {
      return fn(input)
    } catch (error) {
      return handler(error, input)
    }
  }
}

export function tryCatchAsync<A, B, C>(
  fn: (input: A) => Promise<B>,
  handler: (error: unknown, input: A) => C | Promise<C>
): (input: A) => Promise<B | C> {
  return async (input: A): Promise<B | C> => {
    try {
      return await fn(input)
    } catch (error) {
      return handler(error, input)
    }
  }
}

export default { tryCatch, tryCatchAsync }
