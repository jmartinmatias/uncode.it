import { merge, mergeWith } from './index'

let passed = 0; let failed = 0

async function test(name: string, fn: () => boolean | Promise<boolean>) {
  try {
    const ok = await fn()
    if (ok) { passed++; console.log(`✅ ${name}`) }
    else { failed++; console.log(`❌ ${name}`) }
  } catch (e) {
    failed++; console.log(`❌ ${name} — threw: ${e}`)
  }
}

function deepEqual(a: unknown, b: unknown): boolean {
  if (a === b) return true
  if (a == null || b == null) return a === b
  if (typeof a !== typeof b) return false
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) return false
    return a.every((v, i) => deepEqual(v, b[i]))
  }
  if (typeof a === 'object' && typeof b === 'object') {
    const aKeys = Object.keys(a as object)
    const bKeys = Object.keys(b as object)
    if (aKeys.length !== bKeys.length) return false
    return aKeys.every(k => deepEqual((a as Record<string, unknown>)[k], (b as Record<string, unknown>)[k]))
  }
  return false
}

async function run() {
  // S1: Basic object merge
  await test('S1: basic object merge', () =>
    deepEqual(merge({ a: 1 }, { b: 2 }), { a: 1, b: 2 }))

  // S2: Object conflict — right wins
  await test('S2: right wins on conflict', () =>
    deepEqual(merge({ a: 1 }, { a: 2 }), { a: 2 }))

  // S3: Deep merge nested objects
  await test('S3: deep merge nested objects', () =>
    deepEqual(
      merge({ a: { x: 1, y: 2 } }, { a: { y: 99, z: 3 } }),
      { a: { x: 1, y: 99, z: 3 } }
    ))

  // S4: Arrays in objects are replaced, not merged
  await test('S4: arrays in objects are replaced', () =>
    deepEqual(
      merge({ a: [1, 2] }, { a: [3, 4] }),
      { a: [3, 4] }
    ))

  // S5: Array concatenation
  await test('S5: array concatenation', () =>
    deepEqual(merge([1, 2], [3, 4]), [1, 2, 3, 4]))

  // S6: Variadic — three objects
  await test('S6: variadic three objects', () =>
    deepEqual(merge({ a: 1 }, { b: 2 }, { c: 3 }), { a: 1, b: 2, c: 3 }))

  // S7: Variadic left-to-right (right wins each step)
  await test('S7: variadic left-to-right precedence', () =>
    deepEqual(merge({ a: 1 }, { a: 2 }, { a: 3 }), { a: 3 }))

  // S8: No mutation of inputs
  await test('S8: no mutation', () => {
    const a = { x: 1 }
    const b = { y: 2 }
    merge(a, b)
    return a.x === 1 && !('y' in a) && b.y === 2 && !('x' in b)
  })

  // S9: Null treated as empty
  await test('S9: null treated as empty', () =>
    deepEqual(merge(null, { a: 1 }), { a: 1 }))

  // S10: Undefined treated as empty
  await test('S10: undefined treated as empty', () =>
    deepEqual(merge(undefined, { b: 2 }), { b: 2 }))

  // S11: Curried form
  await test('S11: curried form', () => {
    const mergeWithDefaults = mergeWith({ theme: 'dark', lang: 'en' })
    return deepEqual(mergeWithDefaults({ lang: 'fr' }), { theme: 'dark', lang: 'fr' })
  })

  // S12: Mismatched types throw TypeError
  await test('S12: mismatched types throw TypeError', () => {
    try {
      merge({ a: 1 }, [1, 2])
      return false
    } catch (e) {
      return e instanceof TypeError
    }
  })

  // S13: Deeply nested merge
  await test('S13: deeply nested merge', () =>
    deepEqual(
      merge({ a: { b: { c: 1 } } }, { a: { b: { d: 2 } } }),
      { a: { b: { c: 1, d: 2 } } }
    ))

  // S14: Array merge preserves order
  await test('S14: array merge preserves order', () =>
    deepEqual(merge(['a', 'b'], ['c', 'd']), ['a', 'b', 'c', 'd']))

  // S15: Variadic arrays
  await test('S15: variadic arrays', () =>
    deepEqual(merge([1], [2], [3]), [1, 2, 3]))

  // S16: Object with nested array replaced
  await test('S16: deeply nested array replaced', () =>
    deepEqual(
      merge({ x: { arr: [1, 2, 3] } }, { x: { arr: [99] } }),
      { x: { arr: [99] } }
    ))

  // S17: Merge adds new nested keys
  await test('S17: adds new nested keys', () =>
    deepEqual(
      merge({ user: { name: 'Alice' } }, { user: { age: 30 } }),
      { user: { name: 'Alice', age: 30 } }
    ))

  // S18: Both null/undefined → empty object
  await test('S18: both null → empty object', () =>
    deepEqual(merge(null, null), {}))

  // S19: Composable — use curried form in pipeline
  await test('S19: composable in pipeline', () => {
    const addDefaults = mergeWith({ color: 'blue', size: 'md' })
    const result = addDefaults({ size: 'lg', weight: 'bold' })
    return deepEqual(result, { color: 'blue', size: 'lg', weight: 'bold' })
  })

  // S20: Scalar values within object — right overwrites
  await test('S20: scalar overwrite in nested', () =>
    deepEqual(
      merge({ a: { count: 1, flag: true } }, { a: { count: 5 } }),
      { a: { count: 5, flag: true } }
    ))

  // Spec S13 to S16: the rules proved in Lean (23 Nov 2026)
  await test('spec S13: the result shares nothing with the inputs', () => {
    const a = { keep: { x: 1 }, list: [1, 2] }
    const b = { other: { y: 2 }, arr: [{ z: 1 }] }
    const r = merge(a, b) as { keep: { x: number }; other: { y: number }; arr: { z: number }[]; list: number[] }
    r.keep.x = 99; r.other.y = 99; r.arr[0].z = 99; r.list.push(3)
    const items = [{ n: 1 }]
    const joined = merge(items, [{ n: 2 }]) as { n: number }[]
    joined[0].n = 99
    return JSON.stringify([a, b, items]) === '[{"keep":{"x":1},"list":[1,2]},{"other":{"y":2},"arr":[{"z":1}]},[{"n":1}]]'
  })
  await test('spec S14: deep merge runs left to right, and the grouping matters', () => {
    const A = { k: { x: 1 } }, B = { k: 5 }, C = { k: { y: 2 } }
    return JSON.stringify(merge(A, B, C)) === '{"k":{"y":2}}'
      && JSON.stringify(merge(merge(A, B), C)) === '{"k":{"y":2}}'
      && JSON.stringify(merge(A, merge(B, C))) === '{"k":{"x":1,"y":2}}'
  })
  await test('spec S15: plain values are refused', () => {
    const refused = (a: unknown, b: unknown) => { try { (merge as (x: unknown, y: unknown) => unknown)(a, b); return false } catch (e) { return e instanceof TypeError } }
    return refused(1, 2) && refused('a', 'b') && refused({ a: 1 }, 5)
  })
  await test('spec S16: with no key in common the order does not matter', () => {
    const one = merge({ a: 1 }, { b: 2 }) as Record<string, number>, two = merge({ b: 2 }, { a: 1 }) as Record<string, number>
    return one.a === two.a && one.b === two.b && Object.keys(one).length === 2 && Object.keys(two).length === 2
  })

  console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
  console.log(`merge: ${passed}/${passed + failed} scenarios passed`)
  if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
  else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
}

// "Failed" until run() has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1
run().then(() => { process.exitCode = 0 })
