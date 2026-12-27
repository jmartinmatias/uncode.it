/**
 * gate — Holdout Scenario Tests
 */
import { request, approve, deny, checked, start, done, fail, status, audit, approvals, requests, approvalMessage, checkMessage, requestMessage, ruleStamp, stampFor, carried, carryState, namesAll, Rules } from './index';
import { hash } from '../../level-0/hash/index';
import { publicKey, sign } from '../../level-1/signature/index';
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
// 25 Dec 2026: a signed approval sealed again as "deny" under another rule passed the audit.
test('audit: a record whose words say something else than its detail is not a gate record', () => {
  const yes = { kind: 'approval', ref: BIG };
  return audit(RULES, slip(A3, 'person:ana', 'approve', T2, yes)).ok && is(audit(RULES, slip(A3, 'person:ana', 'deny', T2, yes)), 3, 'not a gate record')
    && is(audit(RULES, slip(A3, 'person:ana', 'approve', T2, yes, 'refunds-under-50')), 3, 'not a gate record');
});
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

// ---- signed approvals. The key pair is the public test key of RFC 8032, test 1, not a secret.
const SK = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60', PK = 'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a';
const SIGNED: Rules = { 'wire-transfer': { approval: true, approvers: ['person:ana', 'person:ben'], keys: { 'person:ana': PK } } };
const W1 = request(SIGNED, [], 'agent:pay-1', 'wire 9000 to ACME', 'wire-transfer', '2026-11-22T10:00:00Z', { amount: 9000 });
const WIRE = head(W1), T5 = '2026-11-22T10:05:00Z';
const YES = sign(approvalMessage('approval', WIRE, 'person:ana', T5), SK), NO = sign(approvalMessage('denial', WIRE, 'person:ana', T5), SK);
const W2 = approve(SIGNED, W1, 'person:ana', WIRE, T5, YES);
const W3 = done(SIGNED, W2, WIRE, '2026-11-22T10:05:01Z');
test('signed: shared vectors', () => WIRE === '6f21277d2e49547860a93afb92c53e1643a8c980620893855db4f2e28381a059' && YES === 'a6836100ff1a95f867dda3c40023fb2415d1d7926c1201444394b23d51fe55b6a9259d6a77af7a227536110ff4243891089a3eeb1f60e0c0bf0647d5be2e130c' && NO === '5cc91a699c5a08cd6b4e1d65a367ad5034ac9e76915b1db6862eb975c2b605be895845344e368a006187f2a9273baf346126adaec893ee75bd77986c712c8807' && head(W3) === 'cc8baa5187f197c76e4027343830fb1250d3c7c5c203d9c7f24a539bc6dc7e38');
test('signed: the approval is accepted and the log passes the audit', () => status(SIGNED, W2, WIRE) === 'allowed' && audit(SIGNED, W3).ok);
test('signed: no signature, no approval', () => why(() => approve(SIGNED, W1, 'person:ana', WIRE, T5)) === 'gate: bad signature' &&
  why(() => approve(SIGNED, W1, 'person:ana', WIRE, T5, '')) === 'gate: bad signature');
test('signed: a signature for no is not a yes', () => why(() => approve(SIGNED, W1, 'person:ana', WIRE, T5, NO)) === 'gate: bad signature' &&
  status(SIGNED, deny(SIGNED, W1, 'person:ana', WIRE, T5, NO), WIRE) === 'denied');
test('signed: a signature does not move to another time, person or request', () => {
  const other = request(SIGNED, W3, 'agent:pay-1', 'wire 9000 to ACME', 'wire-transfer', '2026-11-22T11:00:00Z', { amount: 9000 });
  return why(() => approve(SIGNED, W1, 'person:ana', WIRE, '2026-11-22T10:05:01Z', YES)) === 'gate: bad signature' &&
    why(() => approve(SIGNED, W1, 'person:ben', WIRE, T5, YES)) === 'gate: no key for approver' &&
    why(() => approve(SIGNED, other, 'person:ana', head(other), '2026-11-22T11:05:00Z', YES)) === 'gate: bad signature';
});
test('signed: audit finds a swapped key and an unsigned approval slipped in', () =>
  is(audit({ 'wire-transfer': { approval: true, approvers: ['person:ana'], keys: { 'person:ana': '3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c' } } }, W3), 1, 'bad signature') &&
  is(audit(SIGNED, slip(W1, 'person:ana', 'approve', T5, { kind: 'approval', ref: WIRE }, 'wire-transfer')), 1, 'bad signature'));

// ---- acting on the world: start before, done or failed after
const FX: Rules = { 'send-email': { approval: false }, wire: { approval: true, approvers: ['person:ana'] } };
const E1 = request(FX, [], 'agent:mail-1', 'email customer 7', 'send-email', '2026-11-22T10:00:00Z', { to: 'c7' });
const MAIL = head(E1);
const E2 = start(FX, E1, MAIL, '2026-11-22T10:00:01Z');
const E3 = done(FX, E2, MAIL, '2026-11-22T10:00:02Z', [{ sent: true, id: 'm-1' }]);
const F3 = fail(FX, E2, MAIL, '2026-11-22T10:00:05Z', 'timed out: outcome unknown');
test('effects: shared vectors', () => MAIL === '84c77e46d73d3e4c19589d381b0cbff6ba90b90fb5185093cd8305841cbbd54b' && head(E3) === '4322ac71ed0cea19a113611a1c326d600fc8b9be3c2fc014e7a1a888c65f0bab' && head(F3) === '3c8716298cca775530210772a78ee1feb32c5a2416c9341c51afcb1349b8d4a7');
test('effects: started, then done or failed', () => [E1, E2, E3, F3].map((l) => status(FX, l, MAIL)).join() === 'allowed,started,done,failed' && audit(FX, E3).ok && audit(FX, F3).ok);
test('effects: an action starts at most once', () => [E2, E3, F3].every((l) => why(() => start(FX, l, MAIL, '2026-11-22T10:00:06Z')) === 'gate: not allowed'));
test('effects: a failure is final and needs a start', () => why(() => done(FX, F3, MAIL, '2026-11-22T10:00:06Z')) === 'gate: not allowed' &&
  why(() => fail(FX, F3, MAIL, '2026-11-22T10:00:06Z', 'again')) === 'gate: not started' && why(() => fail(FX, E1, MAIL, '2026-11-22T10:00:01Z', 'x')) === 'gate: not started');
test('effects: nothing starts while it waits for approval', () => {
  const w = request(FX, [], 'agent:pay-1', 'wire 1', 'wire', '2026-11-22T10:00:00Z');
  return why(() => start(FX, w, head(w), '2026-11-22T10:00:01Z')) === 'gate: not allowed' &&
    status(FX, start(FX, approve(FX, w, 'person:ana', head(w), '2026-11-22T10:00:01Z'), head(w), '2026-11-22T10:00:02Z'), head(w)) === 'started';
});
test('effects: audit finds a second start slipped in', () =>
  is(audit(FX, slip(E3, 'agent:mail-1', 'start', '2026-11-22T10:00:03Z', { kind: 'start', ref: MAIL }, 'send-email')), 3, 'not allowed'));

// ---- listing requests
const RQ: Rules = { 'wire-over-10000': { approval: true, approvers: ['person:ana', 'person:ben', 'person:cho'], needs: 2 }, lookups: { approval: false } };
const Q1 = request(RQ, [], 'agent:pay-1', 'wire 25000 to ACME', 'wire-over-10000', '2026-11-22T10:00:00Z', { amount: 25000 });
const Q2 = approve(RQ, Q1, 'person:ana', head(Q1), '2026-11-22T10:05:00Z');
const Q3 = request(RQ, Q2, 'agent:pay-1', 'look up INV-7', 'lookups', '2026-11-22T10:05:30Z', null);
const Q4 = start(RQ, Q3, head(Q3), '2026-11-22T10:05:31Z');
test('requests: shared vector for the list of requests', () => hash(requests(RQ, Q4)) === '44e88d951d3868d3d41518de23beecd8bc9e7e2cfb4212af62093ca5a1d50a75');
test('requests: each one with where it stands and who approved', () => requests(RQ, Q4).map((q) => q.status + ':' + q.approvals.join()).join('|') === 'waiting:person:ana|started:' &&
  requests(RQ, []).length === 0 && requests(RQ, Q4)[1].id === head(Q3));

