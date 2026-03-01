/**
 * guard — Level 1 Primitive
 * Precondition validation: gatekeeper pattern with full error collection
 */

export type Condition<I> = {
  check: (input: I) => boolean
  message: string
}

export type GuardResult<I> =
  | { ok: true; value: I }
  | { ok: false; errors: string[] }

export function guard<I>(
  conditions: Condition<I>[]
): (input: I) => GuardResult<I> {
  return (input: I): GuardResult<I> => {
    const errors: string[] = []
    for (const condition of conditions) {
      if (!condition.check(input)) {
        errors.push(condition.message)
      }
    }
    if (errors.length === 0) {
      return { ok: true, value: input }
    }
    return { ok: false, errors }
  }
}

export type AsyncCondition<I> = {
  check: (input: I) => boolean | Promise<boolean>
  message: string
}

export function guardAsync<I>(
  conditions: AsyncCondition<I>[]
): (input: I) => Promise<GuardResult<I>> {
  return async (input: I): Promise<GuardResult<I>> => {
    const errors: string[] = []
    for (const condition of conditions) {
      const result = await condition.check(input)
      if (!result) {
        errors.push(condition.message)
      }
    }
    if (errors.length === 0) {
      return { ok: true, value: input }
    }
    return { ok: false, errors }
  }
}

export default { guard, guardAsync }
