/**
 * AXIOMATIC PROOF: Level 0 - Composition Identity
 *
 * Verifies that `identity` is the unit element for `compose`.
 * That is, composing any function `f` with `identity` (from either side)
 * should yield `f` itself.
 *
 * Laws verified:
 *   - compose(identity, f) = f
 *   - compose(f, identity) = f
 */

import { identity } from './identity/index';
import { compose } from './compose/index';
import { apply } from './apply/index'; // For applying composed functions

let passed = 0;
let failed = 0;

function prove(name: string, condition: boolean, detail?: string) {
  if (condition) {
    console.log(`  ✅ ${name}`);
    passed++;
  } else {
    console.log(`  ❌ ${name}${detail ? ` — ${detail}` : ''}`);
    failed++;
  }
}

// Sample functions for testing
const inc = (x: number) => x + 1;
const double = (x: number) => x * 2;
const square = (x: number) => x * x;
const capitalize = (s: string) => s.toUpperCase();

// Use a consistent identity function for numbers and strings
const numIdentity = identity as (x: number) => number;
const strIdentity = identity as (x: string) => string;

console.log('\n📐 PROOF: Level 0 - Composition Identity (identity is unit of compose)\n');

// === LAW 1: compose(identity, f) = f ===
console.log('Law 1: compose(identity, f) = f');
const numSamples = [0, 1, 5, -1, 100];
const strSamples = ["hello", "world", "", "typescript"];

// For number functions
for (const x of numSamples) {
  const composedInc = compose(numIdentity, inc);
  prove(`compose(identity, inc)(${x}) ≡ inc(${x})`, composedInc(x) === inc(x));

  const composedDouble = compose(numIdentity, double);
  prove(`compose(identity, double)(${x}) ≡ double(${x})`, composedDouble(x) === double(x));
}

// For string functions
for (const s of strSamples) {
  const composedCapitalize = compose(strIdentity, capitalize);
  prove(`compose(identity, capitalize)('${s}') ≡ capitalize('${s}')`, composedCapitalize(s) === capitalize(s));
}

// === LAW 2: compose(f, identity) = f ===
console.log('\nLaw 2: compose(f, identity) = f');

// For number functions
for (const x of numSamples) {
  const composedInc = compose(inc, numIdentity);
  prove(`compose(inc, identity)(${x}) ≡ inc(${x})`, composedInc(x) === inc(x));

  const composedDouble = compose(double, numIdentity);
  prove(`compose(double, identity)(${x}) ≡ double(${x})`, composedDouble(x) === double(x));
}

// For string functions
for (const s of strSamples) {
  const composedCapitalize = compose(capitalize, strIdentity);
  prove(`compose(capitalize, identity)('${s}') ≡ capitalize('${s}')`, composedCapitalize(s) === capitalize(s));
}

// === VERIFICATION VIA APPLY (S9 FROM apply SCENARIOS) ===
// apply(g, apply(f, x)) ≡ compose(f, g)(x)
console.log('\nVerification via Apply (Composition defined by Apply):');
const f_num = (x: number) => x + 1;
const g_num = (x: number) => x * 2;

for (const x of numSamples) {
  const viaApply = apply(g_num, apply(f_num, x));
  const viaCompose = compose(f_num, g_num)(x);
  prove(`apply(g, apply(f, ${x})) ≡ compose(f, g)(${x})`, viaApply === viaCompose);
}

// === SUMMARY ===
console.log(`\n📊 PROOF RESULTS: ${passed} passed, ${failed} failed out of ${passed + failed}`);
console.log(failed === 0 ? '✅ ALL LEVEL 0 COMPOSITION IDENTITY LAWS HOLD' : '❌ SOME LAWS VIOLATED');

if (failed > 0) process.exit(1);
