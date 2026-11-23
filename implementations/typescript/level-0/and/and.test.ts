/**
 * and — Holdout Scenarios Test
 * Tests against SCENARIOS.md without builder seeing them during development
 */

import { and, andFn, andAll } from './index'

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

// S1: Both true
test('S1: and(true, true) → true', () => and(true, true) === true)

// S2: First false
test('S2: and(false, true) → false', () => and(false, true) === false)

// S3: Second false
test('S3: and(true, false) → false', () => and(true, false) === false)

// S4: Both false
test('S4: and(false, false) → false', () => and(false, false) === false)

// S5: Short-circuit — sideEffectFn must NOT be called
test('S5: Short-circuit', () => {
  let called = false
  const sideEffectFn = () => { called = true; return true }
  and(false, sideEffectFn)
  return called === false
})

// S6: andFn basic
test('S6a: andFn(>0, <10)(5) → true', () => 
  andFn((x: number) => x > 0, (x: number) => x < 10)(5) === true)
test('S6b: andFn(>0, <10)(15) → false', () => 
  andFn((x: number) => x > 0, (x: number) => x < 10)(15) === false)

// S7: andAll — all true
test('S7: andAll(>0, <100, even)(42) → true', () => 
  andAll((x: number) => x > 0, (x: number) => x < 100, (x: number) => x % 2 === 0)(42) === true)

// S8: andAll — one false
test('S8: andAll(>0, <10, even)(42) → false', () => 
  andAll((x: number) => x > 0, (x: number) => x < 10, (x: number) => x % 2 === 0)(42) === false)

// S9: andAll — empty (vacuous truth)
test('S9: andAll()(anything) → true', () => andAll<number>()(999) === true)

// S10: andAll — short-circuits
test('S10: andAll short-circuits', () => {
  let called = false
  const sideEffectFn = (x: number) => { called = true; return true }
  andAll((x: number) => false, sideEffectFn)(5)
  return called === false
})

// S11: Composable — andFn returns a predicate
test('S11: andFn composable', () => {
  const pred = andFn((x: number) => x > 0, (x: number) => x < 10)
  return typeof pred === 'function' && pred(5) === true
})

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
console.log(`and: ${passed}/${passed + failed} scenarios passed`)
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
