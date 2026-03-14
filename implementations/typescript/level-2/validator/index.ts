/**
 * validator — Level 2 Primitive
 * Composable validation chains that collect all errors (no short-circuit).
 */

// ─── Result types ────────────────────────────────────────────────────────────

export type ValidationResult<T> =
  | { readonly kind: 'ok'; isOk(): true; getOrElse(fallback: T): T; getErrors(): string[] }
  | { readonly kind: 'err'; isOk(): false; getOrElse(fallback: T): T; getErrors(): string[] }

function makeOk<T>(value: T): ValidationResult<T> {
  return {
    kind: 'ok' as const,
    isOk: () => true as const,
    getOrElse: (_: T) => value,
    getErrors: () => [],
  }
}

function makeErr<T>(errors: readonly string[]): ValidationResult<T> {
  // Freeze the errors array so consumers cannot mutate internal state
  const frozenErrors = Object.freeze([...errors]) as string[]
  return {
    kind: 'err' as const,
    isOk: () => false as const,
    getOrElse: (fallback: T) => fallback,
    getErrors: () => frozenErrors,
  }
}

// ─── Rule definition ─────────────────────────────────────────────────────────

export type Rule<T> = {
  check: (value: T) => boolean
  message: string | ((value: T) => string)
}

export type AsyncRule<T> = {
  check: (value: T) => boolean | Promise<boolean>
  message: string | ((value: T) => string)
}

function resolveMessage<T>(msg: string | ((v: T) => string), value: T): string {
  return typeof msg === 'function' ? msg(value) : msg
}

// ─── Sync Validator ───────────────────────────────────────────────────────────

/** Symbol used to store rules privately — not enumerable, not accessible via string keys. */
const RULES = Symbol('validator.rules')

export interface Validator<T> {
  (value: T): ValidationResult<T>
  and(other: Validator<T>): Validator<T>
  /** @internal — symbol-keyed, not part of the public API. */
  [RULES]: Rule<T>[]
}

function buildValidator<T>(rules: Rule<T>[]): Validator<T> {
  function fn(value: T): ValidationResult<T> {
    const errors: string[] = []
    for (const rule of rules) {
      if (!rule.check(value)) {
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
 * validator(...rules) → Validator<T>
 *
 * Creates a validator from one or more rule objects.
 * All rules are checked — errors are collected (no short-circuit).
 *
 * @example
 * const v = validator({ check: x => x > 0, message: "must be positive" })
 * v(5).isOk() // true
 * v(-1).errors // ["must be positive"]
 */
export function validator<T>(...rules: Rule<T>[]): Validator<T> {
  return buildValidator(rules)
}

// ─── Async Validator ──────────────────────────────────────────────────────────

export type AsyncValidator<T> = (value: T) => Promise<ValidationResult<T>>

/**
 * validatorAsync(...rules) → AsyncValidator<T>
 *
 * Like validator but supports async check functions.
 * All rules are awaited sequentially; all errors collected.
 *
 * @example
 * const v = validatorAsync({ check: async x => x > 0, message: "positive" })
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
