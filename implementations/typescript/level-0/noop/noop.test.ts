/**
 * noop — Holdout Scenarios Test
 * Tests against SCENARIOS.md
 */

import { noop } from './index'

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

// S1: Returns undefined with no args
test('S1: Returns undefined', () => noop() === undefined)

// S2: Accepts arguments, returns undefined
test('S2: Accepts args, returns undefined', () => noop(1, 2, 3) === undefined)

// S3: Accepts any type
test('S3: Accepts any type', () => noop('hello', { a: 1 }, [1, 2], null) === undefined)

// S4: No side effects (argument still evaluated, but noop does nothing)
test('S4: No side effects', () => {
  let x = 0
  noop(x++)
  return x === 1 // x was incremented (expression evaluated) but noop did nothing extra
})

// S5: Usable as callback
test('S5: Usable as forEach callback', () => {
  let threw = false
  try {
    ;[1, 2, 3].forEach(noop)
  } catch {
    threw = true
  }
  return !threw
})

// S6: pipe(noop, identity) — noop kills the value
test('S6: Noop kills value in pipe', () => {
  const identity = <T>(x: T) => x
  const pipe = (f: Function, g: Function) => (x: unknown) => g(f(x))
  return pipe(noop, identity)(42) === undefined
})

// S7: tap(noop) is identity — noop runs, value passes through
test('S7: tap(noop) is identity', () => {
  const tap = <T>(f: (x: T) => void) => (x: T): T => { f(x); return x }
  return tap(noop)(42) === 42
})

// S8: Is a function
test('S8: typeof noop === "function"', () => typeof noop === 'function')

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
console.log(`noop: ${passed}/${passed + failed} scenarios passed`)
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