// ---- checks: someone other than the requester runs the request's check, and signs what they saw
const CK: Rules = { 'close-checked': { approval: true, approvers: ['person:ana'], check: true, checkers: ['person:ana'], keys: { 'person:ana': PK } }, tidy: { approval: false, check: true } };
const C1 = request(CK, [], 'agent:wo-1', 'close: push the commits', 'close-checked', '2026-11-22T10:00:00Z', { check: 'git status' });
const CID = head(C1), SAW_BAD = { exit: 1, output: '13 lines' }, SAW_GOOD = { exit: 0, output: '0 lines' };
const SIG_FAIL = sign(checkMessage(CID, 'person:ana', '2026-11-22T10:01:00Z', false, SAW_BAD), SK);
const SIG_PASS = sign(checkMessage(CID, 'person:ana', '2026-11-22T10:02:00Z', true, SAW_GOOD), SK);
const SIG_YES = sign(approvalMessage('approval', CID, 'person:ana', '2026-11-22T10:03:00Z'), SK);
const C2 = checked(CK, C1, 'person:ana', CID, '2026-11-22T10:01:00Z', false, SAW_BAD, SIG_FAIL);
const C3 = checked(CK, C2, 'person:ana', CID, '2026-11-22T10:02:00Z', true, SAW_GOOD, SIG_PASS);
const C4 = approve(CK, C3, 'person:ana', CID, '2026-11-22T10:03:00Z', SIG_YES);
test('checks: shared vectors', () => CID === 'd11045c8647814bd45d5105b50b74296c55b07c7054bcf1e482ee291f30f502f' && SIG_FAIL === '25c4190e3b830e950495bf6be96f56c4149732467a6e69bf677f80e34f28792c5ddddafe85861a3d95a8c8568b08f939f5b2cd8cab0dac5336abae6b7799b40a' && SIG_PASS === '4179b49060deaa0378dc456e3ede13a1a0ccf975b1b53d784ed368473b1b623ff95de12839f3cf87df147ef10ac47cb7aba1b62ff0acb282fcdc551ff1599909' && head(C4) === '1a2eb407f6a26f55f2f070ae0dcc7ab0fdfc9fc98fc827176026360e2768bb5e');
test('checks: nothing, then failed, then passed, then approved', () => [C1, C2, C3].map((l) => String(requests(CK, l)[0].checked)).join() === 'null,false,true' &&
  status(CK, C3, CID) === 'waiting' && status(CK, C4, CID) === 'allowed' && audit(CK, C4).ok);
test('checks: no approval before a passing check', () => [C1, C2].every((l) => why(() => approve(CK, l, 'person:ana', CID, '2026-11-22T10:03:00Z', SIG_YES)) === 'gate: not checked'));
test('checks: who may check', () => why(() => checked(CK, C1, 'agent:wo-1', CID, '2026-11-22T10:01:00Z', true, SAW_GOOD)) === 'gate: self check' &&
  why(() => checked(CK, C1, 'person:eve', CID, '2026-11-22T10:01:00Z', true, SAW_GOOD)) === 'gate: not a checker' &&
  why(() => checked(CK, C1, 'person:ana', CID, '2026-11-22T10:02:00Z', true, SAW_GOOD)) === 'gate: bad signature');
test('checks: a signed check cannot be flipped, nor its evidence swapped', () =>
  why(() => checked(CK, C1, 'person:ana', CID, '2026-11-22T10:01:00Z', true, SAW_BAD, SIG_FAIL)) === 'gate: bad signature' &&
  why(() => checked(CK, C1, 'person:ana', CID, '2026-11-22T10:02:00Z', true, SAW_BAD, SIG_PASS)) === 'gate: bad signature');
test('checks: a check-only rule opens on the first pass by someone else', () => {
  const t1 = request(CK, [], 'agent:wo-1', 'tidy up', 'tidy', '2026-11-22T10:00:00Z'); const tid = head(t1);
  const t2 = checked(CK, t1, 'person:bob', tid, '2026-11-22T10:01:00Z', true);
  return status(CK, t1, tid) === 'waiting' && status(CK, t2, tid) === 'allowed' && head(t2) === 'd769d983dcc469bb08cf6561f9507b2ed901cac3fad8e6012b794d49be82f5cb' &&
    why(() => checked(CK, t2, 'person:bob', tid, '2026-11-22T10:02:00Z', false)) === 'gate: already decided';
});
test('checks: a rule without a check takes none', () => why(() => checked(FX, E1, 'person:ana', MAIL, '2026-11-22T10:00:01Z', true)) === 'gate: no check needed');
test('checks: audit finds an approval slipped in before the check passed', () =>
  is(audit(CK, slip(C2, 'person:ana', 'approve', '2026-11-22T10:03:00Z', { kind: 'approval', ref: CID, sig: SIG_YES }, 'close-checked')), 2, 'not checked'));

// ---- two approvers
const TWO: Rules = { 'wire-over-10000': { approval: true, approvers: ['person:ana', 'person:ben', 'person:cho'], needs: 2 } };
const X1 = request(TWO, [], 'agent:pay-1', 'wire 25000 to ACME', 'wire-over-10000', '2026-11-22T10:00:00Z', { amount: 25000 });
const TWO_ID = head(X1);
const X2 = approve(TWO, X1, 'person:ana', TWO_ID, '2026-11-22T10:05:00Z');
const X3 = approve(TWO, X2, 'person:ben', TWO_ID, '2026-11-22T10:06:00Z');
const X4 = done(TWO, X3, TWO_ID, '2026-11-22T10:06:01Z');
test('two approvers: shared vectors', () => TWO_ID === '364223e09513d6fdb68c5c23dfcff1db35308b5eac3960a3c9edad01985bac3d' && head(X4) === 'b1c5ea8b3ec321a90c946c468ff7d2197a20c053a6166fc86454b4f926b03f1a');
test('two approvers: one approval is not enough', () => status(TWO, X2, TWO_ID) === 'waiting' && approvals(TWO, X2, TWO_ID).join() === 'person:ana' &&
  why(() => done(TWO, X2, TWO_ID, '2026-11-22T10:06:00Z')) === 'gate: not allowed');
test('two approvers: the same person twice does not count', () => why(() => approve(TWO, X2, 'person:ana', TWO_ID, '2026-11-22T10:06:00Z')) === 'gate: already approved by this person');
test('two approvers: the second person opens the gate, a third is not needed', () => status(TWO, X3, TWO_ID) === 'allowed' && audit(TWO, X4).ok &&
  approvals(TWO, X3, TWO_ID).join() === 'person:ana,person:ben' && why(() => approve(TWO, X3, 'person:cho', TWO_ID, '2026-11-22T10:07:00Z')) === 'gate: already decided');
test('two approvers: one no outweighs one yes', () => {
  const l = deny(TWO, X2, 'person:cho', TWO_ID, '2026-11-22T10:06:00Z');
  return status(TWO, l, TWO_ID) === 'denied' && why(() => approve(TWO, l, 'person:ben', TWO_ID, '2026-11-22T10:07:00Z')) === 'gate: already decided';
});
test('two approvers: a rule that cannot be met is refused at the request', () =>
  why(() => request({ x: { approval: true, approvers: ['person:ana', 'agent:pay-1'], needs: 2 } }, [], 'agent:pay-1', 'w', 'x', '2026-11-22T10:00:00Z')) === 'gate: rule asks for more approvers than it lists');
test('two approvers: audit against a rule that wants three', () =>
  is(audit({ 'wire-over-10000': { approval: true, approvers: ['person:ana', 'person:ben', 'person:cho'], needs: 3 } }, X4), 3, 'not allowed'));
test('two approvers: needs that is not a whole number above one means one', () => [0, 1, -3, 1.5, NaN].every((n) => {
  const r: Rules = { x: { approval: true, needs: n } }; const l = request(r, [], 'agent:a', 'w', 'x', '2026-11-22T10:00:00Z');
  return status(r, approve(r, l, 'person:p', head(l), '2026-11-22T10:00:01Z'), head(l)) === 'allowed';
}));

// 6 Dec 2026: approval given as 1 or "true" meant no approval was needed
test('a rule that names approvers or checkers and not whether they are wanted is refused', () => {
  const ask = (r: unknown) => { try { return request({ x: r } as Rules, [], 'agent:a', 'w', 'x', '2026-11-22T10:00:00Z').length === 1; } catch (e) { return String(e).includes('rule is not well formed') ? 'refused' : String(e); } };
  return [{ approvers: ['person:ana'] }, { aproval: true, approvers: ['person:ana'] }, { needs: 2 }, { approval: false, checkers: ['ci'] }].every((bad) => ask(bad) === 'refused')
    && [{}, { approval: false, approvers: ['person:ana'] }, { approvers: null }, { keys: { ci: 'ab' } }].every((fine) => ask(fine) === true);
});
test('a rule that cannot be read is refused, not guessed at', () => [1, 'true', 'yes', 0, null].every((odd) => {
  const refused = (r: unknown) => { try { request(r as Rules, [], 'agent:a', 'w', 'x', '2026-11-22T10:00:00Z'); return false; } catch (e) { return String(e).includes('rule is not well formed'); } };
  return refused({ x: { approval: odd, approvers: ['person:ana'] } }) && refused({ x: { approval: false, check: odd } });
}));

