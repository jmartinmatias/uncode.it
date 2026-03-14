/**
 * HOLDOUT SCENARIO RUNNER for: compose
 */

import { compose, composeRight, composeAll } from './index';
import { identity } from '../identity/index';

// Monomorphic identity for use with compose (avoids generic inference issues)
const id = (x: number): number => identity(x);

let passed = 0;
let failed = 0;

function assert(name: string, condition: boolean, detail?: string) {
  if (condition) { console.log(`  ✅ ${name}`); passed++; }
  else { console.log(`  ❌ ${name}${detail ? ` — ${detail}` : ''}`); failed++; }
}

console.log('\n🧪 HOLDOUT SCENARIOS: compose\n');

// S1: Basic left-to-right
assert('S1: compose(+1, *2)(5) → 12',
  compose((x: number) => x + 1, (x: number) => x * 2)(5) === 12);

// S2: Basic right-to-left
assert('S2: composeRight(+1, *2)(5) → 11',
  composeRight((x: number) => x + 1, (x: number) => x * 2)(5) === 11);

// S3: Type transformation
assert('S3: compose(toString, length)(42) → 2',
  compose((n: number) => n.toString(), (s: string) => s.length)(42) === 2);

// S4: Left identity
const addOne = (x: number) => x + 1;
assert('S4: compose(identity, f)(x) ≡ f(x)',
  compose(id, addOne)(5) === addOne(5));

// S5: Right identity
assert('S5: compose(f, identity)(x) ≡ f(x)',
  compose(addOne, id)(5) === addOne(5));

// S6: Associativity
const f = (x: number) => x + 1;
const g = (x: number) => x * 2;
const h = (x: number) => x - 3;
assert('S6: compose(compose(f,g), h)(5) ≡ compose(f, compose(g,h))(5)',
  compose(compose(f, g), h)(5) === compose(f, compose(g, h))(5));

// S7: composeAll — multiple functions
assert('S7: composeAll(+1, *2, -3)(5) → 9',
  composeAll((x: number) => x + 1, (x: number) => x * 2, (x: number) => x - 3)(5) === 9);

// S8: composeAll — empty (identity)
assert('S8: composeAll()(42) → 42',
  composeAll()(42) === 42);

// S9: composeAll — single function
assert('S9: composeAll(+1)(5) → 6',
  composeAll((x: number) => x + 1)(5) === 6);

// S10: Lazy — does not execute eagerly
let sideEffect = 0;
const fn = compose(() => { sideEffect++; return 1; }, (x: number) => { sideEffect++; return x; });
assert('S10: Lazy (no execution before call)', sideEffect === 0);
fn(undefined as any);
assert('S10b: Executes when called', sideEffect === 2);

// S11: Error propagation
let gCalled = false;
try {
  compose(
    () => { throw new Error("boom"); },
    () => { gCalled = true; return 1; }
  )(1);
  assert('S11: Error propagation', false);
} catch (e: any) {
  assert('S11: f throws, g never called', !gCalled && e.message === "boom");
}

// S12: Composing compose itself
const fj = (x: number) => x + 10;
const gj = (x: number) => x * 3;
const hj = (x: number) => x - 1;
const jj = (x: number) => x * 2;
const doubleCompose = compose(compose(fj, gj), compose(hj, jj));
// (5+10=15, 15*3=45) then (45-1=44, 44*2=88)
assert('S12: Composing compose itself', doubleCompose(5) === 88);

console.log(`\n📊 Results: ${passed} passed, ${failed} failed out of ${passed + failed}\n`);
if (failed > 0) process.exit(1);
