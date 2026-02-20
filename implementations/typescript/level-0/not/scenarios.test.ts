/**
 * HOLDOUT SCENARIO RUNNER for: not
 */

import { not, notFn } from './index';

let passed = 0;
let failed = 0;

function assert(name: string, condition: boolean, detail?: string) {
  if (condition) {
    console.log(`  ✅ ${name}`);
    passed++;
  } else {
    console.log(`  ❌ ${name}${detail ? ` — ${detail}` : ''}`);
    failed++;
  }
}

console.log('\n🧪 HOLDOUT SCENARIOS: not\n');

// S1: not true
assert('S1: not(true) → false', not(true) === false);

// S2: not false
assert('S2: not(false) → true', not(false) === true);

// S3: notFn basic
const isPositive = (x: number) => x > 0;
assert('S3a: notFn(isPositive)(5) → false', notFn(isPositive)(5) === false);
assert('S3b: notFn(isPositive)(-3) → true', notFn(isPositive)(-3) === true);

// S4: Double negation
assert('S4: notFn(notFn(isPositive))(5) → true', notFn(notFn(isPositive))(5) === true);

// S5: notFn preserves input type
const isLong = (s: string) => s.length > 3;
assert('S5a: notFn(isLong)("hi") → true', notFn(isLong)("hi") === true);
assert('S5b: notFn(isLong)("hello") → false', notFn(isLong)("hello") === false);

// S6: Composable — notFn returns a function
assert('S6: notFn returns function', typeof notFn(isPositive) === 'function');

// S7: Truthy/falsy (TypeScript is loosely typed enough)
assert('S7a: not on truthy (1 as any)', not(1 as any) === false);
assert('S7b: not on falsy (0 as any)', not(0 as any) === true);

console.log(`\n📊 Results: ${passed} passed, ${failed} failed out of ${passed + failed}\n`);

if (failed > 0) process.exit(1);
