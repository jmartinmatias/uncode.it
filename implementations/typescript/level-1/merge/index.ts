/**
 * merge -- Level 1 Primitive
 *
 * Combine two or more values into one. Objects are deep-merged (right wins);
 * arrays are concatenated. Null/undefined inputs are treated as empty.
 */

type Mergeable = Record<string, unknown> | unknown[] | null | undefined

/** Keys that must never be merged to prevent prototype pollution. */
const UNSAFE_KEYS: ReadonlySet<string> = new Set([
  '__proto__',
  'constructor',
  'prototype',
])

const isPlainObject = (val: unknown): val is Record<string, unknown> =>
  val !== null &&
  typeof val === 'object' &&
  !Array.isArray(val) &&
  Object.getPrototypeOf(val) === Object.prototype

/**
 * A copy of plain data (plain objects and arrays, all the way down) that shares nothing with
 * the original. Anything else (numbers, strings, dates, class instances) is kept as it is.
 */
const copyPlain = (val: unknown): unknown => {
  if (Array.isArray(val)) return val.map(copyPlain)
  if (isPlainObject(val)) {
    const out: Record<string, unknown> = {}
    for (const key of Object.keys(val)) {
      if (!UNSAFE_KEYS.has(key)) out[key] = copyPlain(val[key])
    }
    return out
  }
  return val
}

const deepMergeObjects = (
  a: Record<string, unknown>,
  b: Record<string, unknown>,
): Record<string, unknown> => {
  // The result shares nothing with either input: changing it later never changes what was
  // passed in. ({ ...a } copied one level only, so nested objects and arrays were shared.)
  const result = copyPlain(a) as Record<string, unknown>
  for (const key of Object.keys(b)) {
    if (UNSAFE_KEYS.has(key)) continue
    if (!Object.prototype.hasOwnProperty.call(b, key)) continue
    const aVal = result[key]
    const bVal = b[key]
    result[key] =
      isPlainObject(aVal) && isPlainObject(bVal)
        ? deepMergeObjects(aVal, bVal)
        : copyPlain(bVal)
  }
  return result
}

const mergeTwo = (a: Mergeable, b: Mergeable): Record<string, unknown> | unknown[] => {
  const aIsNil = a == null
  const bIsNil = b == null

  if (aIsNil && bIsNil) return {}
  if (aIsNil) return copyPlain(b) as Record<string, unknown> | unknown[]
  if (bIsNil) return copyPlain(a) as Record<string, unknown> | unknown[]

  if (Array.isArray(a) && Array.isArray(b)) return [...a, ...b].map(copyPlain)

  if (isPlainObject(a) && isPlainObject(b)) return deepMergeObjects(a, b)

  throw new TypeError(
    `Cannot merge incompatible types: ${Array.isArray(a) ? 'array' : 'object'} with ${Array.isArray(b) ? 'array' : 'object'}`,
  )
}

/**
 * Merge two or more values. Objects are deep-merged (right wins on conflict);
 * arrays are concatenated. Dangerous keys are filtered to prevent prototype pollution.
 *
 * @param a - First value
 * @param b - Second value
 * @param rest - Additional values (applied left-to-right)
 * @returns Merged result
 * @throws TypeError when merging incompatible types (object with array)
 */
export const merge = (
  a: Mergeable,
  b: Mergeable,
  ...rest: Mergeable[]
): Record<string, unknown> | unknown[] =>
  rest.reduce<Record<string, unknown> | unknown[]>(
    (acc, val) => mergeTwo(acc as Mergeable, val),
    mergeTwo(a, b),
  )

/**
 * Curried form of `merge`. Returns a function that merges its argument(s) with `a`.
 * Pipe-friendly for composing default values.
 *
 * @param a - The base value to merge onto
 * @returns A function accepting one or more values to merge with `a`
 */
export const mergeWith = (
  a: Mergeable,
): (b: Mergeable, ...rest: Mergeable[]) => Record<string, unknown> | unknown[] =>
  (b, ...rest) => merge(a, b, ...rest)

export default { merge, mergeWith }
