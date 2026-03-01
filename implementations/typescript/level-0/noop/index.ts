/**
 * noop — Level 0 Primitive
 * The "do nothing" function. Accepts any arguments, returns undefined.
 * The zero element of side-effect composition.
 */

export function noop(..._args: unknown[]): void {
  // intentionally empty — no side effects, no return value
}

export default noop
