/**
 * equals — Holdout Scenario Tests
 */
import { equals, equalsTo, deepEquals } from './index';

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

// S1: Same number
test('S1: equals(42, 42) → true', () => equals(42, 42) === true);

// S2: Different numbers
test('S2: equals(42, 43) → false', () => equals(42, 43) === false);

// S3: Same string
test('S3: equals("hello", "hello") → true', () => equals("hello", "hello") === true);

// S4: null equals null
test('S4: equals(null, null) → true', () => equals(null, null) === true);

// S5: NaN equals NaN
test('S5: equals(NaN, NaN) → true', () => equals(NaN, NaN) === true);

// S6: Different types
test('S6: equals(42, "42") → false', () => equals(42, "42" as any) === false);

// S7: equalsTo curried
test('S7a: equalsTo(5)(5) → true', () => equalsTo(5)(5) === true);
test('S7b: equalsTo(5)(3) → false', () => equalsTo(5)(3) === false);

// S8: deepEquals — flat objects
test('S8a: deepEquals flat objects — same', () => 
  deepEquals({a: 1, b: 2}, {a: 1, b: 2}) === true);
test('S8b: deepEquals flat objects — different', () => 
  deepEquals({a: 1, b: 2}, {a: 1, b: 3}) === false);

// S9: deepEquals — nested
test('S9a: deepEquals nested — same', () => 
  deepEquals({a: {b: {c: 1}}}, {a: {b: {c: 1}}}) === true);
test('S9b: deepEquals nested — different', () => 
  deepEquals({a: {b: {c: 1}}}, {a: {b: {c: 2}}}) === false);

// S10: deepEquals — arrays
test('S10a: deepEquals arrays — same', () => 
  deepEquals([1, 2, 3], [1, 2, 3]) === true);
test('S10b: deepEquals arrays — different length', () => 
  deepEquals([1, 2, 3], [1, 2]) === false);

// S11: deepEquals — circular reference (must not infinite loop)
test('S11: deepEquals circular reference — no infinite loop', () => {
  const a: any = {};
  a.self = a;
  const b: any = {};
  b.self = b;
  // Should complete without hanging
  const result = deepEquals(a, b);
  // The result can be true (structurally same) or false (implementation-dependent)
  // Key is that it doesn't hang
  return typeof result === 'boolean';
});

// S12: equalsTo composable
test('S12: equalsTo composable with filter', () => {
  const filterBy = <T>(pred: (x: T) => boolean) => (arr: T[]) => arr.filter(pred);
  const result = filterBy(equalsTo(0))([0, 1, 0, 2]);
  return arraysEqual(result, [0, 0]);
});

// Rules proved in proofs/lean (deepEq_*), checked against this code
test('Lean: deepEquals agrees with equals on single values', () => {
  const vs: unknown[] = [1, 1.0, true, false, 0, -0, NaN, '1', null, undefined];
  return vs.every(a => vs.every(b => deepEquals(a, b) === equals(a, b)));
});
test('Lean: deepEquals is symmetric', () => {
  const xs: unknown[] = [{a: 1}, {a: 1, b: 2}, [1, [2]], {x: [NaN]}, null, undefined, 's', [1]];
  return xs.every(a => xs.every(b => deepEquals(a, b) === deepEquals(b, a)));
});
test('Lean: an extra key on either side is not equal', () => !deepEquals({a: 1}, {a: 1, b: 2}) && !deepEquals({a: 1, b: 2}, {a: 1}));
test('Lean: NaN inside a list, and key order does not matter', () => deepEquals({x: [NaN]}, {x: [NaN]}) && deepEquals({a: 1, b: 2}, {b: 2, a: 1}));
test('Lean: null is not undefined, a list is not an object', () => !deepEquals(null, undefined) && !deepEquals([], {}));

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