// 7 Dec 2026: a log that starts with a carry record (specs/level-3/gate/SPEC.md). The keeper writes
// one as the first record of a file that goes on from another; the gate takes its state from it.
const A6 = request(RULES, A5, BOT, 'close account 7', 'delete-account', '2026-11-22T10:05:02Z');
const OPENED = head(A6);
const CARRY = make('keeper', 'carry', 'carry', '2026-11-22T10:05:02Z', { kind: 'carry', ...carryState(RULES, A6) });
const K1 = add([], CARRY);
test('a carry record holds the open requests in full and the finished ones by id, under rule and ending', () => {
  const state = carryState(RULES, A6);
  return JSON.stringify(state.finished) === JSON.stringify({ 'refunds-under-50': { done: [SMALL] }, 'refunds-over-50': { done: [BIG] } })
    && JSON.stringify(state.open) === JSON.stringify(requests(RULES, A6).slice(2)) && state.open[0].id === OPENED
    && carried(K1) !== null && carried(A6) === null && carried([]) === null;
});
test('a log that starts with a carry record is replayed from it', () => {
  const K2 = approve(RULES, K1, 'person:zoe', OPENED, T);
  const K3 = start(RULES, K2, OPENED, T);
  return is(audit(RULES, K1), -1, '') && status(RULES, K1, OPENED) === 'waiting' && status(RULES, K1, BIG) === 'done' && status(RULES, K1, 'f'.repeat(64)) === 'unknown'
    && JSON.stringify(requests(RULES, K1)) === JSON.stringify(requests(RULES, A6).slice(2))
    && why(() => approve(RULES, K1, BOT, OPENED, T)) === 'gate: self approval'
    && status(RULES, K3, OPENED) === 'started' && why(() => start(RULES, K3, OPENED, T)) === 'gate: not allowed'
    && JSON.stringify(carryState(RULES, done(RULES, K3, OPENED, T)).finished) === JSON.stringify({ 'refunds-under-50': { done: [SMALL] }, 'refunds-over-50': { done: [BIG] }, 'delete-account': { done: [OPENED] } });
});
test('a record on a request that finished before the carry record is refused as with the whole history', () =>
  why(() => start(RULES, K1, BIG, T)) === why(() => start(RULES, A6, BIG, T)) && why(() => start(RULES, K1, BIG, T)) === 'gate: not allowed'
  && why(() => done(RULES, K1, SMALL, T)) === 'gate: not allowed' && why(() => fail(RULES, K1, BIG, T, 'x')) === 'gate: not started'
  && why(() => approve(RULES, K1, 'person:ana', BIG, T)) === why(() => approve(RULES, A6, 'person:ana', BIG, T))
  && why(() => approve(RULES, K1, 'person:ana', SMALL, T)) === 'gate: no approval needed'
  && is(audit(RULES, slip(K1, BOT, 'start', T, { kind: 'start', ref: BIG })), 1, 'not allowed'));
// 25 Dec 2026: one text where a list belongs let 'person' and 'ana' approve for 'person:ana', and a
// list where the keys belong asked for no signature.
test('lists and keys that are not what they should be are refused under any rule', () => {
  const ask = (extra: object) => why(() => request({ x: { approval: true, ...extra } } as unknown as Rules, [], 'agent:a', 'w', 'x', '2026-11-22T10:00:00Z'));
  return [{ approvers: 'person:ana' }, { approvers: {} }, { approvers: '' }, { approvers: 0 }, { approvers: [1] }, { checkers: 'person:ana' }, { keys: [] }, { keys: '' },
    { keys: [['person:ana', PK]] }, { keys: { 'person:ana': null } }, { Approval: false }, { KEYS: {} }].every((odd) => ask(odd) === 'gate: rule is not well formed') &&
    [{ approvers: null }, { check: false, checkers: [] }, { keys: {} }, { keys: null }, { note: 'a remark' }].every((fine) => ask(fine) !== 'gate: rule is not well formed');
});
test('a carry record that is not first, or not well formed, is refused', () => {
  const odd = (change: (d: { open: Record<string, unknown>[]; finished: Record<string, Record<string, string[]>> }) => void, who = 'keeper'): boolean => {
    const r = JSON.parse(JSON.stringify(CARRY));
    change(r.detail); r.who = who;
    return is(audit(RULES, add([], r)), 0, 'carry record is not well formed');
  };
  return is(audit(RULES, add(K1, CARRY)), 1, 'not a gate record') && is(audit(RULES, add(A6, CARRY)), 6, 'not a gate record')
    && odd(() => undefined, 'agent:a') && odd((d) => { d.open.push({ ...d.open[0] }); }) && odd((d) => { d.open[0].status = 'done'; })
    && odd((d) => { d.finished['delete-account'] = { done: [OPENED] }; }) && odd((d) => { d.finished['refunds-over-50'].done.push(BIG); })
    && odd((d) => { d.finished['refunds-over-50'] = { lost: [BIG] }; }) && odd((d) => { delete d.open[0].data; }) && odd((d) => { d.open[0].id = 'abc'; });
});

