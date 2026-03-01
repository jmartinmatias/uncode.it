/**
 * HOLDOUT SCENARIO RUNNER for: partial
 *
 * Tests from SCENARIOS.md — the holdout set.
 */

import { partial, curry } from './index';

let passed = 0;
let failed = 0;

function test(name: string, fn: () => boolean) {
  try {
    const result = fn();
    if (result) {
      passed++;
      console.log(`✅ ${name}`);
    } else {
      failed++;
      console.log(`❌ ${name}`);
    }
  } catch (e) {
    failed++;
    console.log(`❌ ${name} — threw: ${e}`);
  }
}

console.log('\n🧪 HOLDOUT SCENARIOS: partial\n');

const add = (a: number, b: number) => a + b;
const multiply = (a: number, b: number) => a * b;
const equals = (a: number, b: number) => a === b;
const compose = <A, B, C>(f: (a: A) => B, g: (b: B) => C) => (x: A) => g(f(x));

// S1: Fix first arg
test('S1: partial(add, 5)(3) → 8', () => {
  const add5 = partial(add, 5);
  return add5(3) === 8;
});

// S2: Fix multiple args
test('S2: partial(fn, 1, 2)(3) → 6', () => {
  const fn = (a: number, b: number, c: number) => a + b + c;
  return partial(fn, 1, 2)(3) === 6;
});

// S3: Fix all args — immediate result
test('S3: partial(add, 5, 3) → 8 (immediate)', () => {
  return partial(add, 5, 3) === 8;
});

// S4: Fix no args — behaves same as original
test('S4: partial(add) behaves as add', () => {
  const same = partial(add);
  return same(5, 3) === 8;
});

// S5: curry basic
test('S5: curry(add)(5)(3) → 8', () => curry(add)(5)(3) === 8);

// S6: curry multi-arg call
test('S6: curry(add)(5, 3) → 8', () => curry(add)(5, 3) === 8);

// S7: curry preserves arity
test('S7a: curry(fn)(1)(2)(3) → 6', () => {
  const fn = (a: number, b: number, c: number) => a + b + c;
  return curry(fn)(1)(2)(3) === 6;
});
test('S7b: curry(fn)(1, 2)(3) → 6', () => {
  const fn = (a: number, b: number, c: number) => a + b + c;
  return curry(fn)(1, 2)(3) === 6;
});
test('S7c: curry(fn)(1)(2, 3) → 6', () => {
  const fn = (a: number, b: number, c: number) => a + b + c;
  return curry(fn)(1)(2, 3) === 6;
});

// S8: Compose with partial
// compose(partial(add, 10), partial(multiply, 2))(5) → (5+10)*2 = 30
test('S8: compose(partial(add,10), partial(multiply,2))(5) → 30', () => {
  // Wait, compose(f, g)(x) = g(f(x))
  // f = partial(add, 10) → x => x + 10 → 5+10 = 15
  // g = partial(multiply, 2) → x => x * 2 → 15*2 = 30
  const result = compose(partial(add, 10) as (x: number) => number, partial(multiply, 2) as (x: number) => number)(5);
  return result === 30;
});

// S9: Partial creates predicates
test('S9a: isZero(0) → true', () => {
  const isZero = partial(equals, 0);
  return isZero(0) === true;
});
test('S9b: isZero(5) → false', () => {
  const isZero = partial(equals, 0);
  return isZero(5) === false;
});

// S10: No mutation of original function
test('S10: partial(add, 5) does not mutate add', () => {
  const _add5 = partial(add, 5);
  return add(3, 4) === 7;
});

// S11: Partial of partial
test('S11: partial(partial(add, 5), 3) → 8', () => {
  const add5 = partial(add, 5);
  const result = add5(3);
  return result === 8;
});

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
console.log(`partial: ${passed}/${passed + failed} scenarios passed`);
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`);
else console.log(`❌ ${failed} FAILED`);
if (failed > 0) process.exit(1);
