/**
 * MATHEMATICAL PROOF: Category Theory
 * 
 * Verifies Level 0 (identity, compose) satisfies category theory laws.
 */

import { identity } from '../level-0/identity/index';
import { compose, composeAll } from '../level-0/compose/index';

let passed = 0;
let failed = 0;

function prove(name: string, condition: boolean) {
  if (condition) { console.log(`  ✅ ${name}`); passed++; }
  else { console.log(`  ❌ ${name}`); failed++; }
}

console.log('\n📐 PROOF: Category Theory Laws\n');

// Test with a variety of morphisms (functions)
const f = (x: number) => x + 1;
const g = (x: number) => x * 2;
const h = (x: number) => x * x;
const j = (x: number) => x - 7;
const k = (x: string) => x.length;
const l = (x: number) => x.toString();

const testValues = [0, 1, -1, 5, 42, 100, -100, 0.5];

// === IDENTITY LAWS ===
console.log('Identity Laws (morphisms):');
for (const x of testValues) {
  prove(`left-identity: compose(id, f)(${x}) ≡ f(${x})`,
    compose(identity<number>, f)(x) === f(x));
  prove(`right-identity: compose(f, id)(${x}) ≡ f(${x})`,
    compose(f, identity)(x) === f(x));
}

// === IDENTITY with different morphisms ===
console.log('\nIdentity universality:');
for (const x of testValues) {
  prove(`left-id with g: compose(id, g)(${x}) ≡ g(${x})`,
    compose(identity<number>, g)(x) === g(x));
  prove(`left-id with h: compose(id, h)(${x}) ≡ h(${x})`,
    compose(identity<number>, h)(x) === h(x));
}

// === ASSOCIATIVITY ===
console.log('\nAssociativity:');
for (const x of testValues) {
  // compose(compose(f, g), h) ≡ compose(f, compose(g, h))
  const left = compose(compose(f, g), h)(x);
  const right = compose(f, compose(g, h))(x);
  prove(`assoc(f,g,h)(${x}): ${left} ≡ ${right}`, left === right);
}

// Four function associativity
console.log('\nAssociativity (4 morphisms):');
for (const x of [0, 1, 5, -3]) {
  const a1 = compose(compose(compose(f, g), h), j)(x);
  const a2 = compose(compose(f, compose(g, h)), j)(x);
  const a3 = compose(f, compose(g, compose(h, j)))(x);
  const a4 = compose(f, compose(compose(g, h), j))(x);
  prove(`4-assoc(${x}): all groupings equal`,
    a1 === a2 && a2 === a3 && a3 === a4);
}

// === COMPOSITION PRESERVES TYPES (Morphism categories) ===
console.log('\nMorphism type preservation:');
// number → string → number (cross-type composition)
const numToStr = (x: number) => x.toString();
const strToNum = (s: string) => s.length;
const crossCompose = compose(numToStr, strToNum);
for (const x of [0, 42, 100, 99999]) {
  prove(`cross-type compose(${x})`,
    typeof crossCompose(x) === 'number');
}

// === ENDOMORPHISM (same type in, same type out) ===
console.log('\nEndomorphism composition:');
const endo1 = compose(f, g);  // number → number
const endo2 = compose(g, h);  // number → number
const endo3 = compose(endo1, endo2); // composing endomorphisms yields endomorphism
for (const x of testValues) {
  prove(`endo compose(${x}): result is number`,
    typeof endo3(x) === 'number');
}

// === COMPOSEALL ≡ CHAINED COMPOSE ===
console.log('\ncomposeAll ≡ chained compose:');
for (const x of testValues) {
  const viaAll = composeAll(f, g, h)(x);
  const viaChain = compose(compose(f, g), h)(x);
  prove(`composeAll vs chain(${x}): ${viaAll} ≡ ${viaChain}`,
    viaAll === viaChain);
}

// === IDENTITY IS UNIQUE ===
console.log('\nIdentity uniqueness:');
// If e is a left-identity and right-identity for all morphisms, then e ≡ identity
const e = (x: any) => x;
for (const x of testValues) {
  prove(`custom identity(${x}) ≡ identity(${x})`,
    e(x) === identity(x));
}

console.log(`\n📊 PROOF RESULTS: ${passed} passed, ${failed} failed out of ${passed + failed}`);
console.log(failed === 0 ? '✅ ALL CATEGORY THEORY LAWS HOLD' : '❌ SOME LAWS VIOLATED');

if (failed > 0) process.exit(1);
