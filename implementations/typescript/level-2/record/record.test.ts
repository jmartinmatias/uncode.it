/**
 * record — Holdout Scenario Tests
 */
import { make, add, check, by, receipt, isWhen, isRecord } from './index';
import { append, head, GENESIS, Chain } from '../../level-1/chain/index';
import { hash } from '../../level-0/hash/index';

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
const refused = (fn: () => unknown, msg = ''): boolean => { try { fn(); return false; } catch (e) { return (e as Error).message.includes(msg); } };
const same = (a: unknown, b: unknown): boolean => hash(a) === hash(b);

const T0 = '2026-11-22T10:00:00Z', T5 = '2026-11-22T10:05:00Z';
const R1 = make('agent:support-1', 'refund order 1042', 'refunds-under-50', T0, { amount: 12.5 });
const R2 = make('person:ana', 'approve refund 1042', 'four-eyes', T5);
const R3 = make('agent:support-1', 'send refund 1042', 'approved-refunds', T5, { amount: 12.5 });
const DEMO = add(add(add([], R1), R2), R3);

test('shared vector: the hash of one record', () => hash(R1) === '4f8a66b2be788b97984439f4e17f0005c296cd207e19fb93e353914d2edd5193');
test('shared vector: the head of the three-record log', () => head(DEMO) === '8daa09edd8120bdd7e668ad95b054e7928b0d8521c0f8d278567f5326a346d34');
test('shared vector: the hash of its receipt', () => hash(receipt(DEMO)) === '5af59cef1042e9a9382a9fcf4e1b54a25d1eca12a17c182f3c776c80a8d96a49');
test('the log checks out', () => same(check(DEMO), { ok: true, at: -1, reason: '' }) && check([]).ok);
test('the receipt sums it up', () => same(receipt(DEMO), { count: 3, head: head(DEMO), from: T0, to: T5 }) &&
  same(receipt([]), { count: 0, head: GENESIS, from: null, to: null }));
test('bad records are refused', () =>
  ([['', 'x', 'r', T0], ['a', '', 'r', T0], ['a', 'x', 7, T0], ['a', 'x', 'r', '22/11/2026'], ['a', 'x', 'r', '2026-11-22 10:00:00'],
    ['a', 'x', 'r', '2026-11-22T10:00:00+01:00'], ['a', 'x', 'r', '２０２６-11-22T10:00:00Z'], ['a', 'x', 'r', 0], [null, 'x', 'r', T0]] as unknown[][])
    .every((a) => refused(() => (make as (...x: unknown[]) => unknown)(...a))));
test('a time in another shape is not a time', () => !isWhen('2026-11-22T10:00:00Z\n') && !isWhen('2026-11-22T10:00:0aZ') && isWhen(T0));
test('time cannot go backwards', () => refused(() => add(DEMO, make('a', 'x', 'r', '2026-11-22T09:59:59Z')), 'time goes backwards'));
test('the same second is allowed', () => check(add(DEMO, make('a', 'x', 'r', T5))).ok);
test('what is not a record is refused', () =>
  [{ who: 'a' }, 'note', null, 1, [], { ...R1, extra: 1 }, { ...R1, who: '' }].every((x) => refused(() => add(DEMO, x), 'not a record')) && !isRecord([]));
test('add does not change the log or the record it was given', () => {
  const before = head(DEMO); const mine = { ...make('a', 'x', 'r', T5) } as { who: string };
  const longer = add(DEMO, mine); mine.who = 'someone else';
  return DEMO.length === 3 && head(DEMO) === before && (longer[3].entry as { who: string }).who === 'a' && check(longer).ok;
});
test('an edited record is found', () => {
  const forged: Chain = DEMO.map((l, i) => (i === 1 ? { ...l, entry: { ...(l.entry as object), who: 'person:eve' } } : l));
  return same(check(forged), { ok: false, at: 1, reason: 'broken link' });
});
test('free text slipped in through the chain is found', () => same(check(append(DEMO, 'free text')), { ok: false, at: 3, reason: 'not a record' }));
test('a late record slipped in through the chain is found', () =>
  same(check(append(DEMO, make('a', 'x', 'r', '2026-11-22T09:00:00Z'))), { ok: false, at: 3, reason: 'time goes backwards' }));
test('who did what', () => by(DEMO, 'who', 'agent:support-1').length === 2 && same(by(DEMO, 'rule', 'four-eyes'), [R2]) &&
  by(DEMO, 'who', 'nobody').length === 0 && by(DEMO, 'detail', { amount: 12.5 }).length === 2);
test('a detail that cannot be hashed is refused', () => refused(() => add([], make('a', 'x', 'r', T0, () => 1))));

test('a log with entries that are not records uses its records only', () => {
  // found by scripts/record_diff.py (29 Nov 2026): TypeScript read a time out of whatever was there,
  // Python crashed on such a log, Go and Rust took the first or last entry only
  const junk = { who: 'agent:support-1' };
  const log = append(append(append(append([], junk), R1), R2), 'free text');
  const lone = receipt(append([], junk));
  return same(by(log, 'who', 'agent:support-1'), [R1]) &&
    same(receipt(log), { count: 4, head: head(log), from: T0, to: '2026-11-22T10:05:00Z' }) &&
    refused(() => add(log, make('a', 'x', 'r', T0)), 'time goes backwards') && lone.from === null && lone.to === null;
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
