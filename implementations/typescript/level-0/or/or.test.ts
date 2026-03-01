/**
 * HOLDOUT SCENARIO RUNNER for: or
 *
 * Tests from SCENARIOS.md — the holdout set.
 */

import { or, orFn, orAll } from './index';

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

console.log('\n🧪 HOLDOUT SCENARIOS: or\n');

// S1: Both true
test('S1: or(true, true) → true', () => or(true, true) === true);

// S2: First true
test('S2: or(true, false) → true', () => or(true, false) === true);

// S3: Second true
test('S3: or(false, true) → true', () => or(false, true) === true);

// S4: Both false
test('S4: or(false, false) → false', () => or(false, false) === false);

// S5: Short-circuit — sideEffectFn must NOT be called when first is true
test('S5: Short-circuit', () => {
  let called = false;
  const sideEffectFn = (): boolean => { called = true; return false; };
  // or accepts a thunk as second arg to enable genuine short-circuit
  or(true, sideEffectFn);
  return !called;
});

// S6: orFn basic
test('S6a: orFn(x=>x>10, x=>x<0)(15) → true', () =>
  orFn((x: number) => x > 10, (x: number) => x < 0)(15) === true);
test('S6b: orFn(x=>x>10, x=>x<0)(5) → false', () =>
  orFn((x: number) => x > 10, (x: number) => x < 0)(5) === false);

// S7: orAll — one true
test('S7: orAll — one true', () =>
  orAll<number>(x => x > 100, x => x < 0, x => x === 5)(5) === true);

// S8: orAll — none true
test('S8: orAll — none true', () =>
  orAll<number>(x => x > 100, x => x < 0)(5) === false);

// S9: orAll — empty
test('S9: orAll() → always false', () => orAll()(undefined as any) === false);

// S10: orAll — short-circuits
test('S10: orAll short-circuits', () => {
  let called = false;
  const sideEffectFn = (_x: unknown) => { called = true; return false; };
  orAll(() => true, sideEffectFn)(5);
  return !called;
});

// S11: DeMorgan's law: not(and(p1, p2))(x) ≡ or(not(p1), not(p2))(x)
test('S11: DeMorgan\'s law', () => {
  const notFn = <T>(p: (x: T) => boolean) => (x: T) => !p(x);
  const andFn = <T>(p1: (x: T) => boolean, p2: (x: T) => boolean) => (x: T) => p1(x) && p2(x);
  const p1 = (x: number) => x > 5;
  const p2 = (x: number) => x < 20;
  const testValues = [0, 5, 10, 20, 25];
  return testValues.every(x =>
    notFn(andFn(p1, p2))(x) === orFn(notFn(p1), notFn(p2))(x)
  );
});

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
console.log(`or: ${passed}/${passed + failed} scenarios passed`);
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`);
else console.log(`❌ ${failed} FAILED`);
if (failed > 0) process.exit(1);
