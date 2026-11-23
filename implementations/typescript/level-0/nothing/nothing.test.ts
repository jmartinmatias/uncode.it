/**
 * nothing — Holdout Scenarios Test
 * Tests against SCENARIOS.md
 */

import { nothing, isNothing, withDefault } from './index'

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

// Minimal pair/second for S10 (pair hasn't been built yet)
const pair = <A, B>(a: A, b: B) => ({ first: a, second: b })
const second = <A, B>(p: { first: A; second: B }) => p.second

// S1: isNothing(nothing) → true
test('S1: isNothing(nothing) → true', () => isNothing(nothing) === true)

// S2: isNothing false — number
test('S2: isNothing(0) → false', () => isNothing(0) === false)

// S3: isNothing false — empty string
test('S3: isNothing("") → false', () => isNothing('') === false)

// S4: isNothing false — false
test('S4: isNothing(false) → false', () => isNothing(false) === false)

// S5: isNothing false — object
test('S5: isNothing({}) → false', () => isNothing({}) === false)

// S6: withDefault — nothing case
test('S6: withDefault(nothing, 42) → 42', () => withDefault(nothing, 42) === 42)

// S7: withDefault — value present
test('S7: withDefault(5, 42) → 5', () => withDefault(5, 42) === 5)

// S8: withDefault — false is a value (not nothing)
test('S8: withDefault(false, true) → false', () => withDefault(false, true) === false)

// S9: Equality — nothing equals nothing
test('S9: nothing === nothing', () => nothing === nothing)

// S10: Pair with nothing
test('S10: pair(1, nothing) — second is nothing', () => {
  const p = pair(1, nothing)
  const s = second(p)
  return isNothing(s) === true
})

// S11: Nothing is idempotent via withDefault nesting
test('S11: withDefault(withDefault(nothing, nothing), 42) → 42', () => {
  const inner = withDefault<typeof nothing | number>(nothing, nothing)   // still nothing
  const outer = withDefault<typeof nothing | number>(inner, 42)           // → 42
  return outer === 42
})

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
console.log(`nothing: ${passed}/${passed + failed} scenarios passed`)
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
