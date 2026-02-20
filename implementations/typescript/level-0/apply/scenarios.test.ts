/**
 * HOLDOUT SCENARIO RUNNER for: apply
 */

import { apply, applyTo, applyAll, applyLater } from './index';
import { identity } from '../identity/index';
import { compose } from '../compose/index';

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

console.log('\n🧪 HOLDOUT SCENARIOS: apply\n');

// S1: Basic application
const inc = (x: number) => x + 1;
assert('S1: apply(x → x+1, 5) → 6', apply(inc, 5) === 6);

// S2: Apply with identity
assert('S2: apply(identity, 42) → 42', apply(identity, 42) === 42);

// S3: Apply with constant
const constant = <T>(val: T) => (_: unknown) => val;
assert('S3: apply(constant("hello"), 999) → "hello"', apply(constant('hello'), 999) === 'hello');

// S4: applyTo — value first
const double = (x: number) => x * 2;
assert('S4: applyTo(5)(x → x*2) → 10', applyTo(5)(double) === 10);

// S5: applyTo — many functions, one value
const results = [
  (x: number) => x + 1,
  (x: number) => x * 2,
  (x: number) => x * x,
].map(applyTo(3));
assert('S5: [x→x+1, x→x*2, x→x²].map(applyTo(3)) → [4, 6, 9]',
  results[0] === 4 && results[1] === 6 && results[2] === 9);

// S6: applyAll — spread
const sum3 = (a: number, b: number, c: number) => a + b + c;
assert('S6: applyAll((a,b,c)→a+b+c, [1,2,3]) → 6',
  applyAll(sum3, [1, 2, 3]) === 6);

// S7: applyLater — deferred (thunk)
const thunk = applyLater(inc, 5);
assert('S7a: applyLater returns a function (not the value)', typeof thunk === 'function');
assert('S7b: thunk() → 6', thunk() === 6);

// S8: No mutation
const originalFn = (x: number) => x + 10;
const originalVal = 7;
apply(originalFn, originalVal);
assert('S8a: fn unchanged after apply', originalFn(1) === 11);
assert('S8b: value unchanged after apply', originalVal === 7);

// S9: Compose expressed as apply
const f = (x: number) => x + 1;
const g = (x: number) => x * 2;
const x = 5;
assert('S9: apply(g, apply(f, x)) ≡ compose(f, g)(x)',
  apply(g, apply(f, x)) === compose(f, g)(x));

// S10: applyTo composable — works in pipeline / map
const fns = [inc, double, (n: number) => n * n];
const applied = fns.map(applyTo(4));
assert('S10a: applyTo(4) works via map → [5, 8, 16]',
  applied[0] === 5 && applied[1] === 8 && applied[2] === 16);

// Bonus: apply is consistent with direct call
for (const val of [0, 1, -1, 42, 100]) {
  assert(`Bonus: apply(inc, ${val}) ≡ inc(${val})`, apply(inc, val) === inc(val));
}

console.log(`\n📊 Results: ${passed} passed, ${failed} failed out of ${passed + failed}\n`);

if (failed > 0) process.exit(1);
