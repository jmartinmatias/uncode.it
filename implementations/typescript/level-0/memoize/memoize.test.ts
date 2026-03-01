/**
 * memoize — Holdout Scenarios Test
 * Tests against SCENARIOS.md
 */

import { memoize } from './index'

let passed = 0
let failed = 0

function test(name: string, fn: () => boolean) {
  try {
    if (fn()) {
      passed++
      console.log(`✅ ${name}`)
    } else {
      failed++
      console.log(`❌ ${name}`)
    }
  } catch (e) {
    failed++
    console.log(`❌ ${name} — threw: ${e}`)
  }
}

// S1: Caches result (callCount stays at 1 after 2nd call)
test('S1: Caches result', () => {
  let callCount = 0
  const fn = (x: number) => { callCount++; return x * 2 }
  const mfn = memoize(fn)
  const r1 = mfn(5)
  const r2 = mfn(5)
  return r1 === 10 && r2 === 10 && callCount === 1
})

// S2: Different args → different cache entries
test('S2: Different args cached independently', () => {
  let callCount = 0
  const fn = (x: number) => { callCount++; return x * 2 }
  const mfn = memoize(fn)
  const r1 = mfn(5)
  const r2 = mfn(6)
  return r1 === 10 && r2 === 12 && callCount === 2
})

// S3: Same interface — multi-arg works
test('S3: Multi-arg works', () => {
  const add = (a: number, b: number) => a + b
  const mfn = memoize(add)
  return mfn(5, 3) === 8
})

// S4: maxSize eviction — oldest evicted
test('S4: maxSize eviction', () => {
  let callCount = 0
  const fn = (x: number) => { callCount++; return x * 10 }
  const mfn = memoize(fn, { maxSize: 2 })
  mfn(1) // call 1
  mfn(2) // call 2
  mfn(3) // call 3, evicts 1
  callCount = 0 // reset counter
  mfn(1) // should recompute (evicted)
  return callCount === 1
})

// S5: Custom keyFn — same id = same cache entry
test('S5: Custom keyFn', () => {
  let callCount = 0
  const fn = (obj: { id: number; name: string }) => { callCount++; return obj.id }
  const mfn = memoize(fn, { keyFn: (obj) => String(obj.id) })
  mfn({ id: 1, name: 'a' })
  mfn({ id: 1, name: 'b' })
  return callCount === 1
})

// S6: No maxSize = unlimited caching
test('S6: Unlimited cache', () => {
  let callCount = 0
  const fn = (x: number) => { callCount++; return x }
  const mfn = memoize(fn)
  for (let i = 0; i < 100; i++) mfn(i)
  callCount = 0
  for (let i = 0; i < 100; i++) mfn(i) // all cached
  return callCount === 0
})

// S7: Works with compose-like chaining
test('S7: Works in composition', () => {
  let expensiveCalls = 0
  const expensive = (x: number) => { expensiveCalls++; return x * x }
  const transform = (x: number) => x + 1
  const mExpensive = memoize(expensive)
  const composed = (x: number) => mExpensive(transform(x))
  composed(4) // expensive(5) computed
  composed(4) // expensive(5) cached
  return expensiveCalls === 1
})

// S8: Preserves errors (does NOT cache errors)
test('S8: Does not cache errors', () => {
  let callCount = 0
  const fn = (x: number) => {
    callCount++
    if (x === 0) throw new Error('zero!')
    return x
  }
  const mfn = memoize(fn)
  try { mfn(0) } catch {}
  try { mfn(0) } catch {}
  return callCount === 2 // must have called fn twice (error not cached)
})

// S9: Reference equality for default key
test('S9: Reference equality (primitives hit cache)', () => {
  let callCount = 0
  const fn = (x: number) => { callCount++; return x }
  const mfn = memoize(fn)
  mfn(5)
  mfn(5)
  return callCount === 1
})

// S9b: Reference equality (different object refs may not hit cache)
test('S9b: Different object refs = different cache entries', () => {
  let callCount = 0
  const fn = (obj: { a: number }) => { callCount++; return obj.a }
  const mfn = memoize(fn)
  mfn({ a: 1 })
  mfn({ a: 1 }) // different reference
  return callCount === 2
})

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
console.log(`memoize: ${passed}/${passed + failed} scenarios passed`)
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
else console.log(`❌ ${failed} FAILED`)
