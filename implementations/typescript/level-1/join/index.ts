/**
 * join — Level 1 Primitive
 * Fan-in: combine multiple values (typically from a split) into one result using a joiner function.
 */

export function join<T extends unknown[], R>(
  joiner: (...args: T) => R
): (values: T) => R {
  return (values: T): R => {
    return joiner(...values)
  }
}

export default { join }
