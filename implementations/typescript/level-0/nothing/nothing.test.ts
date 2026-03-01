/**
 * HOLDOUT SCENARIO RUNNER for: nothing
 *
 * Tests from SCENARIOS.md — the holdout set.
 */

import { nothing, isNothing, withDefault } from './index';
import { pair, first, second } from '../pair/index';
import { equals } from '../equals/index';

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

console.log('\n🧪 HOLDOUT SCENARIOS: nothing\n');

// S1: isNothing true
test('S1: isNothing(nothing) → true', () => isNothing(nothing) === true);

// S2: isNothing false — number
test('S2: isNothing(0) → false', () => isNothing(0) === false);

// S3: isNothing false — empty string
test('S3: isNothing("") → false', () => isNothing('') === false);

// S4: isNothing false — false
test('S4: isNothing(false) → false', () => isNothing(false) === false);

// S5: isNothing false — object
test('S5: isNothing({}) → false', () => isNothing({}) === false);

// S6: withDefault — nothing case
test('S6: withDefault(nothing, 42) → 42', () => withDefault(nothing, 42) === 42);

// S7: withDefault — value present
test('S7: withDefault(5, 42) → 5', () => withDefault(5, 42) === 5);

// S8: withDefault — false is a value
test('S8: withDefault(false, true) → false', () => withDefault(false, true) === false);

// S9: Equality — nothing equals nothing
test('S9: equals(nothing, nothing) → true', () => equals(nothing, nothing) === true);

// S10: Pair with nothing
test('S10a: pair(1, nothing) is valid', () => {
  const p = pair(1 as any, nothing as any);
  return first(p) === 1;
});
test('S10b: second(pair(1, nothing)) → nothing', () => {
  const p = pair(1 as any, nothing as any);
  return second(p) === nothing;
});
test('S10c: isNothing(second(pair(1, nothing))) → true', () => {
  const p = pair(1 as any, nothing as any);
  return isNothing(second(p));
});

// S11: Nothing is idempotent — withDefault(withDefault(nothing, nothing), 42) → 42
test('S11: withDefault(withDefault(nothing, nothing), 42) → 42', () => {
  const inner = withDefault(nothing, nothing);
  return withDefault(inner as any, 42) === 42;
});

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
console.log(`nothing: ${passed}/${passed + failed} scenarios passed`);
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`);
else console.log(`❌ ${failed} FAILED`);
if (failed > 0) process.exit(1);