// ---- signed requests (13 Dec 2026; SPEC.md, "Signed requests") ----
// The cases of implementations/python/level-3/gate/test_gate_askers.py, in TypeScript. The rules
// they follow are proved in Lean on a model (gate_no_self_approval_by_key,
// gate_a_request_is_signed_for_one_place, gate_done_was_asked_and_approved_under_different_keys).
{
  const SA = '11'.repeat(32), SB = '22'.repeat(32), SC = '33'.repeat(32); // test keys, used nowhere else
  const PA = publicKey(SA), PB = publicKey(SB);
  const AGENT = 'agent:a', ANA = 'person:ana', BO = 'person:bo', ZERO = '0'.repeat(64);
  const R: Rules = {
    money: { approval: true, approvers: [ANA, BO], keys: { [ANA]: PB, [BO]: PA }, askers: { [AGENT]: PA } },
    looked: { approval: false, check: true, keys: { [ANA]: PB, [BO]: PA }, askers: { [AGENT]: PA } },
    free: { approval: false },
  };
  const T0 = '2026-12-13T10:00:00Z', T1 = '2026-12-13T10:00:01Z', T2 = '2026-12-13T10:00:02Z';
  const ask = (log: Chain, o: { who?: string; secret?: string | null; rule?: string; when?: string; data?: unknown; what?: string } = {}): Chain => {
    const who = o.who ?? AGENT, secret = o.secret === undefined ? SA : o.secret, rule = o.rule ?? 'money', when = o.when ?? T0, data = o.data ?? { n: 1 }, what = o.what ?? 'pay';
    return request(R, log, who, what, rule, when, data, secret === null ? undefined : sign(requestMessage(head(log), who, what, rule, when, data), secret));
  };
  const detail = (log: Chain, at: number): Record<string, unknown> => (log[at].entry as { detail: Record<string, unknown> }).detail;

  test('askers: the message is the shared one, and the first place is the genesis head', () =>
    JSON.stringify(requestMessage(ZERO, AGENT, 'pay', 'money', T0, { n: 1 })) === JSON.stringify(['uncode-gate', 'request', ZERO, AGENT, 'pay', 'money', T0, { n: 1 }]) && head([]) === ZERO);
  test('askers: shared vector, the signature is the one the Python brick makes, byte for byte', () =>
    // python3: signature.sign(gate.request_message("0"*64, "agent:a", "pay", "money", "2026-12-13T00:00:00Z", {"n": 1}), "11"*32)
    sign(requestMessage(ZERO, AGENT, 'pay', 'money', '2026-12-13T00:00:00Z', { n: 1 }), SA)
      === 'ac021f135dbc3f1a2cb3a8c482ce9cef31a3810e4e64482dbafe06ff7cda8d803e3fcbe819f9af10287869198506fc1f6d06d170989ba39b9a7c144e54121d0b'
      && PA === 'd04ab232742bb4ab3a1368bd4615e4e6d0224ab71a016baf8520a332c9778737');
  test('askers: a signed request is taken and audits clean', () => {
    const log = ask([]);
    return status(R, log, head(log)) === 'waiting' && is(audit(R, log), -1, '') && typeof detail(log, 0).sig === 'string' && !!detail(log, 0).sig;
  });
  test('askers: a request without a signature is refused', () => why(() => ask([], { secret: null })) === 'gate: bad signature');
  test('askers: a request signed with another key is refused, a listed approver\'s key too', () =>
    why(() => ask([], { secret: SC })) === 'gate: bad signature' && why(() => ask([], { secret: SB })) === 'gate: bad signature');
  test('askers: an asker the rule does not list is refused, an approver too', () =>
    why(() => ask([], { who: 'agent:x' })) === 'gate: no key for asker' && why(() => ask([], { who: ANA, secret: SB })) === 'gate: no key for asker'
      && why(() => ask([], { who: 'constructor' })) === 'gate: no key for asker');
  test('askers: a signature covers every part of the request', () => {
    const good = sign(requestMessage(head([]), AGENT, 'pay', 'money', T0, { n: 1 }), SA);
    return request(R, [], AGENT, 'pay', 'money', T0, { n: 1 }, good).length === 1 && [
      () => request(R, [], AGENT, 'pay more', 'money', T0, { n: 1 }, good), () => request(R, [], AGENT, 'pay', 'money', T1, { n: 1 }, good),
      () => request(R, [], AGENT, 'pay', 'money', T0, { n: 2 }, good), () => request(R, [], AGENT, 'pay', 'looked', T0, { n: 1 }, good),
    ].every((changed) => why(changed) === 'gate: bad signature');
  });
  test('askers: a signed request cannot be copied to another place', () => {
    const log = ask([]);
    const first = log[0].entry as ReturnType<typeof make>;
    const twice = add(log, first); // the very same record, signature and all, a second time
    const elsewhere = add(request(R, [], 'agent:z', 'look', 'free', T0), first); // or in another log
    const again = ask(log, { when: T1 }); // the same thing asked again is a new request with a new signature
    return is(audit(R, twice), 1, 'bad signature') && is(audit(R, elsewhere), 1, 'bad signature') && is(audit(R, again), -1, '') && requests(R, again).length === 2;
  });
  test('askers: a signature made for an older head is refused', () => {
    const log = ask([]);
    const stale = sign(requestMessage(head([]), AGENT, 'pay', 'money', T1, { n: 1 }), SA);
    return why(() => request(R, log, AGENT, 'pay', 'money', T1, { n: 1 }, stale)) === 'gate: bad signature';
  });
  test('askers: whoever holds the asker\'s key cannot approve or deny under another name', () => {
    const log = ask([]), id = head(log);
    const own = sign(approvalMessage('approval', id, BO, T1), SA); // bo is listed with the asker's own key
    const no = sign(approvalMessage('denial', id, BO, T1), SA);
    const other = sign(approvalMessage('approval', id, ANA, T1), SB);
    const ended = done(R, approve(R, log, ANA, id, T1, other), id, T2);
    return why(() => approve(R, log, BO, id, T1, own)) === 'gate: self approval' && why(() => deny(R, log, BO, id, T1, no)) === 'gate: self approval'
      && status(R, ended, id) === 'done' && is(audit(R, ended), -1, '');
  });
  test('askers: whoever holds the asker\'s key cannot check under another name', () => {
    const log = ask([], { rule: 'looked' }), id = head(log);
    const own = sign(checkMessage(id, BO, T1, true, null), SA), other = sign(checkMessage(id, ANA, T1, true, null), SB);
    return why(() => checked(R, log, BO, id, T1, true, null, own)) === 'gate: self check' && status(R, checked(R, log, ANA, id, T1, true, null, other), id) === 'allowed';
  });
  test('askers: two names with one key count as one approver', () => {
    // 25 Dec 2026, gate_keyed_approvers_hold_different_keys in Level3.lean
    const CY = 'person:cy', PZ = publicKey('33'.repeat(32));
    const rules: Rules = { money: { approval: true, needs: 2, approvers: [ANA, CY, BO], keys: { [ANA]: PB, [CY]: PB, [BO]: PZ }, askers: { [AGENT]: PA } } };
    const log = ask([]), id = head(log);
    const say = (who: string, when: string, secret: string): string => sign(approvalMessage('approval', id, who, when), secret);
    const once = approve(rules, log, ANA, id, T1, say(ANA, T1, SB));
    const forged = add(once, make(CY, 'approve', 'money', T2, { kind: 'approval', ref: id, sig: say(CY, T2, SB) }));
    const twice = approve(rules, once, BO, id, T2, say(BO, T2, '33'.repeat(32))); // a second key is a second person
    return why(() => approve(rules, once, CY, id, T2, say(CY, T2, SB))) === 'gate: already approved with this key'
      && status(rules, once, id) === 'waiting' && is(audit(rules, forged), 2, 'already approved with this key')
      && status(rules, twice, id) === 'allowed' && is(audit(rules, twice), -1, '');
  });
  test('askers: a forged log with a self approval by key fails the audit', () => {
    const log = ask([]), id = head(log);
    const own = sign(approvalMessage('approval', id, BO, T1), SA);
    return is(audit(R, add(log, make(BO, 'approve', 'money', T1, { kind: 'approval', ref: id, sig: own }))), 1, 'self approval');
  });
  test('askers: the name is still compared', () => {
    const rules: Rules = { m: { approval: true, keys: { [AGENT]: PB }, askers: { [AGENT]: PA } } };
    const log = request(rules, [], AGENT, 'pay', 'm', T0, null, sign(requestMessage(head([]), AGENT, 'pay', 'm', T0, null), SA)), id = head(log);
    return why(() => approve(rules, log, AGENT, id, T1, sign(approvalMessage('approval', id, AGENT, T1), SB))) === 'gate: self approval';
  });
  test('askers: a table that is not a table of texts is refused, a list too, even an empty one', () =>
    ([[], [AGENT], 'x', 3, true, { [AGENT]: 3 }, { [AGENT]: null }, { [AGENT]: [PA] }] as unknown[]).every((askers) =>
      why(() => request({ m: { approval: false, askers } } as unknown as Rules, [], AGENT, 'pay', 'm', T0)) === 'gate: rule is not well formed'));
  test('askers: an empty table is no table, and neither is null or a table left out', () => {
    const rules = { m: { approval: false, askers: {} }, n: { approval: false, askers: null }, o: { approval: false, askers: undefined } } as unknown as Rules;
    const log = request(rules, request(rules, request(rules, [], 'anyone', 'x', 'm', T0), 'anyone', 'y', 'n', T0), 'anyone', 'z', 'o', T0);
    return is(audit(rules, log), -1, '');
  });
  test('askers: a rule without askers is as before, and keeps a signature unread', () => {
    const plain = request(R, [], 'agent:z', 'look', 'free', T0, { n: 1 });
    const kept = request(R, [], 'agent:z', 'look', 'free', T0, { n: 1 }, 'not even hex');
    return JSON.stringify(detail(plain, 0)) === '{"kind":"request","data":{"n":1}}' // no sig key appears by itself
      && head(plain) === head(add([], make('agent:z', 'look', 'free', T0, { kind: 'request', data: { n: 1 } })))
      && detail(kept, 0).sig === 'not even hex' && is(audit(R, kept), -1, '');
  });
  test('askers: a bad key in the table refuses every request', () => {
    const rules: Rules = { m: { approval: false, askers: { [AGENT]: 'zz' } } };
    return why(() => request(rules, [], AGENT, 'pay', 'm', T0, null, sign(requestMessage(head([]), AGENT, 'pay', 'm', T0, null), SA))) === 'gate: bad signature';
  });
  test('askers: signed requests after other records use the head before them', () => {
    let log = request(R, [], 'agent:z', 'look', 'free', T0);
    log = ask(log, { when: T1 });
    log = ask(log, { when: T1, data: { n: 2 } });
    const swapped = add(add(log.slice(0, 1), log[2].entry as ReturnType<typeof make>), log[1].entry as ReturnType<typeof make>); // the two signed requests in the other order
    return is(audit(R, log), -1, '') && audit(R, swapped).reason === 'bad signature';
  });
}

