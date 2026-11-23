/**
 * pair — Holdout Scenarios Test
 * Tests against SCENARIOS.md
 */

import { pair, first, second, mapPair } from './index'
import { nothing, isNothing } from '../nothing/index'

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

const identity = <T>(x: T): T => x

// S1: Create and access
test('S1: first(pair(1,2)) → 1, second(pair(1,2)) → 2', () => {
  const p = pair(1, 2)
  return first(p) === 1 && second(p) === 2
})

// S2: Different types
test('S2: pair("name", 42)', () => {
  const p = pair('name', 42)
  return first(p) === 'name' && second(p) === 42
})

// S3: Nested pairs
test('S3: Nested pairs', () => {
  const p = pair(pair(1, 2), pair(3, 4))
  return first(first(p)) === 1 && second(second(p)) === 4
})

// S4: mapPair
test('S4: mapPair(x→x+1, x→x*2, pair(1,2)) → pair(2,4)', () => {
  const p = pair(1, 2)
  const mapped = mapPair((x: number) => x + 1, (x: number) => x * 2, p)
  return first(mapped) === 2 && second(mapped) === 4
})

// S5: mapPair with identity
test('S5: mapPair(identity, identity, p) preserves values', () => {
  const p = pair(1, 2)
  const mapped = mapPair(identity, identity, p)
  return first(mapped) === 1 && second(mapped) === 2
})

// S6: Immutability — original pair unchanged after operations
test('S6: Immutability', () => {
  const p = pair(1, 2)
  mapPair((x: number) => x + 99, (x: number) => x + 99, p) // create a new pair
  return first(p) === 1 && second(p) === 2
})

// S7: Functions as values
test('S7: Functions as values', () => {
  const p = pair((x: number) => x + 1, (x: number) => x * 2)
  const fn1 = first(p)
  const fn2 = second(p)
  return fn1(5) === 6 && fn2(5) === 10
})

// S8: Pair with nothing
test('S8: pair(42, nothing)', () => {
  const p = pair(42, nothing)
  return first(p) === 42 && isNothing(second(p))
})

// S9: Linked list via pairs
test('S9: Linked list', () => {
  const list = pair(1, pair(2, pair(3, nothing)))
  const head1 = first(list)
  const head2 = first(second(list))
  const head3 = first(second(second(list)))
  const tail3 = second(second(second(list)))
  return head1 === 1 && head2 === 2 && head3 === 3 && isNothing(tail3)
})

// S10: Structural equality (values match)
test('S10: Structural equality', () => {
  const p1 = pair(1, 2)
  const p2 = pair(1, 2)
  return first(p1) === first(p2) && second(p1) === second(p2)
})

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`)
console.log(`pair: ${passed}/${passed + failed} scenarios passed`)
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`)
else { console.log(`❌ ${failed} FAILED`); process.exit(1) }
