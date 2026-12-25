/**
 * record — Holdout Scenario Tests
 */
import { make, add, check, by, receipt, isWhen, isRecord, MAX_DETAIL_DEPTH } from './index';
import { append, build, entries, head, GENESIS, Chain } from '../../level-1/chain/index';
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
    // (6 Dec 2026: the receipt of such a log now also says how many of its entries are records)
    same(receipt(log), { count: 4, records: 2, head: head(log), from: T0, to: '2026-11-22T10:05:00Z' }) &&
    refused(() => add(log, make('a', 'x', 'r', T0)), 'time goes backwards') && lone.from === null && lone.to === null;
});

// 6 Dec 2026: a receipt gave no sign that the log held entries that are not records. It now has `records`
// for such a log; a log of records only has no such field, so the shared vector stands.
test('the receipt counts the records only when some entries are not records', () =>
  !('records' in receipt(DEMO)) && !('records' in receipt([])) && receipt(append(DEMO, 'free text')).records === 3 &&
  same(receipt(append([], 'free text')), { count: 1, records: 0, head: head(append([], 'free text')), from: null, to: null }));
test('the last record is found behind entries that are not records', () => {
  const log = append(append(append(DEMO, 'free text'), { who: 'a' }), null);
  return refused(() => add(log, make('a', 'x', 'r', T0)), 'time goes backwards') && add(log, make('a', 'x', 'r', T5)).length === 7 &&
    add(append([], 'free text'), make('a', 'x', 'r', T0)).length === 2;
});
// 6 Dec 2026: since 29 Nov every add put the whole log through isRecord to find the time of the last
// record, so 8000 adds took 14 seconds. The chain itself copies the log on every append, so the measure is
// a ratio against the chain: 20,000 adds may take no more than 3 times as long as 20,000 plain appends of
// the same records (before: more than 20 times).
test('building a long log does not take quadratic time', () => {
  const rec = make('a', 'x', 'r', T0);
  const clock = (step: (log: Chain) => Chain): number => {
    let log: Chain = []; const t0 = performance.now();
    for (let i = 0; i < 20000; i++) log = step(log);
    return log.length === 20000 ? performance.now() - t0 : Infinity;
  };
  const plain = Math.min(clock((log) => append(log, { ...rec })), clock((log) => append(log, { ...rec })));
  return clock((log) => add(log, rec)) < 3 * plain;
});
// 6 Dec 2026: hash reads every lone surrogate as U+FFFD, so 'pay \ud800' and 'pay \udc00' sealed alike and
// one could replace the other in a log without check noticing.
const LONE = '\ud800';
test('text that is not valid Unicode is refused', () =>
  ([['a' + LONE, 'x', 'r', T0], ['a', 'pay ' + LONE, 'r', T0], ['a', 'x', '\udfff', T0], ['a', 'x', 'r', T0, 'note ' + LONE],
    ['a', 'x', 'r', T0, { k: ['deep', { n: LONE }] }], ['a', 'x', 'r', T0, { ['key' + LONE]: 1 }], ['a', 'x', 'r', T0, '\udc00\ud800']] as unknown[][])
    .every((a) => refused(() => (make as (...x: unknown[]) => unknown)(...a), 'not valid Unicode')));
test('a value with text that is not valid Unicode is not a record', () => {
  const bad = { ...R1, what: 'pay ' + LONE }, deep = { ...R1, detail: { amount: 12.5, note: [LONE] } };
  return !isRecord(bad) && !isRecord(deep) && isRecord({ ...R1, what: 'pay \u{1F600} \ufffd' }) &&
    [bad, deep].every((x) => refused(() => add(DEMO, x), 'not a record') && same(check(append(DEMO, x)), { ok: false, at: 3, reason: 'not a record' })) &&
    receipt(append(DEMO, bad)).records === 3;
});

// 7 Dec 2026: how deep the detail may be. Python stopped with a bare RecursionError on valid detail
// about 490 levels deep, and Go took text that is not valid when it lay more than 1000 levels down.
const nested = (depth: number, leaf: unknown = 'a', obj = false): unknown => {
  let v = leaf;
  for (let i = 0; i < depth; i++) v = obj ? { k: v } : [v];
  return v;
};
test('detail up to the limit is recorded and checks out; the shared vector', () =>
  MAX_DETAIL_DEPTH === 198 && [false, true].every((obj) => [MAX_DETAIL_DEPTH - 1, MAX_DETAIL_DEPTH].every((depth) => {
    const rec = make('a', 'x', 'r', T5, nested(depth, 'a', obj));
    const log = add(DEMO, rec);
    return isRecord(rec) && check(log).ok && by(log, 'detail', nested(depth, 'a', obj)).length === 1 &&
      refused(() => make('a', 'x', 'r', T5, nested(depth, LONE, obj)), 'not valid Unicode') &&
      !isRecord({ ...rec, detail: nested(depth, LONE, obj) });
  })) && head(add([], make('a', 'x', 'r', T0, nested(MAX_DETAIL_DEPTH)))) === 'ec4769db9ef80c12d7b6f5a9cc9c9b8fe2db5c0dcf5e1a8eb683cf2cf58532d7');
test('detail deeper than the limit is refused', () =>
  [199, 200, 201, 480, 600, 1001, 100_000].every((depth) => [false, true].every((obj) => (['a', LONE, 1] as unknown[]).every((leaf) => {
    const x = { who: 'a', what: 'x', rule: 'r', when: T5, detail: nested(depth, leaf, obj) };
    const log = [...DEMO, { entry: x, prev: head(DEMO), seal: '0'.repeat(64) }] as Chain;
    return refused(() => make('a', 'x', 'r', T5, x.detail), 'record: detail nested deeper than 198 lists and objects') &&
      !isRecord(x) && refused(() => add(DEMO, x), 'not a record') && !check(log).ok && check(log).at === 3 &&
      receipt(log).records === 3 && by(log, 'who', 'a').length === 0;
  }))));
test('detail that holds itself is refused', () => {
  const loop: unknown[] = ['a'];
  loop.push(loop);
  return refused(() => make('a', 'x', 'r', T5, loop), 'nested deeper than 198') &&
    !isRecord({ who: 'a', what: 'x', rule: 'r', when: T5, detail: loop });
});

// 25 Dec 2026
test('records the caller has checked are not checked again', () => {
  const say = (log: Chain, known?: number) => JSON.stringify(check(log, known));
  const early = append(DEMO, { ...(entries(DEMO)[0] as object) });
  return [0, 1, 2, 3].every((known) => say(DEMO, known) === say(DEMO) && [0, 1, 2].every((at) => {
    const worse = build(entries(DEMO).map((e, i) => (i === at ? { ...(e as object), more: 1 } : e))), found = check(worse, known);
    return at >= known ? !found.ok && found.at === at && found.reason === 'not a record' : found.ok;
  })) && say(early, 3) === say(early) && check(early).reason === 'time goes backwards'; // the time goes on from them
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
