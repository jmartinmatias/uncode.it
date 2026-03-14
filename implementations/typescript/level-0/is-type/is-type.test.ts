/**
 * is-type — Holdout Scenario Tests
 */
import {
  isType, isNumber, isString, isBool, isFunction, isList, isPair, isNothingType
} from './index';
import { nothing } from '../nothing/index';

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

// Helper to create a pair for testing (using _isPair as the pair module does)
const pair = <A, B>(first: A, second: B) => ({ _isPair: true as const, first, second });

// Local helpers for composability tests
const identity = <T>(x: T): T => x;
const guard = <T>(checks: { check: (x: T) => boolean; message: string }[]) => (value: T) => {
  for (const { check, message } of checks) {
    if (!check(value)) {
      return { ok: false, message };
    }
  }
  return { ok: true };
};

// S1: Number
test('S1a: isType(42) → "number"', () => isType(42) === 'number');
test('S1b: isNumber(42) → true', () => isNumber(42) === true);
test('S1c: isNumber("42") → false', () => isNumber("42") === false);

// S2: String
test('S2a: isType("hello") → "string"', () => isType("hello") === 'string');
test('S2b: isString("hello") → true', () => isString("hello") === true);
test('S2c: isString(42) → false', () => isString(42) === false);

// S3: Boolean
test('S3a: isType(true) → "boolean"', () => isType(true) === 'boolean');
test('S3b: isBool(false) → true', () => isBool(false) === true);
test('S3c: isBool(0) → false', () => isBool(0) === false);

// S4: Function
test('S4a: isType(x → x) → "function"', () => isType((x: any) => x) === 'function');
test('S4b: isFunction(identity) → true', () => isFunction(identity) === true);
test('S4c: isFunction(42) → false', () => isFunction(42) === false);

// S5: Nothing
test('S5a: isType(nothing) → "nothing"', () => isType(nothing) === 'nothing');
test('S5b: isNothingType(nothing) → true', () => isNothingType(nothing) === true);

// S6: Pair
test('S6a: isType(pair(1,2)) → "pair"', () => isType(pair(1, 2)) === 'pair');
test('S6b: isPair(pair(1,2)) → true', () => isPair(pair(1, 2)) === true);
test('S6c: isPair([1,2]) → false', () => isPair([1, 2]) === false);

// S7: Composable as predicates
test('S7a: guard with isNumber passes', () => {
  const result = guard([{ check: isNumber, message: 'must be number' }])(42);
  return result.ok === true;
});
test('S7b: guard with isNumber fails', () => {
  const result = guard([{ check: isNumber, message: 'must be number' }])("hi" as any);
  return result.ok === false;
});

// S8: In select (simplified — testing predicates work for dispatch)
test('S8: select-like dispatch', () => {
  const dispatch = (x: any) => {
    if (isNumber(x)) return x * 2;
    if (isString(x)) return x.length;
    return null;
  };
  return dispatch(5) === 10 && dispatch("hello") === 5;
});

// S9: Edge — empty string
test('S9: isString("") → true', () => isString("") === true);

// S10: Edge — zero
test('S10: isNumber(0) → true', () => isNumber(0) === true);

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
