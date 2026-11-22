/**
 * gate — Holdout Scenario Tests
 */
import { request, approve, deny, done, status, audit, Rules } from './index';
import { add, make } from '../../level-2/record/index';
import { append, head, Chain } from '../../level-1/chain/index';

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
const why = (fn: () => unknown): string => { try { fn(); return 'accepted'; } catch (e) { return (e as Error).message; } };
const is = (a: { ok: boolean; at: number; reason: string }, at: number, reason: string): boolean => a.ok === (at === -1) && a.at === at && a.reason === reason;

const RULES: Rules = {
  'refunds-over-50': { approval: true, approvers: ['person:ana', 'person:ben'] },
  'refunds-under-50': { approval: false },
  'delete-account': { approval: true, approvers: [] },
};
const BOT = 'agent:support-1', T = '2026-11-22T10:06:00Z', T2 = '2026-11-22T10:02:00Z';
const A1 = request(RULES, [], BOT, 'refund order 1042', 'refunds-under-50', '2026-11-22T10:00:00Z', { amount: 12.5 });
const SMALL = head(A1);
const A2 = done(RULES, A1, SMALL, '2026-11-22T10:00:01Z');
const A3 = request(RULES, A2, BOT, 'refund order 1043', 'refunds-over-50', '2026-11-22T10:01:00Z', { amount: 80 });
const BIG = head(A3);
const A4 = approve(RULES, A3, 'person:ana', BIG, '2026-11-22T10:05:00Z');
const A5 = done(RULES, A4, BIG, '2026-11-22T10:05:01Z');
const slip = (log: Chain, who: string, what: string, when: string, detail: unknown, rule = 'refunds-over-50'): Chain => add(log, make(who, what, rule, when, detail));

test('shared vector: the head after five steps', () => head(A5) === '4e139733498607a455f33d558511f1a1ba323b8a644c81357a4c01a017d3864f');
test('shared vector: the id of the large request', () => BIG === '38e7b62611f954362340a647867974ff795a649109b0a707194483be7ac10898');
test('the whole log passes the audit', () => is(audit(RULES, A5), -1, '') && audit(RULES, []).ok);
test('a rule without approval is allowed at once', () => status(RULES, A1, SMALL) === 'allowed' && status(RULES, A2, SMALL) === 'done');
test('a rule with approval waits, then is allowed, then done', () => [A3, A4, A5].map((l) => status(RULES, l, BIG)).join() === 'waiting,allowed,done');
test('waiting means it cannot run', () => why(() => done(RULES, A3, BIG, T2)) === 'gate: not allowed');
test('nobody approves their own request', () => why(() => approve(RULES, A3, BOT, BIG, T2)) === 'gate: self approval');
test('only a listed approver counts', () => why(() => approve(RULES, A3, 'person:eve', BIG, T2)) === 'gate: not an approver');
test('an empty approver list means anyone else', () => {
  const l = request(RULES, [], BOT, 'delete account 7', 'delete-account', '2026-11-22T10:00:00Z');
  return status(RULES, approve(RULES, l, 'person:eve', head(l), '2026-11-22T10:00:05Z'), head(l)) === 'allowed' &&
    why(() => approve(RULES, l, BOT, head(l), '2026-11-22T10:00:05Z')) === 'gate: self approval';
});
test('a denial is final', () => {
  const l = deny(RULES, A3, 'person:ben', BIG, T2);
  return status(RULES, l, BIG) === 'denied' && why(() => done(RULES, l, BIG, T)) === 'gate: not allowed' &&
    why(() => approve(RULES, l, 'person:ana', BIG, T)) === 'gate: already decided';
});
test('an action runs once and is approved once', () => why(() => done(RULES, A5, BIG, T)) === 'gate: not allowed' &&
  why(() => done(RULES, A2, SMALL, T)) === 'gate: not allowed' && why(() => approve(RULES, A4, 'person:ben', BIG, T)) === 'gate: already decided');
test('an unknown rule or request is refused', () => why(() => request(RULES, [], BOT, 'x', 'made-up-rule', '2026-11-22T10:00:00Z')) === 'gate: unknown rule' &&
  why(() => request(RULES, [], BOT, 'x', 'toString', '2026-11-22T10:00:00Z')) === 'gate: unknown rule' &&
  why(() => approve(RULES, A3, 'person:ana', SMALL + 'x', T2)) === 'gate: no such request' && status(RULES, A3, 'nope') === 'unknown');
test('approving what needs no approval is refused', () => why(() => approve(RULES, A1, 'person:ana', SMALL, '2026-11-22T10:00:01Z')) === 'gate: no approval needed');
test('audit: a done slipped in past the gate is found', () => is(audit(RULES, slip(A3, BOT, 'done', T2, { kind: 'done', ref: BIG })), 3, 'not allowed'));
test('audit: a self approval slipped in is found', () => is(audit(RULES, slip(A3, BOT, 'approve', T2, { kind: 'approval', ref: BIG })), 3, 'self approval'));
test('audit: someone else finishing the action is found', () => is(audit(RULES, slip(A4, 'person:eve', 'done', T, { kind: 'done', ref: BIG })), 4, 'wrong actor'));
test('audit: a plain record is not a gate record', () => is(audit(RULES, slip(A5, BOT, 'note', T, null, 'none')), 5, 'not a gate record'));
test('audit: a reference that is not text finds no request', () => is(audit(RULES, slip(A5, BOT, 'done', T, { kind: 'done', ref: 7 })), 5, 'no such request'));
test('audit: an edited approver is a broken link', () =>
  is(audit(RULES, A5.map((l, i) => (i === 3 ? { ...l, entry: { ...(l.entry as object), who: 'person:ben' } } : l))), 3, 'broken link'));
test('audit: stricter rules show what would not pass today', () =>
  is(audit({ ...RULES, 'refunds-over-50': { approval: true, approvers: ['person:ben'] } }, A5), 3, 'not an approver'));
test('the gate will not build on a bad log', () => {
  const bad = append(A5, 'free text');
  return why(() => request(RULES, bad, BOT, 'x', 'refunds-under-50', '2026-11-22T10:07:00Z')) === 'gate: the log does not check out' &&
    why(() => status(RULES, bad, BIG)) === 'gate: the log does not check out';
});
test('the gate does not change the log it was given', () => {
  const before = head(A3); approve(RULES, A3, 'person:ana', BIG, '2026-11-22T10:05:00Z');
  return A3.length === 3 && head(A3) === before && status(RULES, A3, BIG) === 'waiting';
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
