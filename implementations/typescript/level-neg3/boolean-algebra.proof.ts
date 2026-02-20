/**
 * MATHEMATICAL PROOF: Boolean Algebra
 * 
 * Verifies Level 0 (not/and/or) satisfies all boolean algebra laws.
 * Exhaustive: tests all combinations of true/false.
 */

import { not } from '../level-0/not/index';

// Minimal and/or until Level 0 implementations exist
function and(a: boolean, b: boolean): boolean { return a && b; }
function or(a: boolean, b: boolean): boolean { return a || b; }

let passed = 0;
let failed = 0;

function prove(name: string, condition: boolean) {
  if (condition) { console.log(`  ✅ ${name}`); passed++; }
  else { console.log(`  ❌ ${name}`); failed++; }
}

// Exhaustive: test for all boolean combinations
const bools = [true, false];

console.log('\n📐 PROOF: Boolean Algebra Laws\n');

// === IDENTITY ===
console.log('Identity:');
for (const a of bools) {
  prove(`and(${a}, true) ≡ ${a}`, and(a, true) === a);
  prove(`or(${a}, false) ≡ ${a}`, or(a, false) === a);
}

// === ANNIHILATION ===
console.log('\nAnnihilation:');
for (const a of bools) {
  prove(`and(${a}, false) ≡ false`, and(a, false) === false);
  prove(`or(${a}, true) ≡ true`, or(a, true) === true);
}

// === IDEMPOTENCE ===
console.log('\nIdempotence:');
for (const a of bools) {
  prove(`and(${a}, ${a}) ≡ ${a}`, and(a, a) === a);
  prove(`or(${a}, ${a}) ≡ ${a}`, or(a, a) === a);
}

// === COMPLEMENT ===
console.log('\nComplement:');
for (const a of bools) {
  prove(`and(${a}, not(${a})) ≡ false`, and(a, not(a)) === false);
  prove(`or(${a}, not(${a})) ≡ true`, or(a, not(a)) === true);
}

// === DOUBLE NEGATION ===
console.log('\nDouble Negation:');
for (const a of bools) {
  prove(`not(not(${a})) ≡ ${a}`, not(not(a)) === a);
}

// === COMMUTATIVITY ===
console.log('\nCommutativity:');
for (const a of bools) {
  for (const b of bools) {
    prove(`and(${a},${b}) ≡ and(${b},${a})`, and(a, b) === and(b, a));
    prove(`or(${a},${b}) ≡ or(${b},${a})`, or(a, b) === or(b, a));
  }
}

// === ASSOCIATIVITY ===
console.log('\nAssociativity:');
for (const a of bools) {
  for (const b of bools) {
    for (const c of bools) {
      prove(`and(${a}, and(${b},${c})) ≡ and(and(${a},${b}), ${c})`, and(a, and(b, c)) === and(and(a, b), c));
      prove(`or(${a}, or(${b},${c})) ≡ or(or(${a},${b}), ${c})`, or(a, or(b, c)) === or(or(a, b), c));
    }
  }
}

// === DISTRIBUTIVITY ===
console.log('\nDistributivity:');
for (const a of bools) {
  for (const b of bools) {
    for (const c of bools) {
      prove(`and(${a}, or(${b},${c})) ≡ or(and(${a},${b}), and(${a},${c}))`,
        and(a, or(b, c)) === or(and(a, b), and(a, c)));
      prove(`or(${a}, and(${b},${c})) ≡ and(or(${a},${b}), or(${a},${c}))`,
        or(a, and(b, c)) === and(or(a, b), or(a, c)));
    }
  }
}

// === DE MORGAN'S LAWS ===
console.log('\nDe Morgan\'s Laws:');
for (const a of bools) {
  for (const b of bools) {
    prove(`not(and(${a},${b})) ≡ or(not(${a}), not(${b}))`,
      not(and(a, b)) === or(not(a), not(b)));
    prove(`not(or(${a},${b})) ≡ and(not(${a}), not(${b}))`,
      not(or(a, b)) === and(not(a), not(b)));
  }
}

// === ABSORPTION ===
console.log('\nAbsorption:');
for (const a of bools) {
  for (const b of bools) {
    prove(`and(${a}, or(${a},${b})) ≡ ${a}`, and(a, or(a, b)) === a);
    prove(`or(${a}, and(${a},${b})) ≡ ${a}`, or(a, and(a, b)) === a);
  }
}

console.log(`\n📊 PROOF RESULTS: ${passed} passed, ${failed} failed out of ${passed + failed}`);
console.log(failed === 0 ? '✅ ALL BOOLEAN ALGEBRA LAWS HOLD' : '❌ SOME LAWS VIOLATED');

if (failed > 0) process.exit(1);
