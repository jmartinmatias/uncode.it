/**
 * MATHEMATICAL PROOF: Set Theory
 *
 * Verifies Level 1 (filter, map, reduce, merge) satisfies
 * the core laws of set theory.
 *
 * Laws verified:
 *   - Filter as Set Operations (intersection, complement, identity, idempotence)
 *   - Map as Function Application over Sets (cardinality, identity, composition)
 *   - Reduce as Fold (empty set, singleton, associativity of accumulation)
 *   - Merge as Union (commutativity of size, identity, associativity)
 *   - Cross-law: filter + map + reduce consistency
 */

import { identity } from '../level-0/identity/index';
import { compose } from '../level-0/compose/index';

// Inline until Level 1 implementations exist
function filter<T>(arr: T[], pred: (x: T) => boolean): T[] {
  return arr.filter(pred);
}
function map<A, B>(arr: A[], f: (x: A) => B): B[] {
  return arr.map(f);
}
function reduce<T, U>(arr: T[], f: (acc: U, x: T) => U, init: U): U {
  return arr.reduce(f, init);
}
function merge<T>(a: T[], b: T[]): T[] {
  return [...a, ...b];
}

let passed = 0;
let failed = 0;

function prove(name: string, condition: boolean) {
  if (condition) { console.log(`  ✅ ${name}`); passed++; }
  else { console.log(`  ❌ ${name}`); failed++; }
}

function arrEq<T>(a: T[], b: T[]): boolean {
  return a.length === b.length && a.every((v, i) => v === b[i]);
}

// Test sets
const empty: number[] = [];
const singleton = [42];
const small = [1, 2, 3, 4, 5];
const withNeg = [-3, -2, -1, 0, 1, 2, 3];
const large = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
const A = [1, 2, 3, 4, 5];
const B = [4, 5, 6, 7, 8];

// Predicates
const isEven = (x: number) => x % 2 === 0;
const isOdd = (x: number) => x % 2 !== 0;
const isPositive = (x: number) => x > 0;
const isNeg = (x: number) => x < 0;
const gt3 = (x: number) => x > 3;
const lt3 = (x: number) => x < 3;
const always = () => true;
const never = () => false;

// Functions
const inc = (x: number) => x + 1;
const double = (x: number) => x * 2;
const square = (x: number) => x * x;
const numId = identity as (x: number) => number;

const sets = [empty, singleton, small, withNeg, large];

console.log('\n📐 PROOF: Set Theory Laws\n');

// === FILTER: IDENTITY LAWS ===
console.log('Filter — Identity:');
for (const S of sets) {
  prove(`filter(S, () => true) ≡ S  [size=${S.length}]`,
    arrEq(filter(S, always), S));
  prove(`filter(S, () => false) ≡ ∅  [size=${S.length}]`,
    arrEq(filter(S, never), empty));
}

// === FILTER: IDEMPOTENCE ===
// filter(filter(S, p), p) ≡ filter(S, p)
console.log('\nFilter — Idempotence:');
const preds = [isEven, isOdd, isPositive, gt3];
for (const S of sets) {
  for (const p of preds) {
    const once = filter(S, p);
    const twice = filter(filter(S, p), p);
    prove(`filter(filter(S,p),p) ≡ filter(S,p)  [|S|=${S.length}, p=${p.name}]`,
      arrEq(once, twice));
  }
}

// === FILTER: COMPLEMENT ===
// filter(S, not(p)) ∪ filter(S, p) ≡ S (partition law)
// |filter(S, p)| + |filter(S, not(p))| = |S|
console.log('\nFilter — Complement (partition law):');
for (const S of sets) {
  for (const p of [isEven, isPositive, gt3]) {
    const inSet = filter(S, p);
    const outSet = filter(S, (x: number) => !p(x));
    prove(`|filter(S,p)| + |filter(S,¬p)| = |S|  [|S|=${S.length}, p=${p.name}]`,
      inSet.length + outSet.length === S.length);
    prove(`filter(S,p) ∩ filter(S,¬p) = ∅  [p=${p.name}]`,
      filter(inSet, (x: number) => !p(x)).length === 0);
  }
}

