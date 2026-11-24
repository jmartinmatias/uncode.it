/**
 * validator — Level 2 Primitive
 * Composable validation chains that collect all errors (no short-circuit).
 *
 * Rules proved in Lean (validator section of proofs/lean/Uncode/Level2.lean), about a model:
 * it passes exactly when every rule passes, and then gives the value back as it was; its
 * messages are those of the failing rules, in order, none invented and none dropped;
 * `.and` is the rules of both, in order. This code is tested against those rules, not proved.
 *
 * Both modes are here since 24 Nov 2026: `validator(...rules)` collects every message;
 * `.first(value)` and `validate(value, ...validators)` stop at the first failure; `and`, `or`
 * and `map` combine any validators. The two modes never disagree on pass or fail.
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
  /** Stop at the first rule that fails and give its one message. */
  first(value: T): ValidationResult<T>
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
    first: (value: T): ValidationResult<T> => {
      for (const rule of rules) {
        const result = buildValidator([rule])(value)
        if (!result.isOk()) return result
      }
      return makeOk(value)
    },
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

// ─── Stop at the first failure, and combining any validators ─────────────────

/** Anything that takes a value and gives a validation result. A `Validator` is one. */
export type ValidatorFn<T> = (value: T) => ValidationResult<T>

/** The value a passed result holds. */
const passedValue = <T>(result: ValidationResult<T>): T => result.getOrElse(undefined as T)

/**
 * Run the validators in order and stop at the first that fails; nothing after it runs.
 * Each one sees what the one before gave back. No validators: the value passes.
 */
export function validate<T>(value: T, ...validators: ValidatorFn<T>[]): ValidationResult<T> {
  let current = value
  for (const v of validators) {
    const result = v(current)
    if (!result.isOk()) return result
    current = passedValue(result)
  }
  return makeOk(current)
}

/** Both must pass, the first one first. The second is not run if the first fails. */
export function and<T>(v1: ValidatorFn<T>, v2: ValidatorFn<T>): ValidatorFn<T> {
  return value => validate(value, v1, v2)
}

/**
 * Either may pass, the first one first; the second is tried only if the first fails.
 * If both fail, the messages of both are kept, the first side's first.
 */
export function or<T>(v1: ValidatorFn<T>, v2: ValidatorFn<T>): ValidatorFn<T> {
  return value => {
    const first = v1(value)
    if (first.isOk()) return first
    const second = v2(value)
    if (second.isOk()) return second
    return makeErr<T>([...first.getErrors(), ...second.getErrors()])
  }
}

/** Change the value after it has passed. A failure passes through and `fn` is not called. */
export function map<T>(v: ValidatorFn<T>, fn: (value: T) => T): ValidatorFn<T> {
  return value => {
    const result = v(value)
    return result.isOk() ? makeOk(fn(passedValue(result))) : result
  }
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

export default { validator, validatorAsync, validate, and, or, map }
