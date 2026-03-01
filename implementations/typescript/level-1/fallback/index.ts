/**
 * fallback — Level 1 Primitive
 * Try the primary function; if it fails, try alternatives in order.
 * Unlike retry (which repeats the same function), fallback tries different functions.
 */

export function fallback<A, B>(...fns: Array<(input: A) => B>): (input: A) => B {
  if (fns.length === 0) {
    throw new TypeError('fallback requires at least one function')
  }
  return (input: A): B => {
    let lastError: unknown
    for (const fn of fns) {
      try {
        return fn(input)
      } catch (err) {
        lastError = err
      }
    }
    throw lastError
  }
}

export function fallbackAsync<A, B>(
  ...fns: Array<(input: A) => B | Promise<B>>
): (input: A) => Promise<B> {
  if (fns.length === 0) {
    throw new TypeError('fallback requires at least one function')
  }
  return async (input: A): Promise<B> => {
    let lastError: unknown
    for (const fn of fns) {
      try {
        return await fn(input)
      } catch (err) {
        lastError = err
      }
    }
    throw lastError
  }
}

export default { fallback, fallbackAsync }
