/**
 * compare — Holdout Scenario Tests
 */
import { compare, compareBy, reverseCompare } from './index';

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

function arraysEqual<T>(a: T[], b: T[]): boolean {
  if (a.length !== b.length) return false;
  return a.every((v, i) => v === b[i]);
}

// S1: Less than
test('S1: Less than — compare(1, 2) → -1', () => compare(1, 2) === -1);

// S2: Greater than
test('S2: Greater than — compare(5, 3) → 1', () => compare(5, 3) === 1);

// S3: Equal
test('S3: Equal — compare(4, 4) → 0', () => compare(4, 4) === 0);

// S4: Strings lexicographic
test('S4a: Strings — compare("apple", "banana") → -1', () => compare("apple", "banana") === -1);
test('S4b: Strings — compare("banana", "apple") → 1', () => compare("banana", "apple") === 1);
test('S4c: Strings — compare("same", "same") → 0', () => compare("same", "same") === 0);

// S5: Consistency
test('S5: Consistency — if compare(a,b) = -1 then compare(b,a) = 1', () => {
  const a = 1, b = 2;
  return compare(a, b) === -1 && compare(b, a) === 1;
});

// S6: compareBy
test('S6a: compareBy age — {age: 25} vs {age: 30} → -1', () => {
  return compareBy((x: {age: number}) => x.age)({age: 25}, {age: 30}) === -1;
});
test('S6b: compareBy age — {age: 30} vs {age: 25} → 1', () => {
  return compareBy((x: {age: number}) => x.age)({age: 30}, {age: 25}) === 1;
});

// S7: compareBy with strings
test('S7: compareBy name — Alice vs Bob → -1', () => {
  return compareBy((x: {name: string}) => x.name)({name: "Alice"}, {name: "Bob"}) === -1;
});

// S8: reverseCompare
test('S8a: reverseCompare — rev(1, 2) → 1', () => {
  const rev = reverseCompare(compare);
  return rev(1, 2) === 1;
});
test('S8b: reverseCompare — rev(5, 3) → -1', () => {
  const rev = reverseCompare(compare);
  return rev(5, 3) === -1;
});

// S9: Composable — usable as sort comparator
test('S9a: sort([3, 1, 2], compare) → [1, 2, 3]', () => {
  const result = [3, 1, 2].sort(compare);
  return arraysEqual(result, [1, 2, 3]);
});
test('S9b: sort([3, 1, 2], reverseCompare(compare)) → [3, 2, 1]', () => {
  const result = [3, 1, 2].sort(reverseCompare(compare));
  return arraysEqual(result, [3, 2, 1]);
});

// S10: compareBy composable
test('S10: sort people by age', () => {
  const people = [{age: 30, name: "B"}, {age: 20, name: "A"}, {age: 25, name: "C"}];
  const sorted = [...people].sort(compareBy(p => p.age));
  return sorted[0].age === 20 && sorted[1].age === 25 && sorted[2].age === 30;
});

// S11 and S12: NaN goes last (spec, 22 Nov 2026; proved sound in proofs/lean, nanLast_*)
test('S11a: compare(NaN, 1) → 1', () => compare(NaN, 1) === 1);
test('S11b: compare(1, NaN) → -1', () => compare(1, NaN) === -1);
test('S11c: compare(NaN, Infinity) → 1', () => compare(NaN, Infinity) === 1);
test('S11d: compare(NaN, NaN) → 0', () => compare(NaN, NaN) === 0);
test('S11e: consistent with NaN in every pair', () => {
  const xs = [NaN, -1.5, 0, 2, Infinity];
  return xs.every(a => xs.every(b => compare(a, b) === -compare(b, a) || (compare(a, b) === 0 && compare(b, a) === 0)));
});
test('S12a: sort([3, NaN, 1, 2], compare) → [1, 2, 3, NaN]', () => {
  const r = [3, NaN, 1, 2].sort(compare);
  return r[0] === 1 && r[1] === 2 && r[2] === 3 && Number.isNaN(r[3]);
});
test('S12b: sort([NaN, 2, NaN, 1], compare) → [1, 2, NaN, NaN]', () => {
  const r = [NaN, 2, NaN, 1].sort(compare);
  return r[0] === 1 && r[1] === 2 && Number.isNaN(r[2]) && Number.isNaN(r[3]);
});
test('S12c: sort([3, NaN, 1], reverseCompare(compare)) → [NaN, 3, 1]', () => {
  const r = [3, NaN, 1].sort(reverseCompare(compare));
  return Number.isNaN(r[0]) && r[1] === 3 && r[2] === 1;
});

// S13: strings by code point (as Python and Go)
test('S13a: compare("｡", "😀") → -1', () => compare('｡', '😀') === -1);
test('S13b: compare("😀", "｡") → 1', () => compare('😀', '｡') === 1);
test('S13c: a prefix comes first', () => compare('a😀', 'a😀b') === -1 && compare('a😀b', 'a😀') === 1);
test('S13d: equal strings with emoji', () => compare('😀', '😀') === 0);
test('S13e: sort(["😀", "｡", "a"]) → ["a", "｡", "😀"]', () => ['😀', '｡', 'a'].sort(compare).join('') === 'a｡😀');
test('S13f: ASCII order unchanged', () => compare('apple', 'banana') === -1 && compare('B', 'a') === -1);

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
