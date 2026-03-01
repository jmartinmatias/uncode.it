/**
 * and — Level 0 Primitive
 * Logical conjunction with short-circuit evaluation
 */

// Direct conjunction (short-circuits on first false)
export function and(a: boolean, b: boolean | (() => boolean)): boolean {
  if (!a) return false
  return typeof b === 'function' ? b() : b
}

// Predicate combiner: both predicates must return true
export function andFn<T>(
  pred1: (x: T) => boolean,
  pred2: (x: T) => boolean
): (x: T) => boolean {
  return (x: T) => pred1(x) && pred2(x)
}

// N-ary: all predicates must be true (short-circuits at first false)
export function andAll<T>(
  ...predicates: Array<(x: T) => boolean>
): (x: T) => boolean {
  return (x: T) => {
    for (const pred of predicates) {
      if (!pred(x)) return false
    }
    return true // vacuous truth if empty
  }
}

export default { and, andFn, andAll }
