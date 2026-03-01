/**
 * merge — Level 1 Primitive
 * Combine two or more values into one
 */

type MergeInput = Record<string, unknown> | unknown[] | null | undefined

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

export function merge(
  a: MergeInput,
  b?: MergeInput,
  ...rest: MergeInput[]
): Record<string, unknown> | unknown[] | ((b: MergeInput, ...rest: MergeInput[]) => Record<string, unknown> | unknown[]) {
  // Curried form: merge(a) returns a function waiting for b
  if (b === undefined && rest.length === 0) {
    return (b2: MergeInput, ...rest2: MergeInput[]) => {
      let result = mergeTwo(a, b2)
      for (const r of rest2) {
        result = mergeTwo(result as MergeInput, r)
      }
      return result
    }
  }

  let result = mergeTwo(a, b as MergeInput)
  for (const r of rest) {
    result = mergeTwo(result as MergeInput, r)
  }
  return result
}

export default { merge }