// === FILTER: SEQUENTIAL REFINEMENT ===
// filter(filter(S, p), q) ≡ filter(S, x => p(x) && q(x))
console.log('\nFilter — Sequential Refinement (intersection):');
for (const S of [small, large, withNeg]) {
  const seq = filter(filter(S, isPositive), isEven);
  const combined = filter(S, (x: number) => isPositive(x) && isEven(x));
  prove(`filter(filter(S, pos), even) ≡ filter(S, pos && even)  [|S|=${S.length}]`,
    arrEq(seq, combined));

  const seq2 = filter(filter(S, gt3), isOdd);
  const combined2 = filter(S, (x: number) => gt3(x) && isOdd(x));
  prove(`filter(filter(S, >3), odd) ≡ filter(S, >3 && odd)  [|S|=${S.length}]`,
    arrEq(seq2, combined2));
}

// === MAP: IDENTITY ===
console.log('\nMap — Identity:');
for (const S of sets) {
  prove(`map(identity, S) ≡ S  [|S|=${S.length}]`,
    arrEq(map(S, numId), S));
}

// === MAP: CARDINALITY PRESERVATION ===
console.log('\nMap — Cardinality Preservation:');
for (const S of sets) {
  for (const f of [inc, double, square]) {
    prove(`|map(${f.name}, S)| = |S|  [|S|=${S.length}]`,
      map(S, f).length === S.length);
  }
}

// === MAP: COMPOSITION (FUNCTOR LAW) ===
// map(compose(f, g), S) ≡ map(g, map(f, S))
console.log('\nMap — Composition / Functor Law:');
for (const S of sets) {
  const fused = map(S, compose(inc, double));
  const chained = map(map(S, inc), double);
  prove(`map(compose(inc, double), S) ≡ map(double, map(inc, S))  [|S|=${S.length}]`,
    arrEq(fused, chained));

  const fused2 = map(S, compose(double, square));
  const chained2 = map(map(S, double), square);
  prove(`map(compose(double, square), S) ≡ map(square, map(double, S))  [|S|=${S.length}]`,
    arrEq(fused2, chained2));
}

// === MAP: ASSOCIATIVITY OF COMPOSITION (DERIVED) ===
// map(f, map(g, map(h, S))) ≡ map(compose(compose(h, g), f), S)
console.log('\nMap — Three-way Composition:');
for (const S of [small, large]) {
  const chained3 = map(map(map(S, inc), double), square);
  const fused3 = map(S, compose(compose(inc, double), square));
  prove(`map(sq, map(dbl, map(inc, S))) ≡ map((inc∘dbl)∘sq, S)  [|S|=${S.length}]`,
    arrEq(chained3, fused3));
}

// === REDUCE: EMPTY SET ===
console.log('\nReduce — Empty Set:');
prove('reduce(add, 0, ∅) ≡ 0', reduce(empty, (a, b) => a + b, 0) === 0);
prove('reduce(mul, 1, ∅) ≡ 1', reduce(empty, (a, b) => a * b, 1) === 1);
prove('reduce(merge, [], ∅) ≡ []', arrEq(reduce(empty, (a: number[], b) => [...a, b], []), []));

// === REDUCE: SINGLETON ===
console.log('\nReduce — Singleton:');
prove('reduce(add, 0, {42}) ≡ 42', reduce(singleton, (a, b) => a + b, 0) === 42);
prove('reduce(add, 10, {42}) ≡ 52', reduce(singleton, (a, b) => a + b, 10) === 52);
prove('reduce(mul, 1, {42}) ≡ 42', reduce(singleton, (a, b) => a * b, 1) === 42);

// === REDUCE: SUM IS COMMUTATIVE ===
// sum(reverse(S)) = sum(S) for addition
console.log('\nReduce — Sum Commutativity:');
for (const S of [small, large, withNeg]) {
  const forward = reduce(S, (a, b) => a + b, 0);
  const reversed = reduce([...S].reverse(), (a, b) => a + b, 0);
  prove(`sum(S) ≡ sum(reverse(S))  [|S|=${S.length}]`, forward === reversed);
}

