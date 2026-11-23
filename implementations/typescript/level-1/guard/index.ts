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

const failure = (err: unknown): string => (err instanceof Error ? err.message : String(err))

export function guard<I>(
  conditions: Condition<I>[]
): (input: I) => GuardResult<I> {
  return (input: I): GuardResult<I> => {
    const errors: string[] = []
    for (const condition of conditions) {
      // A check that throws has not passed. guard never throws: a check written for good input
      // (x => x.length > 0) used to crash the whole guard on the very input it is there to catch.
      try {
        if (!condition.check(input)) errors.push(condition.message)
      } catch (err) {
        errors.push(`${condition.message} (check failed: ${failure(err)})`)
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
      try {
        if (!(await condition.check(input))) errors.push(condition.message)
      } catch (err) {
        errors.push(`${condition.message} (check failed: ${failure(err)})`)
      }
    }
    if (errors.length === 0) {
      return { ok: true, value: input }
    }
    return { ok: false, errors }
  }
}

export default { guard, guardAsync }
