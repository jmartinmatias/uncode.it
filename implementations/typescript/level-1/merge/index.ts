/**
 * merge — Level 1 Primitive
 *
 * Combine two or more values into one. Objects are deep-merged; arrays
 * are concatenated. Null/undefined inputs are treated as empty.
 *
 * **Security:** Prototype pollution is prevented by filtering dangerous keys
 * (`__proto__`, `constructor`, `prototype`) during object merges.
 *
 * **Return type:** `Record<string, unknown> | unknown[]` — the union reflects
 * that merge can produce either type depending on inputs. Callers should
 * narrow with `Array.isArray()` when needed.
 */

type MergeInput = Record<string, unknown> | unknown[] | null | undefined

/** Keys that must never be merged to prevent prototype pollution attacks. */
const UNSAFE_KEYS = new Set(['__proto__', 'constructor', 'prototype'])

function isPlainObject(val: unknown): val is Record<string, unknown> {
  return val !== null && typeof val === 'object' && !Array.isArray(val)
}

function mergeTwo(a: MergeInput, b: MergeInput): Record<string, unknown> | unknown[] {
  // Treat null/undefined as empty
  const aEmpty = a == null
  const bEmpty = b == null

  if (aEmpty && bEmpty) return {}
  if (aEmpty) return Array.isArray(b) ? [...b as unknown[]] : { ...(b as Record<string, unknown>) }
  if (bEmpty) return Array.isArray(a) ? [...a as unknown[]] : { ...(a as Record<string, unknown>) }

  const aIsObj = isPlainObject(a)
  const bIsObj = isPlainObject(b)
  const aIsArr = Array.isArray(a)
  const bIsArr = Array.isArray(b)

  if (aIsArr && bIsArr) {
    return [...(a as unknown[]), ...(b as unknown[])]
  }

  if (aIsObj && bIsObj) {
    const result: Record<string, unknown> = { ...(a as Record<string, unknown>) }
    for (const key of Object.keys(b as Record<string, unknown>)) {
      // Prevent prototype pollution — skip dangerous keys
      if (UNSAFE_KEYS.has(key)) continue

      const bVal = (b as Record<string, unknown>)[key]
      const aVal = result[key]
      if (isPlainObject(aVal) && isPlainObject(bVal)) {
        result[key] = mergeTwo(aVal, bVal)
      } else {
        result[key] = bVal
      }
    }
    return result
  }

  throw new TypeError(
    `Cannot merge incompatible types: ${aIsArr ? 'array' : 'object'} with ${bIsArr ? 'array' : 'object'}`
  )
}

/**
 * Merge two or more values into one. Objects are deep-merged; arrays are concatenated.
 * Dangerous keys (__proto__, constructor, prototype) are filtered to prevent prototype pollution.
 */
export function merge(
  a: MergeInput,
  b: MergeInput,
  ...rest: MergeInput[]
): Record<string, unknown> | unknown[] {
  let result = mergeTwo(a, b)
  for (const r of rest) {
    result = mergeTwo(result as MergeInput, r)
  }
  return result
}

/**
 * Curried form: returns a function that merges its argument(s) with `a`.
 */
export function mergeWith(
  a: MergeInput,
): (b: MergeInput, ...rest: MergeInput[]) => Record<string, unknown> | unknown[] {
  return (b: MergeInput, ...rest: MergeInput[]) => {
    let result = mergeTwo(a, b)
    for (const r of rest) {
      result = mergeTwo(result as MergeInput, r)
    }
    return result
  }
}

export default { merge, mergeWith }