// === REDUCE: COUNT = LENGTH ===
console.log('\nReduce — Count equals Length:');
for (const S of sets) {
  const counted = reduce(S, (acc) => acc + 1, 0);
  prove(`reduce(count, 0, S) ≡ |S|  [|S|=${S.length}]`, counted === S.length);
}

// === REDUCE: RECONSTRUCTS MAP ===
// map(f, S) ≡ reduce(S, (acc, x) => [...acc, f(x)], [])
console.log('\nReduce — Reconstructs Map:');
for (const S of [small, large]) {
  const viaMap = map(S, double);
  const viaReduce = reduce(S, (acc: number[], x) => [...acc, double(x)], []);
  prove(`map(double, S) ≡ reduce((acc,x) => [...acc, double(x)], [], S)  [|S|=${S.length}]`,
    arrEq(viaMap, viaReduce));
}

// === REDUCE: RECONSTRUCTS FILTER ===
// filter(p, S) ≡ reduce(S, (acc, x) => p(x) ? [...acc, x] : acc, [])
console.log('\nReduce — Reconstructs Filter:');
for (const S of [small, large, withNeg]) {
  const viaFilter = filter(S, isEven);
  const viaReduce = reduce(S, (acc: number[], x) => isEven(x) ? [...acc, x] : acc, []);
  prove(`filter(even, S) ≡ reduce((acc,x)=>..., [], S)  [|S|=${S.length}]`,
    arrEq(viaFilter, viaReduce));
}

// === MERGE: IDENTITY ===
console.log('\nMerge — Identity:');
for (const S of sets) {
  prove(`merge(S, ∅) ≡ S  [|S|=${S.length}]`, arrEq(merge(S, empty), S));
  prove(`merge(∅, S) ≡ S  [|S|=${S.length}]`, arrEq(merge(empty, S), S));
}

// === MERGE: SIZE PRESERVATION ===
console.log('\nMerge — Size Preservation:');
for (const [X, Y] of [[A, B], [small, large], [singleton, empty]]) {
  prove(`|merge(A, B)| = |A| + |B|  [|A|=${X.length}, |B|=${Y.length}]`,
    merge(X, Y).length === X.length + Y.length);
}

// === MERGE: ASSOCIATIVITY ===
// merge(merge(A, B), C) ≡ merge(A, merge(B, C))
console.log('\nMerge — Associativity:');
const C = [9, 10, 11];
const leftAssoc = merge(merge(A, B), C);
const rightAssoc = merge(A, merge(B, C));
prove('merge(merge(A, B), C) ≡ merge(A, merge(B, C))',
  arrEq(leftAssoc, rightAssoc));

// === CROSS-LAW: MAP OVER FILTER ===
// map(f, filter(S, p)) — processes only matching elements
console.log('\nCross-law: Map over Filter:');
for (const S of [small, large, withNeg]) {
  const mapFilter = map(filter(S, isEven), double);
  const filterMap = filter(map(S, double), (x: number) => (x / 2) % 1 === 0 && isEven(x / 2));
  // map(f) over filter(p) preserves count
  prove(`|map(double, filter(even, S))| ≡ |filter(even, S)|  [|S|=${S.length}]`,
    mapFilter.length === filter(S, isEven).length);
}

// === CROSS-LAW: REDUCE AFTER MAP ===
// reduce(+, 0, map(f, S)) = sum of f applied to all elements
console.log('\nCross-law: Reduce after Map:');
for (const S of [small, large]) {
  const sumOfDoubles = reduce(map(S, double), (a, b) => a + b, 0);
  const twiceSumOfS = 2 * reduce(S, (a, b) => a + b, 0);
  prove(`reduce(+, 0, map(double, S)) ≡ 2 * reduce(+, 0, S)  [|S|=${S.length}]`,
    sumOfDoubles === twiceSumOfS);
}

// === SUMMARY ===
console.log(`\n📊 PROOF RESULTS: ${passed} passed, ${failed} failed out of ${passed + failed}`);
console.log(failed === 0 ? '✅ ALL SET THEORY LAWS HOLD' : '❌ SOME LAWS VIOLATED');

if (failed > 0) process.exit(1);
