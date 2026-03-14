/**
 * result — Level 2 Primitive
 * Error handling without exceptions.
 * Represents computation outcomes (success or failure) as first-class values.
 *
 * result<T, E> = Ok(T) | Err(E)
 */

// ─── Types ───────────────────────────────────────────────────────────────────

export type Result<T, E> = Ok<T> | Err<E>

export interface Ok<T> {
  readonly kind: 'ok'
  readonly value: T
}

export interface Err<E> {
  readonly kind: 'err'
  readonly error: E
}

// ─── Constructors ────────────────────────────────────────────────────────────

export function ok<T>(value: T): Ok<T> {
  return { kind: 'ok', value }
}

export function err<E>(error: E): Err<E> {
  return { kind: 'err', error }
}

// ─── Type guards ─────────────────────────────────────────────────────────────

export function isOk<T, E>(result: Result<T, E>): result is Ok<T> {
  return result.kind === 'ok'
}

export function isErr<T, E>(result: Result<T, E>): result is Err<E> {
  return result.kind === 'err'
}

// ─── Unwrapping ──────────────────────────────────────────────────────────────

export function unwrap<T, E>(result: Result<T, E>): T {
  if (result.kind === 'ok') return result.value
  throw new Error(`Called unwrap on Err: ${String(result.error)}`)
}

export function unwrapOr<T, E>(result: Result<T, E>, defaultValue: T): T {
  return result.kind === 'ok' ? result.value : defaultValue
}

export function unwrapErr<T, E>(result: Result<T, E>): E {
  if (result.kind === 'err') return result.error
  throw new Error('Called unwrapErr on Ok')
}

// ─── Functor / Monad ─────────────────────────────────────────────────────────

export function map<T, U, E>(result: Result<T, E>, fn: (value: T) => U): Result<U, E> {
  return result.kind === 'ok' ? ok(fn(result.value)) : result
}

export function mapErr<T, E, F>(result: Result<T, E>, fn: (error: E) => F): Result<T, F> {
  return result.kind === 'err' ? err(fn(result.error)) : result
}

export function flatMap<T, U, E>(result: Result<T, E>, fn: (value: T) => Result<U, E>): Result<U, E> {
  return result.kind === 'ok' ? fn(result.value) : result
}

export function flatMapErr<T, E, F>(result: Result<T, E>, fn: (error: E) => Result<T, F>): Result<T, F> {
  return result.kind === 'err' ? fn(result.error) : result
}

/** Alias for flatMap — sequential composition. */
export const andThen = flatMap

/** If Err, apply recovery function returning Result; pass through Ok. */
export const orElse = flatMapErr

// ─── Fold ────────────────────────────────────────────────────────────────────

export function fold<T, E, R>(
  result: Result<T, E>,
  whenErr: (error: E) => R,
  whenOk: (value: T) => R,
): R {
  return result.kind === 'ok' ? whenOk(result.value) : whenErr(result.error)
}

// ─── tryCatch ────────────────────────────────────────────────────────────────

export function tryCatch<T>(fn: () => T): Result<T, unknown> {
  try {
    return ok(fn())
  } catch (e) {
    return err(e)
  }
}

export async function tryCatchAsync<T>(fn: () => Promise<T>): Promise<Result<T, unknown>> {
  try {
    return ok(await fn())
  } catch (e) {
    return err(e)
  }
}

// ─── Combinators ─────────────────────────────────────────────────────────────

export function all<T, E>(results: Result<T, E>[]): Result<T[], E> {
  const values: T[] = []
  for (const r of results) {
    if (r.kind === 'err') return r
    values.push(r.value)
  }
  return ok(values)
}

export function equals<T, E>(
  res1: Result<T, E>,
  res2: Result<T, E>,
  eqFn?: (a: T, b: T) => boolean,
): boolean {
  const eq = eqFn ?? ((a: T, b: T) => a === b)
  if (res1.kind === 'ok' && res2.kind === 'ok') return eq(res1.value, res2.value)
  if (res1.kind === 'err' && res2.kind === 'err') return res1.error === res2.error
  return false
}

export default {
  ok, err, isOk, isErr,
  unwrap, unwrapOr, unwrapErr,
  map, mapErr, flatMap, flatMapErr,
  andThen, orElse,
  fold, tryCatch, tryCatchAsync,
  all, equals,
}
