/**
 * lens — Level 2 Primitive
 * Functional lens: get/set/over for nested immutable updates.
 * Composes with other lenses for deep access.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

/** A lens focusing on a value of type A within a structure of type S. */
export interface Lens<S, A> {
  /** Get the focused value from the source. */
  get(source: S): A
  /** Set the focused value, returning a new source (immutable). */
  set(source: S, value: A): S
}

// ─── Core factory ────────────────────────────────────────────────────────────

/**
 * Create a lens from a getter and an immutable setter.
 *
 * @example
 * const nameLens = lens(
 *   (user: User) => user.name,
 *   (user, name) => ({ ...user, name }),
 * )
 */
export function lens<S, A>(
  getter: (source: S) => A,
  setter: (source: S, value: A) => S,
): Lens<S, A> {
  return { get: getter, set: setter }
}

// ─── Operations ──────────────────────────────────────────────────────────────

/** Read through a lens. */
export function get<S, A>(l: Lens<S, A>, source: S): A {
  return l.get(source)
}

/** Write through a lens (immutable). */
export function set<S, A>(l: Lens<S, A>, source: S, value: A): S {
  return l.set(source, value)
}

/**
 * Modify the focused value via a function (immutable).
 *
 * @example
 * modify(ageLens, user, age => age + 1)
 */
export function modify<S, A>(l: Lens<S, A>, source: S, fn: (value: A) => A): S {
  return l.set(source, fn(l.get(source)))
}

/** Alias for modify -- functional "over". */
export const over = modify

// ─── Composition ─────────────────────────────────────────────────────────────

/**
 * Compose two lenses: outer focuses on A inside S, inner focuses on B inside A.
 * Result focuses on B inside S.
 *
 * @example
 * const addressLens = lens(u => u.address, (u, a) => ({ ...u, address: a }))
 * const cityLens   = lens(a => a.city, (a, c) => ({ ...a, city: c }))
 * const userCity   = composeLens(addressLens, cityLens)
 */
export function composeLens<S, A, B>(outer: Lens<S, A>, inner: Lens<A, B>): Lens<S, B> {
  return lens<S, B>(
    (source) => inner.get(outer.get(source)),
    (source, value) => outer.set(source, inner.set(outer.get(source), value)),
  )
}

// ─── Convenience factories ───────────────────────────────────────────────────

/**
 * Create a lens for a specific property key.
 *
 * @example
 * const nameLens = prop<User, 'name'>('name')
 */
export function prop<S, K extends keyof S>(key: K): Lens<S, S[K]> {
  return lens(
    (source: S) => source[key],
    (source: S, value: S[K]) => {
      // Already there: hand back the same object. Object.is, so that -0 over 0 is a change.
      if (Object.is(source[key], value)) return source
      return { ...source, [key]: value } as S
    },
  )
}

/**
 * Create a lens that focuses on an array element at a given index.
 *
 * @example
 * const second = index<number>(1)
 * get(second, [10, 20, 30]) // 20
 */
/** Whether `i` is a position of `arr`: a whole number from 0 up to, not including, its length. */
function inside(arr: readonly unknown[], i: number): boolean {
  return Number.isInteger(i) && i >= 0 && i < arr.length
}

export function index<T>(i: number): Lens<readonly T[], T> {
  return lens(
    (arr: readonly T[]) => (inside(arr, i) ? arr[i] : (undefined as T)),
    (arr: readonly T[], value: T) => {
      // Outside the array there is no position to set: nothing changes. Writing there would
      // leave holes, or hang a stray property on the array for -1 or 0.5.
      if (!inside(arr, i) || Object.is(arr[i], value)) return arr
      const copy = [...arr]
      copy[i] = value
      return copy
    },
  )
}

export default { lens, get, set, modify, over, composeLens, prop, index }
