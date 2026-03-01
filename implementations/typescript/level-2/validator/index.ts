/**
 * validator — Level 2 Primitive
 * Composable validation chains that collect all errors (no short-circuit).
 */

// ─── Result types ────────────────────────────────────────────────────────────

export type ValidationResult<T> = {
  isOk(): boolean
  getOrElse(fallback: T): T
  errors?: string[]
}

function makeOk<T>(value: T): ValidationResult<T> {
  return {
    isOk: () => true,
    getOrElse: (_: T) => value,
  }
}

function makeErr<T>(errors: string[]): ValidationResult<T> {
  return {
    isOk: () => false,
    errors,
    getOrElse: (fallback: T) => fallback,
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

export interface Validator<T> {
  (value: T): ValidationResult<T>
  and(other: Validator<T>): Validator<T>
  _rules: Rule<T>[]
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
      buildValidator([...rules, ...other._rules]),
    _rules: rules,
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
