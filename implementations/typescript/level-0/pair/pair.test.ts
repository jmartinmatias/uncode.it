/**
 * HOLDOUT SCENARIO RUNNER for: pair
 *
 * Tests from SCENARIOS.md — the holdout set.
 */

import { pair, first, second, mapPair } from './index';
import { nothing, isNothing } from '../nothing/index';
import { identity } from '../identity/index';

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

console.log('\n🧪 HOLDOUT SCENARIOS: pair\n');

// S1: Create and access
test('S1a: first(pair(1,2)) → 1', () => first(pair(1, 2)) === 1);
test('S1b: second(pair(1,2)) → 2', () => second(pair(1, 2)) === 2);

// S2: Different types
test('S2a: first(pair("name",42)) → "name"', () => first(pair('name', 42)) === 'name');
test('S2b: second(pair("name",42)) → 42', () => second(pair('name', 42)) === 42);

// S3: Nested pairs
test('S3a: first(first(pair(pair(1,2), pair(3,4)))) → 1', () => {
  const p = pair(pair(1, 2), pair(3, 4));
  return first(first(p)) === 1;
});
test('S3b: second(second(pair(pair(1,2), pair(3,4)))) → 4', () => {
  const p = pair(pair(1, 2), pair(3, 4));
  return second(second(p)) === 4;
});

// S4: mapPair
test('S4: mapPair(x=>x+1, x=>x*2, pair(1,2)) → pair(2,4)', () => {
  const result = mapPair((x: number) => x + 1, (x: number) => x * 2, pair(1, 2));
  return first(result) === 2 && second(result) === 4;
});

// S5: mapPair with identity
test('S5: mapPair(identity, identity, pair(1,2)) → values equal', () => {
  const p = pair(1, 2);
  const result = mapPair(identity, identity, p);
  return first(result) === 1 && second(result) === 2;
});

// S6: Immutability — operations don't change original
test('S6: Immutability', () => {
  const p = pair(1, 2);
  mapPair((x: number) => x + 100, (x: number) => x + 100, p);
  return first(p) === 1 && second(p) === 2;
});

// S7: Functions as values
test('S7a: apply(first(pair(fn1,fn2)), 5) → 6', () => {
  const p = pair((x: number) => x + 1, (x: number) => x * 2);
  return first(p)(5) === 6;
});
test('S7b: apply(second(pair(fn1,fn2)), 5) → 10', () => {
  const p = pair((x: number) => x + 1, (x: number) => x * 2);
  return second(p)(5) === 10;
});

// S8: Pair with nothing
test('S8a: first(pair(42, nothing)) → 42', () => {
  const p = pair(42, nothing as any);
  return first(p) === 42;
});
test('S8b: second(pair(42, nothing)) → nothing', () => {
  const p = pair(42, nothing as any);
  return second(p) === nothing;
});

// S9: Linked list via pairs
test('S9: Linked list', () => {
  const list = pair(1, pair(2, pair(3, nothing as any)));
  return (
    first(list) === 1 &&
    first(second(list)) === 2 &&
    first(second(second(list))) === 3 &&
    isNothing(second(second(second(list))))
  );
});

// S10: Structural equality — pairs with same values have same contents
test('S10: equals(pair(1,2), pair(1,2)) structurally', () => {
  const p1 = pair(1, 2);
  const p2 = pair(1, 2);
  return first(p1) === first(p2) && second(p1) === second(p2);
});

console.log(`\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━`);
console.log(`pair: ${passed}/${passed + failed} scenarios passed`);
if (failed === 0) console.log(`✅ ALL HOLDOUT SCENARIOS PASS`);
else console.log(`❌ ${failed} FAILED`);
if (failed > 0) process.exit(1);
