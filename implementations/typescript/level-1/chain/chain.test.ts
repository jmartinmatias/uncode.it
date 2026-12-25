/**
 * chain — Holdout Scenario Tests
 */
import { GENESIS, empty, append, build, head, entries, firstBroken, verify, sealOf, Chain } from './index';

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
    console.log(`❌ ${name} — ${(e as Error).message}`);
    failed++;
  }
}

const LISTS: unknown[][] = [[], [1], [3, 1, 2], [NaN, 1.0], [[1, 2], []], ['a', '\u{1F600}'], [0, -0],
  [{ who: 'agent', did: 'refund' }, null, true]];
const tamper = (c: Chain, i: number, entry: unknown): Chain => c.map((l, k) => (k === i ? { ...l, entry } : l));

test('the empty chain verifies and its head is genesis', () => verify(empty()) && head(empty()) === GENESIS && GENESIS.length === 64);
test('shared vector: one entry', () => head(build(['a'])) === '3352a73659d1372837b988390ded252fb31954a696aba8c549089d9886c49300');
test('shared vector: three entries', () => head(build([1, 'a', null])) === '483eb17c65f7d8c4f77c73c1cc9cde32b670a0cb49be980182b8ad8922c8fdc2');
test('shared vector: a decision record', () =>
  head(build([{ who: 'agent', did: 'refund', amount: 12.5 }, { who: 'ana', did: 'approve' }])) === 'dce5a30d7df8649e2012f0c7fe5d6d6e392980bf80caecde2dee9ca26b19d599');
test('built chains verify and their entries come back', () =>
  LISTS.every((xs) => { const c = build(xs); return verify(c) && entries(c).length === xs.length && head(build(entries(c))) === head(c); }));
test('append does not change the chain it was given', () => {
  const a = build([1, 2]); const b = append(a, 3);
  return a.length === 2 && b.length === 3 && JSON.stringify(entries(b)) === '[1,2,3]' && verify(a) && verify(b);
});
test('tampering is detected, and where', () =>
  LISTS.every((xs) => { const c = build(xs); return c.every((_, i) => firstBroken(tamper(c, i, 'changed')) === i); }));
test('the same content written differently is not tampering', () => {
  const c = build([1, { a: 1, b: 2 }]);
  return verify(tamper(tamper(c, 0, 1.0), 1, { b: 2, a: 1 }));
});
test('removed or swapped links are detected', () => {
  const c = build(['a', 'b', 'c']);
  return firstBroken([c[0], c[2]]) === 1 && firstBroken([c[1], c[0], c[2]]) === 0 && !verify(c.slice(1));
});
test('a cut tail verifies: only the head, kept elsewhere, shows it', () => {
  const c = build(['a', 'b', 'c']);
  return verify(c.slice(0, 2)) && head(c.slice(0, 2)) !== head(c);
});
test('a forged seal is detected at the next link', () => {
  const c = build(['a', 'b']);
  return firstBroken([{ entry: 'A', prev: GENESIS, seal: sealOf(GENESIS, 'A') }, c[1]]) === 1;
});
test('malformed links do not verify', () =>
  !verify([1]) && !verify([{ entry: 1 }]) && !verify([{ entry: 1, prev: GENESIS, seal: 5 }]) && !verify('x') && !verify([null]));
test('what is not a list does not verify, and nothing throws (row 661)', () =>
  [null, undefined, 5, true, 'x', { a: 1 }].every((v) => verify(v as any) === false && firstBroken(v as any) === 0));
test('order matters and heads differ', () =>
  new Set([['a', 'b'], ['b', 'a'], ['a'], ['a', 'b', 'b'], []].map((x) => head(build(x)))).size === 5);
test('a function cannot be logged', () => { try { append(empty(), (x: number) => x); return false; } catch { return true; } });

// 25 Dec 2026: the keeper works out the first record of a file itself, and it can be megabytes
test('links the caller has checked are not hashed again', () => {
  const c = build(['a', 'b', 'c', 'd']);
  return [0, 1, 2, 3, 4].every((known) => firstBroken(c, known) === -1 && c.every((_, at) => firstBroken(tamper(c, at, 'x'), known) === (at >= known ? at : -1)))
    && firstBroken([c[0], c[1], c[3]], 2) === 2; // the link after them must still follow them
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
