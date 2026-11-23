/**
 * or — Holdout Scenarios Test
 * Tests against SCENARIOS.md
 */

import { or, orFn, orAll } from './index'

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
test('S1: or(true, true) → true', () => or(true, true) === true)

// S2: First true
test('S2: or(true, false) → true', () => or(true, false) === true)

// S3: Second true
test('S3: or(false, true) → true', () => or(false, true) === true)

// S4: Both false
test('S4: or(false, false) → false', () => or(false, false) === false)

// S5: Short-circuit — sideEffectFn must NOT be called
test('S5: Short-circuit', () => {
  let called = false
  const sideEffectFn = () => { called = true; return false }
  or(true, sideEffectFn)
  return called === false
})

// S6: orFn basic
test('S6a: orFn(>10, <0)(15) → true', () =>
  orFn((x: number) => x > 10, (x: number) => x < 0)(15) === true)
test('S6b: orFn(>10, <0)(5) → false', () =>
  orFn((x: number) => x > 10, (x: number) => x < 0)(5) === false)

// S7: orAll — one true
test('S7: orAll — one condition true', () =>
  orAll(
    (x: number) => x > 100,
    (x: number) => x < 0,
    (x: number) => x === 5
  )(5) === true)

// S8: orAll — none true
test('S8: orAll — none true', () =>
  orAll(
    (x: number) => x > 100,
    (x: number) => x < 0
  )(5) === false)

// S9: orAll — empty (vacuous false)
test('S9: orAll()(anything) → false', () => orAll<number>()(999) === false)

// S10: orAll — short-circuits
test('S10: orAll short-circuits', () => {
  let called = false
  const sideEffectFn = (x: number) => { called = true; return false }
  orAll((x: number) => true, sideEffectFn)(5)
  return called === false
})

// S11: DeMorgan's law: not(and(p1,p2))(x) ≡ or(not(p1), not(p2))(x)
test("S11: DeMorgan's law", () => {
  const notFn = <T>(p: (x: T) => boolean) => (x: T) => !p(x)
  const andFn = <T>(p1: (x: T) => boolean, p2: (x: T) => boolean) => (x: T) => p1(x) && p2(x)
  const p1 = (x: number) => x > 3
  const p2 = (x: number) => x < 10
  const lhs = notFn(andFn(p1, p2))
  const rhs = orFn(notFn(p1), notFn(p2))
  // Test across a few values
  return [1, 5, 10, 15].every(x => lhs(x) === rhs(x))
})

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
console.log(`or: ${passed}/${passed + failed} scenarios passed`)
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
