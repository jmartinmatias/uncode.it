/**
 * constant — Holdout Scenario Tests
 */
import { constant } from './index';

// Local implementations for test isolation
const compose = <A, B, C>(f: (a: A) => B, g: (b: B) => C) => (x: A) => g(f(x));
const identity = <T>(x: T): T => x;

let passed = 0;
let failed = 0;

function test(name: string, fn: () => boolean) {
  try {
    if (fn()) {
      console.log(`✅ ${name}`);
      passed++;
    } else {
      console.log(`❌ ${name}`);
      failed++;
    }
  } catch (e) {
    console.log(`❌ ${name} — threw: ${e}`);
    failed++;
  }
}

// S1: Returns value, no argument
test('S1: constant(42)() → 42', () => constant(42)() === 42);

// S2: Ignores argument
test('S2a: constant(42)("anything") → 42', () => constant(42)("anything") === 42);
test('S2b: constant(42)(999) → 42', () => constant(42)(999) === 42);

// S3: String value
test('S3: constant("fixed")() → "fixed"', () => constant("fixed")() === "fixed");

// S4: Null value
test('S4: constant(null)("input") → null', () => constant(null)("input") === null);

// S5: Object — same reference
test('S5: Object — same reference', () => {
  const obj = { a: 1 };
  const fn = constant(obj);
  return fn() === obj;
});

// S6: Function as value
test('S6: Function as value', () => {
  const f = (x: number) => x + 1;
  return constant(f)() === f;
});

// S7: Called multiple times, same result
test('S7: Called multiple times, same result', () => {
  const fn = constant(42);
  return fn() === 42 && fn() === 42 && fn() === 42;
});

// S8: Composable
test('S8: compose(constant(42), identity)() → 42', () => {
  return compose(constant(42), identity)(undefined as unknown) === 42;
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