// The cases of implementations/python/level-3/gate/test_gate_stamp.py, in TypeScript: a request
// names the rule it was asked under (24 Dec 2026). The rules they follow are proved in Lean on a
// model (gate_wrong_stamp_is_refused, gate_stamped_log_is_refused_under_another_rule).
{
  const SA = '11'.repeat(32), SB = '22'.repeat(32); // test keys, used nowhere else
  const PA = publicKey(SA), PB = publicKey(SB);
  const BOT = 'agent:a', ANA = 'person:ana', ZERO = '0'.repeat(64);
  const T0 = '2026-12-24T00:00:00Z', T1 = '2026-12-24T00:00:01Z';
  const MONEY = { approval: true, approvers: [ANA], stamped: true };
  const R: Rules = { money: MONEY, free: { approval: false } };
  const copy = <X>(x: X): X => JSON.parse(JSON.stringify(x)) as X;
  const detail = (log: Chain, at: number): Record<string, unknown> => (log[at].entry as { detail: Record<string, unknown> }).detail;
  const one = (d: Record<string, unknown>, rule = 'money', what = 'pay'): Chain => append([], make(BOT, what, rule, T0, d));
  const loose = (r: unknown): Rules => ({ r } as unknown as Rules);

  test('stamp: shared vector, the stamp of a fixed rule is the one the Python brick makes', () =>
    ruleStamp({ approval: true, approvers: ['person:ana', 'person:bo'], needs: 2, check: true, checkers: ['person:cy'],
      keys: { 'person:ana': 'aa', 'person:bo': 'bb' }, askers: { 'agent:a': 'cc' }, stamped: true })
      === '76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae');
  test('stamp: it is of what the gate reads, not of how the rule is written', () => {
    const same = { stamped: true, approvers: [ANA], approval: true, needs: 1, check: false, checkers: [], keys: {}, askers: null, note: 'ignored' } as unknown as Rules[string];
    const others = [{ ...MONEY, needs: 2 }, { ...MONEY, approvers: [ANA, 'person:bo'] }, { ...MONEY, approval: false }, { ...MONEY, check: true },
      { ...MONEY, checkers: [ANA] }, { ...MONEY, keys: { [ANA]: PA } }, { ...MONEY, askers: { [BOT]: PA } }, { ...MONEY, stamped: false }];
    return ruleStamp(MONEY) === ruleStamp(same) && others.every((o) => ruleStamp(o) !== ruleStamp(MONEY));
  });
  test('stamp: a request under a stamped rule carries the stamp and the log checks out', () => {
    let log = request(R, [], BOT, 'pay', 'money', T0, { n: 1 });
    const id = head(log);
    const carries = detail(log, 0).stamp === ruleStamp(MONEY) && stampFor(R, 'money') === ruleStamp(MONEY);
    log = approve(R, log, ANA, id, T1);
    return carries && status(R, log, id) === 'allowed' && is(audit(R, log), -1, '');
  });
  test('stamp: a request under a rule without the flag carries none', () => {
    const log = request(R, [], BOT, 'look', 'free', T0);
    return !('stamp' in detail(log, 0)) && stampFor(R, 'free') === null && is(audit(R, log), -1, '');
  });
  test('stamp: the same log is refused under a changed rule', () => {
    const log = request(R, [], BOT, 'pay', 'money', T0, { n: 1 });
    const changes: ((r: Record<string, unknown>) => void)[] = [
      (r) => { r.approval = false; }, (r) => { r.approvers = [ANA, BOT]; }, (r) => { r.needs = 2; r.approvers = [ANA, 'person:bo']; },
      (r) => { r.check = true; }, (r) => { r.keys = { [ANA]: PA }; }, (r) => { delete r.stamped; }, (r) => { r.stamped = false; }];
    return changes.every((change) => {
      const other = copy(R) as unknown as Record<string, Record<string, unknown>>;
      change(other.money);
      return is(audit(other as unknown as Rules, log), 0, 'rule does not match its stamp');
    });
  });
  test('stamp: a change to another rule, or to what the gate does not read, leaves the log good', () => {
    const log = request(R, [], BOT, 'pay', 'money', T0, { n: 1 });
    const other = copy(R) as unknown as Record<string, Record<string, unknown>>;
    other.free.approval = true; other.fresh = { approval: false }; other.money.note = 'a remark';
    return is(audit(other as unknown as Rules, log), -1, '');
  });
  test('stamp: a request without its stamp, or with another, is refused', () =>
    is(audit(R, one({ kind: 'request', data: null })), 0, 'no rule stamp')
      && is(audit(R, one({ kind: 'request', data: null, stamp: ZERO })), 0, 'rule does not match its stamp')
      && is(audit(R, one({ kind: 'request', data: null, stamp: 7 })), 0, 'rule does not match its stamp'));
  test('stamp: a stamp is held to even under a rule that asks for none', () => {
    const free: Rules = { free: { approval: false } };
    const good = one({ kind: 'request', data: null, stamp: ruleStamp(free.free) }, 'free', 'look');
    return is(audit(free, good), -1, '') && audit({ free: { approval: true } }, good).reason === 'rule does not match its stamp';
  });
  test('stamp: a stamped rule is read strictly', () =>
    [{ stamped: 1 }, { stamped: 'yes' }, { stamped: true, approvers: 'person:ana' }, { stamped: true, approvers: [1] },
      { stamped: true, checkers: { a: 1 } }, { stamped: true, keys: [PA] }, { stamped: true, keys: { [ANA]: null } }]
      .every((bad) => why(() => request(loose(bad), [], BOT, 'pay', 'r', T0)) === 'gate: rule is not well formed'));
  test('stamp: with askers the asker signs the stamp too', () => {
    const rules: Rules = { money: { ...MONEY, askers: { [BOT]: PA }, keys: { [ANA]: PB } } };
    const stamp = stampFor(rules, 'money');
    const good = sign(requestMessage(ZERO, BOT, 'pay', 'money', T0, { n: 1 }, stamp), SA);
    const without = sign(requestMessage(ZERO, BOT, 'pay', 'money', T0, { n: 1 }), SA);
    const log = request(rules, [], BOT, 'pay', 'money', T0, { n: 1 }, good);
    // whoever holds the log cannot move it to a changed rule by writing the new stamp in: the asker signed the old one
    const other: Rules = { money: { ...rules.money, approvers: [ANA, 'person:eve'] } };
    const entry = copy(log[0].entry) as ReturnType<typeof make>;
    (entry.detail as Record<string, unknown>).stamp = ruleStamp(other.money);
    return why(() => request(rules, [], BOT, 'pay', 'money', T0, { n: 1 }, without)) === 'gate: bad signature'
      && is(audit(rules, log), -1, '') && audit(other, log).reason === 'rule does not match its stamp' && is(audit(other, append([], entry)), 0, 'bad signature');
  });
  test('stamp: without askers the holder of the log can restamp, and only a pinned head tells', () => {
    const log = request(R, [], BOT, 'pay', 'money', T0, { n: 1 });
    const other: Rules = { ...R, money: { ...MONEY, approvers: [ANA, 'person:eve'] } };
    const entry = copy(log[0].entry) as ReturnType<typeof make>;
    (entry.detail as Record<string, unknown>).stamp = ruleStamp(other.money);
    const forged = append([], entry);
    return is(audit(other, forged), -1, '') && head(forged) !== head(log);
  });
  // 24 Dec 2026, found by comparing the stamps of 400 odd rules in Python and TypeScript: this
  // reader takes 2**53 + 1 for 2**53, so the two languages stamped the same rule differently.
  test('stamp: a count above the largest safe whole number is refused, stamped or not', () =>
    [2 ** 53, 1e20, 1e30].every((needs) => [true, false].every((stamped) =>
      why(() => request(loose({ approval: true, needs, stamped }), [], BOT, 'pay', 'r', T0)) === 'gate: rule is not well formed'))
    && is(audit(loose({ approval: true, needs: 2 ** 53 - 1 }), request(loose({ approval: true, needs: 2 ** 53 - 1 }), [], BOT, 'pay', 'r', T0)), -1, '')
    && ruleStamp({ needs: 2.5 } as never) === ruleStamp({} as never) && ruleStamp({ needs: 2.0 } as never) !== ruleStamp({} as never));
  // across a roll-over an open request keeps its stamp, and the new file alone is refused under a changed rule
  const carryOf = (state: unknown) => append([], make('keeper', 'carry', 'carry', T0, { kind: 'carry', ...(state as object) }));
  const waiting = request(R, request(R, [], BOT, 'pay', 'money', T0, { n: 1 }), BOT, 'look', 'free', T0);
  test('stamp: a carried request keeps the stamp of its rule, and one under a rule without the flag has none', () => {
    const open = carryState(R, waiting).open as unknown as Array<Record<string, unknown>>;
    const next = carryOf(carryState(R, waiting));
    return open[0].stamp === ruleStamp(MONEY) && !('stamp' in open[1]) && is(audit(R, next), -1, '')
      && JSON.stringify(carryState(R, next).open) === JSON.stringify(open) && requests(R, next)[0].stamp === ruleStamp(MONEY);
  });
  test('stamp: the new file alone is refused under a changed rule, and without the stamp', () => {
    const state = copy(carryState(R, waiting)) as unknown as { open: Array<Record<string, unknown>> };
    const other: Rules = { ...R, money: { ...MONEY, approvers: [ANA, 'person:eve'] } };
    const bare = copy(state); delete bare.open[0].stamp;
    const none = copy(state); none.open[0].stamp = null;
    const extra = copy(state); extra.open[1].stamp = ruleStamp(MONEY);
    return is(audit(other, carryOf(state)), 0, 'rule does not match its stamp') && is(audit(R, carryOf(bare)), 0, 'no rule stamp')
      && is(audit(R, carryOf(none)), 0, 'carry record is not well formed') && is(audit(R, carryOf(extra)), 0, 'rule does not match its stamp');
  });
}

