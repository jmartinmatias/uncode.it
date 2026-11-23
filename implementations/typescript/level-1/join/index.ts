/**
 * join — Level 1 Primitive
 * Fan-in: combine multiple values (typically from a split) into one result using a joiner function.
 */

export function join<T extends unknown[], R>(
  joiner: (...args: T) => R
): (values: T) => R {
  return (values: T): R => {
    // The values must be a list. A string would otherwise be taken as a list of its characters.
    if (!Array.isArray(values)) {
      throw new TypeError('join: the values must be an array')
    }
    // Too few values would reach the joiner as `undefined`, and (a, b) => a + b would quietly
    // give NaN. joiner.length counts the parameters the joiner requires.
    if (values.length < joiner.length) {
      throw new TypeError(`join: the joiner needs ${joiner.length} values, got ${values.length}`)
    }
    return joiner(...values)
  }
}

export default { join }
