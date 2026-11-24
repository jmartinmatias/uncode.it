/**
 * option — Level 2 Primitive
 * Null-safe optional values.
 * Eliminates null pointer exceptions by encoding "nothing" as a first-class value type.
 *
 * option<T> = Some(T) | None
 */

// Laws proved in Lean (option section of proofs/lean/Uncode/Level2.lean), about a model: the
// functor and monad laws for map and flatMap, nothing stays nothing and no later function is
// used, the filter laws, fold loses nothing. This code is tested against them, not proved.
//
// null and undefined are values: some(null) is a Some. (Scenario S9 once said otherwise; that
// would break the monad's left identity law.) Use fromNullable to turn null into nothing.

// ─── Types ───────────────────────────────────────────────────────────────────

export type Option<T> = Some<T> | None

export interface Some<T> {
  readonly kind: 'some'
  readonly value: T
}

export interface None {
  readonly kind: 'none'
}

// ─── Constructors ────────────────────────────────────────────────────────────

export function some<T>(value: T): Some<T> {
  return { kind: 'some', value }
}

const NONE: None = { kind: 'none' }

export function none(): None {
  return NONE
}

// ─── Type guards ─────────────────────────────────────────────────────────────

export function isSome<T>(option: Option<T>): option is Some<T> {
  return option.kind === 'some'
}

export function isNone<T>(option: Option<T>): option is None {
  return option.kind === 'none'
}

// ─── Unwrapping ──────────────────────────────────────────────────────────────

export function unwrap<T>(option: Option<T>): T {
  if (option.kind === 'some') return option.value
  throw new Error('Called unwrap on None')
}

export function unwrapOr<T>(option: Option<T>, defaultValue: T): T {
  return option.kind === 'some' ? option.value : defaultValue
}

// ─── Functor / Monad ─────────────────────────────────────────────────────────

export function map<T, U>(option: Option<T>, fn: (value: T) => U): Option<U> {
  return option.kind === 'some' ? some(fn(option.value)) : option
}

export function flatMap<T, U>(option: Option<T>, fn: (value: T) => Option<U>): Option<U> {
  return option.kind === 'some' ? fn(option.value) : option
}

export function filter<T>(option: Option<T>, predicate: (value: T) => boolean): Option<T> {
  if (option.kind === 'none') return option
  return predicate(option.value) ? option : none()
}

// ─── Fold ────────────────────────────────────────────────────────────────────

export function fold<T, R>(
  option: Option<T>,
  whenNone: () => R,
  whenSome: (value: T) => R,
): R {
  return option.kind === 'some' ? whenSome(option.value) : whenNone()
}

// ─── Combinators ─────────────────────────────────────────────────────────────

/** Equal, where a thing always equals itself (NaN included). */
const same = (a: unknown, b: unknown): boolean => a === b || (a !== a && b !== b)

/**
 * Compare two options. Nothing equals nothing; a value never equals nothing. Values are
 * compared with `===` unless a function is given. An option always equals itself.
 */
export function equals<T>(
  opt1: Option<T>,
  opt2: Option<T>,
  eqFn?: (a: T, b: T) => boolean,
): boolean {
  const eq = eqFn ?? same
  if (opt1.kind === 'some' && opt2.kind === 'some') return eq(opt1.value, opt2.value)
  if (opt1.kind === 'none' && opt2.kind === 'none') return true
  return false
}

/** Convert nullable value to Option. */
export function fromNullable<T>(value: T | null | undefined): Option<T> {
  return value == null ? none() : some(value)
}

/** Convert Option to nullable. */
export function toNullable<T>(option: Option<T>): T | null {
  return option.kind === 'some' ? option.value : null
}

export default {
  some, none, isSome, isNone,
  unwrap, unwrapOr,
  map, flatMap, filter,
  fold, equals,
  fromNullable, toNullable,
}