// The cases of implementations/python/level-3/gate/test_gate_log.py, in TypeScript: a rule names the
// log it is for (25 Dec 2026). The rule they follow is proved in Lean on a model, for two rules that
// differ in the name alone (gate_named_log_is_refused_under_another_name); the stamp itself and "one
// table, one log" are tested, not proved.
{
  const SA = '11'.repeat(32), SB = '22'.repeat(32); // test keys, used nowhere else
  const PA = publicKey(SA), PB = publicKey(SB);
  const BOT = 'agent:a', ANA = 'person:ana', ZERO = '0'.repeat(64);
  const T0 = '2026-12-25T00:00:00Z', T1 = '2026-12-25T00:00:01Z';
  const NO_MATCH = 'rule does not match its stamp', TWO = 'rules name more than one log', BAD = 'rule is not well formed';
  type Loose = Record<string, unknown>;
  const loose = (rules: Record<string, Loose>): Rules => rules as unknown as Rules;
  const copy = <X>(x: X): X => JSON.parse(JSON.stringify(x)) as X;
  const entryOf = (log: Chain, at: number): ReturnType<typeof make> => copy(log[at].entry) as ReturnType<typeof make>;
  /** The entries as a log of their own: every seal is computed again, as whoever holds the file can. */
  const sealed = (entries: ReturnType<typeof make>[]): Chain => entries.reduce((log: Chain, e) => append(log, e), []);
  const withDetail = (e: ReturnType<typeof make>, more: Loose): ReturnType<typeof make> => { const c = copy(e); Object.assign(c.detail as Loose, more); return c; };

  const FREE = { approval: false };
  const MONEY: Loose = { approval: true, approvers: [ANA], keys: { [ANA]: PB }, askers: { [BOT]: PA }, stamped: true };
  const named = (log?: unknown, base: Loose = MONEY): Rules => loose({ money: log === undefined ? base : { ...base, log }, free: FREE });
  const OURS = named('payments-2026'), THEIRS = named('payments-2027'), NONE = named();
  /** The first request of a log under these rules, signed by its asker, and ana's approval. */
  const paid = (rules: Rules): Chain => {
    const stamp = stampFor(rules, 'money');
    const asked = request(rules, [], BOT, 'pay', 'money', T0, { n: 1 }, sign(requestMessage(ZERO, BOT, 'pay', 'money', T0, { n: 1 }, stamp), SA));
    return approve(rules, asked, ANA, head(asked), T1, sign(approvalMessage('approval', head(asked), ANA, T1), SB));
  };
  const A = paid(OURS);

  test('log: shared vector, the stamp of a fixed rule with a name and without is the one the Python brick makes', () => {
    const FIXED: Loose = { approval: true, approvers: ['person:ana', 'person:bo'], needs: 2, check: true, checkers: ['person:cy'],
      keys: { 'person:ana': 'aa', 'person:bo': 'bb' }, askers: { 'agent:a': 'cc' }, stamped: true };
    const stamp = (more: Loose): string => ruleStamp({ ...FIXED, ...more } as unknown as Rules[string]);
    return stamp({}) === '76603c5a0483ce189063299550e8455425a2ab7d1ea288bb6584d2783fa674ae'
      && stamp({ log: 'payments-2026' }) === 'a28fcbff59169693a67b09ee112693392621195eaff5c3f1cfb6d03a679c83ae'
      && [null, undefined].every((none) => stamp({ log: none }) === stamp({}));
  });
  test('log: the worked example of the design, to the last seal', () => {
    const detail = A[0].entry as { detail: Loose };
    const id = A[0].seal;
    return PB === 'a09aa5f47a6759802ff955f8dc2d2a14a5c99d23be97f864127ff9383455a4f0'
      && PA === 'd04ab232742bb4ab3a1368bd4615e4e6d0224ab71a016baf8520a332c9778737'
      && stampFor(OURS, 'money') === 'c7a45ef433b0c0fbbd6186c464563c0746b470cffb9ecd9bafaca1740a50b8e8'
      && stampFor(THEIRS, 'money') === '593262f80026c4f1a8ad58cf8f8e4c7b8eccc4f3c31d94708e116c2c9aba28ba'
      && stampFor(NONE, 'money') === 'af9ed3a35358a400819b09b476d64cdc56b995902f570d4f72b99b79e6518f3f'
      && detail.detail.stamp === stampFor(OURS, 'money')
      && detail.detail.sig === '5d2e20f280d2db86aa300d2571149e14e1d8cecb8b62f8c67b36b42d204224fc3b18f9e05dcc35bd3be9459060c7c9fd8c906f97b00575250f135c45bc80c401'
      && id === '7d99112fd98a4e3a03291681ab88b05be7ffc2db6f5665217344c2bc8d6a8b64'
      && (A[1].entry as { detail: Loose }).detail.sig === 'f7fa48eaaebe446406ea20ab63a82855154cea9ca37edf3a41120fc3f217c300124ab98654ea7f2a8d206494b77ad9cbdfd2fa39c0db1e61c63980776c3ded0b'
      && head(A) === '5a92c96d686a0d7dad00b369029980ffbab297d57f5d3bd936029ea080d5b1de'
      && status(OURS, A, id) === 'allowed' && is(audit(OURS, A), -1, '') && is(audit(THEIRS, A), 0, NO_MATCH);
  });
  test('log: the first request copied into a new log of another name is refused, alone and with its approval', () => {
    const first = sealed([entryOf(A, 0)]), both = sealed([entryOf(A, 0), entryOf(A, 1)]);
    return head(first) === A[0].seal && is(audit(THEIRS, first), 0, NO_MATCH) && is(audit(THEIRS, both), 0, NO_MATCH)
      && why(() => start(THEIRS, both, A[0].seal, T1)) === 'gate: the log does not check out';
  });
  test('log: the same after an unsigned first record of the first log, copied with it, and the whole of a log', () => {
    const look = request(OURS, [], 'agent:z', 'look', 'free', T0);
    const stamp = stampFor(OURS, 'money');
    const asked = request(OURS, look, BOT, 'pay', 'money', T0, { n: 1 }, sign(requestMessage(head(look), BOT, 'pay', 'money', T0, { n: 1 }, stamp), SA));
    const log = approve(OURS, asked, ANA, head(asked), T1, sign(approvalMessage('approval', head(asked), ANA, T1), SB));
    const whole = done(OURS, log, head(asked), T1);
    return is(audit(OURS, whole), -1, '') && is(audit(THEIRS, sealed([0, 1, 2].map((at) => entryOf(log, at)))), 1, NO_MATCH) && is(audit(THEIRS, whole), 1, NO_MATCH);
  });
  test('log: with askers the copy cannot be moved by writing the other stamp in', () => {
    const moved = withDetail(entryOf(A, 0), { stamp: stampFor(THEIRS, 'money') });
    return is(audit(THEIRS, sealed([moved])), 0, 'bad signature') && is(audit(THEIRS, sealed([moved, entryOf(A, 1)])), 0, 'bad signature');
  });
  test('log: without askers the request can be moved so, but not its signed approval', () => {
    const { askers, ...unsigned } = MONEY;
    const ours = named('payments-2026', unsigned), theirs = named('payments-2027', unsigned);
    const asked = request(ours, [], BOT, 'pay', 'money', T0, { n: 1 });
    const log = approve(ours, asked, ANA, head(asked), T1, sign(approvalMessage('approval', head(asked), ANA, T1), SB));
    const moved = withDetail(entryOf(log, 0), { stamp: stampFor(theirs, 'money') });
    const id = head(sealed([moved]));
    return askers !== undefined && is(audit(ours, log), -1, '') && id !== head(asked)
      && is(audit(theirs, sealed([moved, withDetail(entryOf(log, 1), { ref: id })])), 1, 'bad signature')
      && is(audit(theirs, sealed([moved, entryOf(log, 1)])), 1, 'no such request');
  });
  test('log: a log asked under a name is refused under the same rule without one, and the other way round', () => {
    const plain = paid(NONE);
    const { stamped, ...loosened } = MONEY;
    const unstamped = paid(named(undefined, loosened));
    return stamped === true && is(audit(NONE, A), 0, NO_MATCH) && is(audit(NONE, plain), -1, '') && is(audit(OURS, plain), 0, NO_MATCH)
      && is(audit(named(undefined, loosened), unstamped), -1, '') && is(audit(OURS, unstamped), 0, 'no rule stamp');
  });
  test('log: one table of rules that names two logs is refused, and a rule without a name beside a named one is fine', () => {
    const both = { ...OURS, other: THEIRS.money }, beside = { ...OURS, more: MONEY as unknown as Rules[string], again: OURS.money };
    // a request under a rule that names no log is not touched by the check
    const look = request(both, [], 'agent:z', 'look', 'free', T0);
    return is(audit(both, A), 0, TWO) && why(() => request(both, [], BOT, 'pay', 'other', T0, { n: 1 })) === 'gate: ' + TWO
      && is(audit(beside, A), -1, '') && is(audit(both, look), -1, '');
  });
  test('log: a name that is not one, in a rule no request uses, is not counted; the rule is refused when it is used', () => {
    const beside = loose({ ...(OURS as unknown as Record<string, Loose>), other: { ...MONEY, log: 5 } });
    return is(audit(beside, A), -1, '') && why(() => request(beside, [], BOT, 'pay', 'other', T0)) === 'gate: ' + BAD;
  });
  test('log: a name is a text that is not empty, on a rule that is stamped; null names none', () => {
    const { stamped, ...loosened } = MONEY;
    const bad: Loose[] = [...['', 5, 0, true, false, ['payments-2026'], [], { name: 'payments-2026' }, {}].map((log) => ({ ...MONEY, log })),
      { ...loosened, log: 'payments-2026' }, { ...loosened, stamped: false, log: 'payments-2026' }, { ...loosened, log: '' }];
    const refused = bad.every((rule) => is(audit(loose({ money: rule }), A), 0, BAD) && stampFor(loose({ money: rule }), 'money') === null
      && why(() => request(loose({ money: rule }), [], BOT, 'pay', 'money', T0)) === 'gate: ' + BAD);
    const none = [null, undefined].every((log) => is(audit(loose({ money: { ...MONEY, log } }), paid(NONE)), -1, '')
      && is(audit(loose({ money: { ...loosened, log } }), paid(named(undefined, loosened))), -1, ''));
    return stamped === true && refused && none;
  });
  test('log: a text that Go or the hash would read as another is not a name', () => {
    // the hash gives "a\\ud800", "a\\ud801" and "a\\ufffd" one stamp, and Go's JSON reader makes them one text
    const bad = ['a\ud800', 'a\udfff', '\ude00\ud83d', 'a\ufffd'].map((name) => named(name));
    return bad.every((rules) => stampFor(rules, 'money') === null && is(audit(rules, A), 0, BAD)
      && why(() => request(rules, [], BOT, 'pay', 'money', T0)) === 'gate: ' + BAD
      && is(audit({ ...OURS, other: rules.money }, A), -1, '')) // not a name, so not a second one
      && ['\ud83d\ude00', '\ufffc', '\ue000', 'a\u0000'].every((name) => is(audit(named(name), paid(named(name))), -1, '')); // valid text, and a name
  });
  test('log: the field in other letters is refused, as the other names of the gate are', () =>
    [{ Log: 'payments-2027' }, { LOG: 5 }, { loG: null }].every((more) => [named('payments-2026', { ...MONEY, ...more }), named(undefined, { ...MONEY, ...more })]
      .every((rules) => stampFor(rules, 'money') === null && is(audit(rules, A), 0, BAD))));
  test('log: a name is compared character for character', () =>
    ['Payments-2026', ' payments-2026', 'payments-2026 ', 'payments-2026\n'].every((other) => is(audit(named(other), A), 0, NO_MATCH)
      && is(audit(named(other), paid(named(other))), -1, '') && is(audit({ ...OURS, other: named(other).money }, A), 0, TWO)));
  test('log: two names are told after the approvers are counted and before the stamp is read', () => {
    const many = (needs: number): Rules => loose({ money: { ...MONEY, needs, log: 'payments-2026' }, other: { ...MONEY, log: 'payments-2027' } });
    const bare = sealed([make(BOT, 'pay', 'money', T0, { kind: 'request', data: { n: 1 } })]); // no stamp
    return is(audit(many(2), bare), 0, 'rule asks for more approvers than it lists') && is(audit(many(1), bare), 0, TWO) && is(audit(OURS, bare), 0, 'no rule stamp');
  });
  test('log: the known limit, a copy of the start of a log under rules of the same name is accepted', () => {
    // It is, value for value, the log as it once was: the gate sees the rules and the log and nothing
    // else. Only the head kept elsewhere tells, and only once the first log has gone on.
    const whole = done(OURS, A, A[0].seal, T1), copied = sealed([entryOf(whole, 0), entryOf(whole, 1)]);
    return status(OURS, whole, A[0].seal) === 'done' && is(audit(OURS, copied), -1, '') && status(OURS, copied, A[0].seal) === 'allowed'
      && head(copied) === head(A) && head(copied) !== head(whole);
  });
}

