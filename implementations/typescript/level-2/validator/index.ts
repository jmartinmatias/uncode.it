/**
 * validator — Level 2 Primitive
 * Composable validation chains that collect all errors (no short-circuit).
 *
 * Rules proved in Lean (validator section of proofs/lean/Uncode/Level2.lean), about a model:
 * it passes exactly when every rule passes, and then gives the value back as it was; its
 * messages are those of the failing rules, in order, none invented and none dropped;
 * `.and` is the rules of both, in order. This code is tested against those rules, not proved.
 *
 * Not here: the spec's stop-at-first-error `validate`, `or` and `map`. Python has those and
 * not this collect-all form; Go, Rust and lunna have both. See specs/level-2/validator/SPEC.md.
 */

// ─── Result types ────────────────────────────────────────────────────────────

/** The result of a validation: either ok (with the value) or err (with error messages). */
export type ValidationResult<T> =
  | { readonly kind: 'ok'; isOk(): true; getOrElse(fallback: T): T; getErrors(): string[] }
  | { readonly kind: 'err'; isOk(): false; getOrElse(fallback: T): T; getErrors(): string[] }

function makeOk<T>(value: T): ValidationResult<T> {
  return {
    kind: 'ok' as const,
    isOk: () => true as const,
    getOrElse: () => value,
    getErrors: () => [],
  }
}

function makeErr<T>(errors: readonly string[]): ValidationResult<T> {
  const frozenErrors = Object.freeze([...errors]) as string[]
  return {
    kind: 'err' as const,
    isOk: () => false as const,
    getOrElse: (fallback: T) => fallback,
    getErrors: () => frozenErrors,
  }
}

// ─── Rule definition ─────────────────────────────────────────────────────────

/** A synchronous validation rule. */
export interface Rule<T> {
  readonly check: (value: T) => boolean
  readonly message: string | ((value: T) => string)
}

/** An async-capable validation rule. */
export interface AsyncRule<T> {
  readonly check: (value: T) => boolean | Promise<boolean>
  readonly message: string | ((value: T) => string)
}

const resolveMessage = <T>(msg: string | ((v: T) => string), value: T): string =>
  typeof msg === 'function' ? msg(value) : msg

// ─── Sync Validator ───────────────────────────────────────────────────────────

/** Symbol used to store rules privately. */
const RULES = Symbol('validator.rules')

/** A callable validator that also supports `.and()` composition. */
export interface Validator<T> {
  (value: T): ValidationResult<T>
  /** Compose with another validator, combining all rules. */
  and(other: Validator<T>): Validator<T>
  /** @internal */
  [RULES]: readonly Rule<T>[]
}

function buildValidator<T>(rules: readonly Rule<T>[]): Validator<T> {
  const fn = (value: T): ValidationResult<T> => {
    const errors: string[] = []
    for (const rule of rules) {
      const passed: unknown = rule.check(value)
      if (passed !== null && typeof passed === 'object' && typeof (passed as { then?: unknown }).then === 'function') {
        // A promise is always "truthy", so an async check would pass everything, unchecked.
        ;(passed as Promise<unknown>).catch(() => {})
        throw new TypeError('validator: a check returned a promise; use validatorAsync for async checks')
      }
      if (!passed) {
        errors.push(resolveMessage(rule.message, value))
      }
    }
    return errors.length > 0 ? makeErr<T>(errors) : makeOk(value)
  }

  return Object.assign(fn, {
    and: (other: Validator<T>): Validator<T> =>
      buildValidator([...rules, ...other[RULES]]),
    [RULES]: rules,
  }) as Validator<T>
}

/**
 * Create a validator from one or more rule objects.
 * All rules are checked -- errors are collected (no short-circuit).
 *
 * @example
 * const v = validator({ check: x => x > 0, message: 'must be positive' })
 * v(5).isOk()    // true
 * v(-1).getErrors() // ['must be positive']
 */
export function validator<T>(...rules: Rule<T>[]): Validator<T> {
  return buildValidator(rules)
}

// ─── Async Validator ──────────────────────────────────────────────────────────

/** An async validator function. */
export type AsyncValidator<T> = (value: T) => Promise<ValidationResult<T>>

/**
 * Create an async validator from one or more async-capable rules.
 * All rules are awaited; all errors collected.
 *
 * @example
 * const v = validatorAsync({ check: async x => x > 0, message: 'positive' })
 * await v(5) // ok(5)
 */
export function validatorAsync<T>(...rules: AsyncRule<T>[]): AsyncValidator<T> {
  return async (value: T): Promise<ValidationResult<T>> => {
    const errors: string[] = []
    for (const rule of rules) {
      const passed = await rule.check(value)
      if (!passed) {
        errors.push(resolveMessage(rule.message, value))
      }
    }
    return errors.length > 0 ? makeErr<T>(errors) : makeOk(value)
  }
}

export default { validator, validatorAsync }
