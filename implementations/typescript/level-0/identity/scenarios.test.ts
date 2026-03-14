/**
 * HOLDOUT SCENARIO RUNNER for: identity
 * 
 * These tests come from SCENARIOS.md — the builder never sees these
 * during implementation. This is the holdout set.
 */

import { identity } from './index';

// Helper: minimal compose for testing identity laws
function compose<A, B, C>(f: (a: A) => B, g: (b: B) => C): (a: A) => C {
  return (x: A) => g(f(x));
}

// Monomorphic identity for use with compose (avoids generic inference issues)
const id = (x: number): number => identity(x);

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

function assertStrictEqual(name: string, actual: any, expected: any) {
  assert(name, actual === expected, `expected ${expected}, got ${actual}`);
}

console.log('\n🧪 HOLDOUT SCENARIOS: identity\n');

// S1: Number
assertStrictEqual('S1: Number', identity(42), 42);

// S2: String
assertStrictEqual('S2: String', identity("hello"), "hello");

// S3: Boolean
assertStrictEqual('S3: Boolean', identity(true), true);

// S4: Null
assertStrictEqual('S4: Null', identity(null), null);

// S5: Object — same reference
const obj = { a: 1, b: 2 };
assertStrictEqual('S5: Object (same ref)', identity(obj), obj);

// S6: Array — same reference
const arr = [1, 2, 3];
assertStrictEqual('S6: Array (same ref)', identity(arr), arr);

// S7: Function — same reference
const f = (x: number) => x + 1;
assertStrictEqual('S7: Function (same ref)', identity(f), f);

// S8: Nested — identity(identity) === identity
assertStrictEqual('S8: identity(identity) === identity', identity(identity), identity);

// S9: Composition left-identity — compose(identity, f)(x) === f(x)
const addOne = (x: number) => x + 1;
assertStrictEqual('S9: Left-identity', compose(id, addOne)(5), addOne(5));

// S10: Composition right-identity — compose(f, identity)(x) === f(x)
assertStrictEqual('S10: Right-identity', compose(addOne, id)(5), addOne(5));

console.log(`\n📊 Results: ${passed} passed, ${failed} failed out of ${passed + failed}\n`);

if (failed > 0) {
  process.exit(1);
}