// 25 Dec 2026: only the record of a request asked this, and in a new file an open request came without
// one, so a rule for person:anabel, written as a text, let person:ana approve it
test('a carried request is held to a rule that can be read', () => {
  const good: Rules = { x: { approval: true, approvers: ['person:anabel'] }, y: { approval: false } };
  const asked = request(good, request(good, [], BOT, 'w', 'x', T), BOT, 'w', 'y', T);
  const carry = add([], make('keeper', 'carry', 'carry', T, { kind: 'carry', ...carryState(good, asked) }));
  const refused = (f: () => unknown): boolean => { try { f(); return false; } catch (e) { return String(e).includes('gate: '); } };
  const odd: unknown[] = [{ approval: true, approvers: 'person:anabel' }, { approval: true, keys: [] }, { Approval: true }, { approval: null }, { approvers: ['person:ana'] }, null];
  return audit(good, carry).ok && odd.every((x) => {
    const rules = { ...good, x } as unknown as Rules, found = audit(rules, carry);
    return found.at === 0 && found.reason === 'rule is not well formed' && refused(() => approve(rules, carry, 'person:ana', asked[0].seal, T))
      && refused(() => start(rules, carry, asked[1].seal, T));
  });
});

// 27 Dec 2026: the new file passed the audit, and what was approved under the rule could still be
// started after the rule was taken away. Until then the test before this one asked it of a waiting request alone.
for (const stamped of [false, true]) test(`a carried request whose rule is gone is refused as in a single file${stamped ? ', under a stamped rule' : ''}`, () => {
  const good: Rules = { x: { approval: true, approvers: ['person:anabel'], ...(stamped ? { stamped } : {}) }, y: { approval: false } }, gone: Rules = { y: good.y };
  const says = (f: () => unknown): string => { try { f(); return ''; } catch (e) { return (e as Error).message; } };
  const carryOf = (log: Chain): Chain => add([], make('keeper', 'carry', 'carry', T, { kind: 'carry', ...carryState(good, log) }));
  const waiting = request(good, [], BOT, 'w', 'x', T), id = head(waiting), approved = approve(good, waiting, 'person:anabel', id, T), started = start(good, approved, id, T);
  return [waiting, approved, started].every((log) => {
    const next = carryOf(log), alone = audit(gone, log), found = audit(gone, next);
    return audit(good, next).ok && alone.at === 0 && alone.reason === 'unknown rule'
      && found.at === 0 && found.reason === (stamped ? 'rule does not match its stamp' : 'unknown rule')
      && [() => approve(gone, next, 'person:anabel', id, T), () => start(gone, next, id, T), () => done(gone, next, id, T),
        () => request(gone, next, BOT, 'w', 'y', T)].every((f) => says(f) === 'gate: the log does not check out'); // nothing else goes on in this log either
  }) && audit(gone, carryOf(done(good, started, id, T))).ok; // what has finished needs its rule no more
});

// 25 Dec 2026: the keeper works out the carry record a file must start with, compares, and hands on its own
test('a carry record the caller worked out is taken as it is, and the rest is checked', () => {
  const asked = request(RULES, [], BOT, 'w', 'refunds-over-50', T), id = asked[0].seal;
  let log = add([], make('keeper', 'carry', 'carry', T, { kind: 'carry', ...carryState(RULES, asked) }));
  log = request(RULES, approve(RULES, log, 'person:ana', id, T), BOT, 'w', 'refunds-under-50', T);
  const changed = [log[0], log[1], { ...log[2], entry: log[1].entry }] as Chain;
  const unknown = append(log, make(BOT, 'start', 'refunds-under-50', T, { kind: 'start', ref: '0'.repeat(64) }));
  return log.length === 3 && requests(RULES, log).map((row) => row.status).join() === 'allowed,allowed'
    && JSON.stringify(requests(RULES, log, 1)) === JSON.stringify(requests(RULES, log))
    && [changed, unknown].every((wrong) => why(() => requests(RULES, wrong, 1)).startsWith('gate: ') && why(() => requests(RULES, wrong, 1)) === why(() => requests(RULES, wrong)));
});

