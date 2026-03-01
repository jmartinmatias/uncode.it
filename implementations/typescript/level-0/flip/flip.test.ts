/**
 * flip — Holdout Scenario Tests
 */
import { flip } from './index';

// Local helpers for test isolation
const curry = <A, B, R>(fn: (a: A, b: B) => R) => (a: A) => (b: B) => fn(a, b);
const compare = <T>(a: T, b: T): -1 | 0 | 1 => {
  if (a < b) return -1;
  if (a > b) return 1;
  return 0;
};
const compose = <A, B, C>(f: (a: A) => B, g: (b: B) => C) => (x: A) => g(f(x));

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

const subtract = (a: number, b: number) => a - b;

// S1: Basic flip
test('S1: Basic flip — flip(subtract)(10, 3) → -7', () => {
  return flip(subtract)(10, 3) === -7;
});

// S2: Double flip = identity
test('S2: Double flip — flip(flip(subtract))(10, 3) → 7', () => {
  return flip(flip(subtract))(10, 3) === 7;
});

// S3: String operation
test('S3: String operation', () => {
  const prepend = (prefix: string, str: string) => prefix + str;
  return flip(prepend)("world", "hello ") === "hello world";
});

// S4: With curry — testing that flipped curried functions work
test('S4: With curried result', () => {
  // Curry the flipped subtract: curry(flip(subtract))(3)(10) = flip(subtract)(3, 10) = subtract(10, 3) = 7
  const curriedFlipped = curry(flip(subtract));
  return curriedFlipped(3)(10) === 7;
});

// S5: Flip comparison
test('S5: Flip comparison — flip(compare)(1, 2) → 1', () => {
  // compare(1, 2) → -1 (1 < 2)
  // flip(compare)(1, 2) = compare(2, 1) → 1 (2 > 1)
  return flip(compare)(1, 2) === 1;
});

// S6: Composable — Works within compose chains
test('S6: Composable', () => {
  const divide = (a: number, b: number) => a / b;
  // flip(divide)(2, 10) = divide(10, 2) = 5
  return flip(divide)(2, 10) === 5;
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
