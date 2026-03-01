/**
 * tap — Level 0 Primitive
 * Execute a side-effect without changing the value flow.
 * The controlled window for impurity in a pure pipeline.
 */

/**
 * Returns a function that:
 * 1. Calls fn(value) for its side effect
 * 2. Ignores fn's return value
 * 3. Returns the original value unchanged
 *
 * tap is the ONLY Level 0 primitive that permits side effects.
 */
export function tap<T>(fn: (value: T) => unknown): (value: T) => T {
  return (value: T): T => {
    fn(value);
    return value;
  };
}

export default tap;