// ---- the third form of the carry record (26 Dec 2026; SPEC.md, "The third form") ----
{
  const OVER = ['denied', 'done', 'failed'];
  const endedRows = (log: Chain) => requests(RULES, log).filter((q) => OVER.includes(q.status)).map((q) => ({ id: q.id, who: q.who, rule: q.rule, how: q.status as string }));
  /** A new file that goes on from log: its carry record alone, in the form a keeper writes. */
  const after = (log: Chain, change: object = {}): Chain => {
    const d: Record<string, unknown> = { kind: 'carry', open: requests(RULES, log).filter((q) => !OVER.includes(q.status)), ended: endedRows(log), ...change };
    return add([], make('keeper', 'carry', 'carry', T, Object.fromEntries(Object.entries(d).filter(([, v]) => v !== undefined))));
  };
  const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);

  test('a log goes on from a carry record that names what ended in the file before', () => {
    const first = after(A6), ids = [SMALL, BIG, OPENED];
    const calls: ((l: Chain, id: string) => unknown)[] = [(l, id) => start(RULES, l, id, T), (l, id) => done(RULES, l, id, T), (l, id) => fail(RULES, l, id, T, 'x'),
      (l, id) => approve(RULES, l, 'person:ana', id, T), (l, id) => deny(RULES, l, 'person:ana', id, T), (l, id) => checked(RULES, l, 'person:ana', id, T, true)];
    // The next file names what ended in this one. What ended two files back is no request this gate knows,
    // and is refused all the same: the keeper finds the older carry record that names it.
    const next = done(RULES, start(RULES, approve(RULES, first, 'person:ana', OPENED, T), OPENED, T), OPENED, T), third = after(next);
    return is(audit(RULES, first), -1, '') && !namesAll(carried(first)!) && same(requests(RULES, first).map((q) => q.id), [OPENED])
      && same(ids.map((id) => status(RULES, first, id)), ['done', 'done', 'waiting']) && same(ids.map((id) => status(RULES, A6, id)), ['done', 'done', 'waiting'])
      && calls.every((call) => [SMALL, BIG].every((id) => why(() => call(first, id)).startsWith('gate: ') && why(() => call(first, id)) === why(() => call(A6, id))))
      && same(endedRows(next).map((q) => q.id), [OPENED]) && why(() => start(RULES, third, OPENED, T)) === 'gate: not allowed'
      && status(RULES, third, BIG) === 'unknown' && why(() => start(RULES, third, BIG, T)) === 'gate: no such request'
      // the list of the older form cannot be made from a log that does not have it
      && why(() => carryState(RULES, next)) === 'gate: the carry record this log starts with does not name every finished request';
  });

  test('the ended rows of a carry record have their shape', () => {
    const [first, second] = endedRows(A6), refused = (ended: unknown, more: object = {}): boolean => is(audit(RULES, after(A6, { ended, ...more })), 0, 'carry record is not well formed');
    const odd: unknown[] = [['id', 'abc'], ['id', 7], ['id', OPENED], ['who', ''], ['who', null], ['rule', ''], ['how', 'started'], ['how', 'lost'], ['key', 1], ['machine', null], ['slip', 'abc'], ['extra', 'x']]
      .map(([name, value]) => ({ ...first, [name as string]: value }));
    for (const name of Object.keys(first)) odd.push(Object.fromEntries(Object.entries(first).filter(([k]) => k !== name)));
    return [[], [first], [{ ...first, key: 'k1' }], [{ ...first, key: '', machine: 'run', slip: BIG }, second]].every((ended) => is(audit(RULES, after(A6, { ended })), -1, ''))
      && [...odd, null, 7, SMALL, [SMALL]].every((row) => refused([row])) && [[first, first], undefined, null, {}, 'x'].every((ended) => refused(ended))
      // a record is of one form
      && refused(endedRows(A6), { finished: carryState(RULES, A6).finished }) && is(audit(RULES, after(A6, { ended: undefined, finished: carryState(RULES, A6).finished })), -1, '');
  });
}

// ---- a yes that ends, and a no that takes a yes back (27 Dec 2026). The same story in every language.
{
  const T9 = '2026-11-22T10:09:00Z', T9L = '2026-11-22T10:09:01Z', PAY = 'agent:pay-1', ANA = 'person:ana', BEN = 'person:ben';
  const ENDS: Rules = { two: { approval: true, approvers: [ANA, BEN], needs: 2 }, one: { approval: true } };
  const until = sign(approvalMessage('approval', WIRE, ANA, T5, T9), SK);
  const w5 = approve(SIGNED, W1, ANA, WIRE, T5, until, T9);
  const e1 = request(ENDS, [], PAY, 'wire 25000 to ACME', 'two', '2026-11-22T10:00:00Z', { amount: 25000 }), id = head(e1);
  const e3 = approve(ENDS, approve(ENDS, e1, ANA, id, T5), BEN, id, T5, undefined, T9);
  const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);
  /** A new file that goes on from log, the one open request of it changed. */
  const carryOf = (log: Chain, row: object = {}): Chain =>
    add([], make('keeper', 'carry', 'carry', T9, { kind: 'carry', file: 1, open: requests(ENDS, log).map((q) => ({ ...q, ...row })), ended: [] }));

  test('ends: shared vectors', () => until === 'c50c073f41203c394d2992b0138593bfa99eb66150643a998465556729865caff58293bb39aaff2d53f40de28771b7f0f22be96af5728e80fb52dbe409b43209'
    && head(w5) === 'a42dfc953b71046af7c4aed977d4fda4568887e527be9d76241b0fd6ae3d146f' && head(start(SIGNED, w5, WIRE, T9)) === '069dd6a943fdf72906ac25ca745f5624c30e5d217f1155981fb1569484ee5690'
    && head(e3) === '6923c24145f1305c602e101deaadfb5f8fe00beb6af6088963347be539bb273d' && head(carryOf(e3)) === 'b6e6a21b1eb50a8405806de5c0a1c3e00558ef4f082c5d561e688a7a80ecf8a0');
  test('ends: a yes is good up to its end and not a second longer', () => status(SIGNED, start(SIGNED, w5, WIRE, T9), WIRE) === 'started'
    && why(() => start(SIGNED, w5, WIRE, T9L)) === 'gate: not allowed' && why(() => done(SIGNED, w5, WIRE, T9L)) === 'gate: not allowed'
    && is(audit(SIGNED, slip(w5, PAY, 'start', T9L, { kind: 'start', ref: WIRE }, 'wire-transfer')), 2, 'not allowed')
    && audit(SIGNED, done(SIGNED, start(SIGNED, w5, WIRE, T9), WIRE, '2026-11-22T11:00:00Z')).ok);
  test('ends: the end of a yes is signed', () => ([[YES, T9], [until, undefined], [until, T9L]] as [string, string | undefined][])
    .every(([sig, end]) => why(() => approve(SIGNED, W1, ANA, WIRE, T5, sig, end)) === 'gate: bad signature'));
  test('ends: an end is a time, null is none, and a no has none', () => ['', 'tomorrow', '2026-11-22', '2026-11-22T10:09:00z', 7, true, [], {}]
    .every((odd) => is(audit(ENDS, slip(e1, ANA, 'approve', T5, { kind: 'approval', ref: id, until: odd }, 'two')), 1, 'not a gate record'))
    && requests(ENDS, slip(e1, ANA, 'approve', T5, { kind: 'approval', ref: id, until: null }, 'two'))[0].until === undefined
    && audit(ENDS, slip(e1, ANA, 'deny', T5, { kind: 'denial', ref: id, until: 'tomorrow' }, 'two')).ok);
  test('ends: after the end the request waits and the same person may say yes again', () => {
    const [now, then, late] = [requests(ENDS, e3)[0], requests(ENDS, e3, 0, T9)[0], requests(ENDS, e3, 0, T9L)[0]];
    const again = approve(ENDS, e3, BEN, id, T9L, undefined, T9L);
    return now.status === 'allowed' && same(now, then) && same(now.until, [null, T9]) && late.status === 'waiting' && same(late.approvals, [ANA]) && late.until === undefined
      && why(() => approve(ENDS, e3, BEN, id, T9)) === 'gate: already decided' && why(() => approve(ENDS, e3, ANA, id, T9L)) === 'gate: already approved by this person'
      && status(ENDS, again, id) === 'allowed' && same(requests(ENDS, again)[0].until, [null, T9L]) && status(ENDS, start(ENDS, again, id, T9L), id) === 'started';
  });
  test('ends: a carry record holds them', () => {
    const next = carryOf(e3);
    return audit(ENDS, next).ok && same(requests(ENDS, next), requests(ENDS, e3)) && status(ENDS, start(ENDS, next, id, T9), id) === 'started' && why(() => start(ENDS, next, id, T9L)) === 'gate: not allowed'
      && [[], [T9], [null, null], [null, T9, null], [null, 'tomorrow'], [null, 7], { [BEN]: T9 }, T9, 0].every((odd) => is(audit(ENDS, carryOf(e3, { until: odd })), 0, 'carry record is not well formed'));
  });
  test('a no takes a yes back until the action starts', () => {
    const asked = request(ENDS, [], BOT, 'x', 'one', '2026-11-22T10:00:00Z'), rid = head(asked), yes = approve(ENDS, asked, ANA, rid, T5), begun = start(ENDS, yes, rid, T5);
    return [ANA, BEN].every((who) => {
      const no = deny(ENDS, yes, who, rid, T5);
      return status(ENDS, no, rid) === 'denied' && why(() => start(ENDS, no, rid, T5)) === 'gate: not allowed' && why(() => approve(ENDS, no, ANA, rid, T5)) === 'gate: already decided';
    }) && why(() => deny(ENDS, yes, BOT, rid, T5)) === 'gate: self approval'
      && [begun, done(ENDS, begun, rid, T5)].every((log) => why(() => deny(ENDS, log, ANA, rid, T5)) === 'gate: already decided');
  });
}

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
