/**
 * lens — Level 2 Primitive
 * Functional lens: get/set/over for nested immutable updates.
 * Composes with other lenses for deep access.
 */

// ─── Types ───────────────────────────────────────────────────────────────────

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

/** Modify the focused value via a function (immutable). */
export function modify<S, A>(l: Lens<S, A>, source: S, fn: (value: A) => A): S {
  return l.set(source, fn(l.get(source)))
}

/** Alias for modify — functional "over". */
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
 * get(userCity, user)          // user.address.city
 * set(userCity, user, 'NYC')   // { ...user, address: { ...user.address, city: 'NYC' } }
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
    (source: S, value: S[K]) => ({ ...source, [key]: value } as S),
  )
}

/**
 * Create a lens that focuses on an array index.
 */
export function index<T>(i: number): Lens<T[], T> {
  return lens(
    (arr: T[]) => arr[i],
    (arr: T[], value: T) => {
      const copy = [...arr]
      copy[i] = value
      return copy
    },
  )
}

export default { lens, get, set, modify, over, composeLens, prop, index }
