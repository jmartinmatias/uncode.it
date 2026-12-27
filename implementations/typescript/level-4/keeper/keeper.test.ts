/**
 * keeper — Holdout Scenario Tests
 */
import { mkdtempSync, readFileSync, writeFileSync, existsSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { init, load, readRules, update, now, requests, pending, find, audit, request, answer, check, act, resolve, submit, slips, ingest, running, KeeperError, Outcome, Rules } from './index';
import { hostname } from 'node:os';
import { cpSync, readdirSync } from 'node:fs';
import { head } from '../../level-1/chain/index';
import { start as gateStart, request as gateRequest } from '../../level-3/gate/index';
import { rolloverCases } from './rollover.cases';
import { askersCases } from './askers.cases';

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
const why = (fn: () => unknown): string => { try { fn(); return 'accepted'; } catch (e) { return e instanceof KeeperError ? e.message : 'not a KeeperError: ' + (e as Error).message; } };
const FIXTURE = join(__dirname, '..', '..', '..', '..', 'specs', 'level-4', 'keeper');
// RFC 8032 test key 1: a published test key, not a secret.
const SK = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60';
const RULES: Rules = JSON.parse(readFileSync(join(FIXTURE, 'fixture-rules.json'), 'utf8'));
const T = [...Array(10).keys()].map((i) => `2026-11-22T10:00:0${i}Z`);
const fresh = (): string => { const p = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'log.json'); init(p); return p; };
// The child of the storage tests at the end of this file (7 Dec 2026): this file started again,
// with what to do in KEEPER_STORAGE_CHILD. It runs none of the tests. It saves `count` requests
// named save-<n> from `first` on, says TRY <n> before each and ACK <n> after each save has
// returned. With a moment 0..3 it kills itself during save number `die`: 0 before the temporary
// file is synced, 1 after it (before the rename), 2 after the rename (before the folder is
// synced), 3 after the folder is synced (before the save returns).
if (process.env.KEEPER_STORAGE_CHILD) {
  const [log, first, count, die, moment] = JSON.parse(process.env.KEEPER_STORAGE_CHILD) as [string, number, number, number, number];
  const fs = require('node:fs'), realSync = fs.fsyncSync;
  let n = first;
  fs.fsyncSync = (fd: number): void => {
    const at = fs.fstatSync(fd).isDirectory() ? 2 : 0;
    if (n === die && moment === at) process.kill(process.pid, 'SIGKILL');
    realSync(fd);
    if (n === die && moment === at + 1) process.kill(process.pid, 'SIGKILL');
  };
  for (; n < first + count; n++) {
    fs.writeSync(1, `TRY ${n}\n`);
    request(log, { notes: { approval: false } }, 'agent:a', `save-${n}`, 'notes', null);
    fs.writeSync(1, `ACK ${n}\n`);
  }
  process.exit(0);
}
const story = (p: string): [string, string] => {
  const note = request(p, RULES, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  act(p, RULES, note, (q) => ({ written: (q.data as { text: string }).text }), T[1]);
  const wire = request(p, RULES, 'agent:a', 'wire 9000', 'wires', { amount: 9000 }, T[2]);
  answer(p, RULES, 'approve', wire, 'person:ana', SK, T[3]);
  return [note, wire];
};

// (24 Dec 2026) The seal was made over the value as handed in, and the file holds what JSON writes of
// it: with one `undefined` in a result, the call was answered as done and the log never checked out again.
test('a value that JSON writes as another value is sealed as the file will hold it, and the log goes on', () => {
  const rules: Rules = { notes: { approval: false }, tested: { approval: false, check: true } } as unknown as Rules;
  const odd = { ok: true, error: undefined, rows: [1, undefined, { x: undefined }], zero: -0 };
  const want = JSON.stringify({ ok: true, rows: [1, null, {}], zero: 0 });
  const p = fresh();
  const asked = request(p, rules, 'agent:a', 'asked', 'notes', odd, T[0]);
  const same = JSON.stringify(find(p, rules, asked).data) === want;
  const done = act(p, rules, asked, () => odd, T[1]);
  const stuck = request(p, rules, 'agent:a', 'resolved', 'notes', null, T[2]);
  update(p, (log) => gateStart(rules, log, stuck, T[3]), undefined, rules);
  resolve(p, rules, stuck, 'person:b', { done: odd }, T[4]);
  const looked = request(p, rules, 'agent:a', 'checked', 'tested', null, T[5]);
  check(p, rules, looked, 'person:b', () => [true, odd], undefined, T[6]);
  const inbox = p + '.inbox';
  submit(inbox, 'agent:a', 'slip', 'notes', odd, T[7]);
  const took = ingest(p, rules, inbox, undefined, T[8]);
  request(p, rules, 'agent:a', 'and the log goes on', 'notes', null, T[9]);
  const results = JSON.stringify(load(p).map((l) => (l.entry as { detail: { result?: unknown } }).detail.result).filter((r) => r !== undefined));
  return same && done.ok && done.result === odd && took.taken.length === 1 && took.refused.length === 0 && audit(p, rules).ok
    && results === `[${want},{"resolved_by":"person:b","found":${want}}]`;
});
test('a change that adds such a value itself is refused, and the log stays as it was', () => {
  const p = fresh(), rules: Rules = { notes: { approval: false } } as unknown as Rules;
  request(p, rules, 'agent:a', 'x', 'notes', null, T[0]);
  const before = readFileSync(p, 'utf8');
  const said = why(() => update(p, (log) => gateRequest(rules, log, 'agent:a', 'y', 'notes', T[1], { a: undefined })));
  return said.includes('undefined cannot be kept in a log') && readFileSync(p, 'utf8') === before && audit(p, rules).ok;
});
test('a bigint result is recorded as done, with a note in its place', () => {
  const p = fresh(), rules: Rules = { notes: { approval: false } } as unknown as Rules;
  const id = request(p, rules, 'agent:a', 'x', 'notes', null, T[0]);
  const out = act(p, rules, id, () => ({ rows: 5n }), T[1]);
  return out.ok && find(p, rules, id).status === 'done' && readFileSync(p, 'utf8').includes('result_not_recorded') && audit(p, rules).ok;
});

// (24 Dec 2026) Only a death leaves a request started. Text no record takes did too: the effect had
// ended, its outcome could not be recorded, and act threw "the effect ran and its outcome is not recorded".
const actOnce = (effect: () => unknown, attempts = 1): [Outcome, string, unknown] => {
  const rules: Rules = { notes: { approval: false } } as unknown as Rules, p = fresh();
  const id = request(p, rules, 'agent:a', 'x', 'notes', null, T[0]);
  const out = act(p, rules, id, effect, T[1], { attempts }) as Outcome;
  const last = load(p).slice(-1)[0].entry as { detail: { result?: unknown; reason?: unknown } };
  return [out, find(p, rules, id).status, last.detail.result ?? last.detail.reason];
};
test('a failure told in text that is cut inside an emoji is recorded as failed', () => {
  const long = (): never => { throw new Error('a'.repeat(299) + '\u{1F600} and more'); };
  const twice = (): never => { throw new Error('a'.repeat(269) + '\u{1F600}'.repeat(20)); };
  const [one, status, reason] = actOnce(long), [two, status2, reason2] = actOnce(twice, 2);
  return !one.ok && status === 'failed' && reason === 'a'.repeat(299) && !two.ok && status2 === 'failed' && reason2 === 'a'.repeat(269) + ' (after 2 attempts)';
});
test('a thrown value with half a character in it, or that cannot be read as text, is recorded as failed', () =>
  actOnce(() => { throw new Error('no file \ud83d'); }).slice(1).join() === 'failed,no file \ufffd'
  && actOnce(() => { throw Object.create(null); }).slice(1).join() === 'failed,failed');
test('a result with half a character in it is recorded as done, with a note in its place', () => {
  const [out, status, kept] = actOnce(() => ({ title: 'hi \u{1F600}'.slice(0, 4) }));
  return out.ok && status === 'done' && JSON.stringify(kept) === '{"result_not_recorded":"text that is not valid Unicode cannot be kept in a log"}';
});

test('the shared fixture is what this language writes', () => {
  const p = fresh(); story(p);
  return JSON.stringify(JSON.parse(readFileSync(p, 'utf8'))) === JSON.stringify(JSON.parse(readFileSync(join(FIXTURE, 'fixture-log.json'), 'utf8')));
});
test('a log written by another language is read, checked and continued', () => {
  const p = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'log.json');
  copyFileSync(join(FIXTURE, 'fixture-log.json'), p);
  const wire = pending(p, RULES)[0];
  return audit(p, RULES).ok && wire.status === 'allowed' && wire.approvals.join() === 'person:ana' &&
    act(p, RULES, wire.id, (q) => ({ sent: (q.data as { amount: number }).amount }), T[4]).ok &&
    head(load(p)) === readFileSync(join(FIXTURE, 'fixture-head-after-act.txt'), 'utf8').trim() && audit(p, RULES).ok;
});
test('init never starts a log over', () => why(() => init(fresh())).includes('never started over (openLog goes on with it)'));
test('requests, pending and find', () => {
  const p = fresh(); const [, wire] = story(p);
  return requests(p, RULES).map((q) => q.status).join() === 'done,allowed' && pending(p, RULES).length === 1 && find(p, RULES, wire.slice(0, 8)).what === 'wire 9000' &&
    ['', wire.slice(0, 5), 'zzzzzzzz'].every((bad) => why(() => find(p, RULES, bad)).includes('request starts with'));
});
test('act runs the effect once, with start on disk first', () => {
  const p = fresh(); const calls: string[] = [];
  const rid = request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  const out = act(p, RULES, rid, () => { calls.push(find(p, RULES, rid).status); return 'ok'; }, T[1]);
  return out.ok && calls.join() === 'started' && why(() => act(p, RULES, rid, () => calls.push('again'), T[2])).includes('done, not allowed') && calls.length === 1;
});
test('an effect that fails is recorded and final', () => {
  const p = fresh(); const rid = request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  const out = act(p, RULES, rid, (): unknown => { throw new Error('disk full'); }, T[1]);
  return !out.ok && out.reason === 'disk full' && find(p, RULES, rid).status === 'failed' && audit(p, RULES).ok &&
    why(() => act(p, RULES, rid, () => 1, T[2])).includes('failed, not allowed');
});
test('a request left started is never run again, and a person resolves it', () => {
  const p = fresh(); const rid = request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  update(p, (log) => require('../../level-3/gate/index').start(RULES, log, rid, T[1])); // as if the process died after start
  let ran = false;
  return why(() => act(p, RULES, rid, () => { ran = true; }, T[2])).includes('will not be run again') && !ran &&
    resolve(p, RULES, rid, 'person:ops', { done: 'the note is there' }, T[3]).status === 'done' &&
    why(() => resolve(p, RULES, rid, 'person:ops', { failed: 'x' }, T[4])).includes('only a started one') && audit(p, RULES).ok;
});
test('waiting and denied requests are not run; a wrong or missing key is refused', () => {
  const p = fresh(); const wire = request(p, RULES, 'agent:a', 'wire 9000', 'wires', null, T[0]);
  return why(() => act(p, RULES, wire, () => 1, T[1])).includes('waiting, not allowed') &&
    why(() => answer(p, RULES, 'approve', wire, 'person:ana', undefined, T[1])).includes('bad signature') &&
    why(() => answer(p, RULES, 'approve', wire, 'person:ana', '11'.repeat(32), T[1])).includes('bad signature') &&
    why(() => answer(p, RULES, 'approve', wire, 'person:ana', 'nope', T[1])).includes('not a signing key') &&
    answer(p, RULES, 'deny', wire, 'person:ana', SK, T[1]).status === 'denied' && why(() => act(p, RULES, wire, () => 1, T[2])).includes('denied, not allowed');
});
test('a refused change saves nothing and leaves no lock', () => {
  const p = fresh(); const before = readFileSync(p, 'utf8');
  return why(() => request(p, RULES, 'agent:a', 'x', 'made-up', null, T[0])).includes('unknown rule') && readFileSync(p, 'utf8') === before && !existsSync(p + '.lock');
});
test('the clock never goes backwards', () => {
  const p = fresh();
  request(p, RULES, 'agent:a', 'one', 'notes', null, '2026-11-22T10:00:09Z'); request(p, RULES, 'agent:a', 'two', 'notes', null, '2026-11-22T09:00:00Z');
  return load(p).map((l) => (l.entry as { when: string }).when).join() === '2026-11-22T10:00:09Z,2026-11-22T10:00:09Z' && /^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(now([]));
});
test('tampering with the file is found', () => {
  const p = fresh(); story(p); const good = readFileSync(p, 'utf8');
  writeFileSync(p, good.replace('wire 9000', 'wire 90')); const edited = audit(p, RULES).reason.includes('broken link');
  const data = JSON.parse(good); data.log.pop(); writeFileSync(p, JSON.stringify(data)); const cut = audit(p, RULES).reason.includes('cut');
  const refused = why(() => request(p, RULES, 'agent:a', 'x', 'notes', null, T[9])).includes('cut');
  writeFileSync(p, 'not json'); const junk = !audit(p, RULES).ok;
  writeFileSync(p, '{"log": [1], "head": "x"}'); const shape = !audit(p, RULES).ok;
  return edited && cut && refused && junk && shape;
});
test('a stale lock is reported, not broken', () => {
  const p = fresh(); writeFileSync(p + '.lock', '');
  return why(() => update(p, (log) => log, 200)).includes('locked by another writer') && existsSync(p + '.lock');
});

// ---- slips
test('slips written by another language are taken in and give the shared head', () => {
  const p = fresh(); const inbox = join(mkdtempSync(join(tmpdir(), 'inbox-')), 'inbox');
  cpSync(join(FIXTURE, 'fixture-inbox'), inbox, { recursive: true });
  const report = ingest(p, RULES, inbox, undefined, T[5]);
  return report.taken.length === 2 && report.refused.length === 0 && readdirSync(inbox).length === 0 &&
    head(load(p)) === readFileSync(join(FIXTURE, 'fixture-slips-head.txt'), 'utf8').trim() && audit(p, RULES).ok &&
    requests(p, RULES).map((q) => q.status).sort().join() === 'allowed,waiting';
});
test('this language writes the same slip files', () => {
  const inbox = join(mkdtempSync(join(tmpdir(), 'inbox-')), 'inbox');
  submit(inbox, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]); submit(inbox, 'agent:b', 'wire 9000', 'wires', { amount: 9000 }, T[1]);
  submit(inbox, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  return readdirSync(inbox).sort().join() === readdirSync(join(FIXTURE, 'fixture-inbox')).sort().join() && slips(inbox).every((s) => 'slip' in s);
});
test('a slip is not taken twice, and bad slips are refused with the reason', () => {
  const p = fresh(); const inbox = join(mkdtempSync(join(tmpdir(), 'inbox-')), 'inbox');
  const a = submit(inbox, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  const first = ingest(p, RULES, inbox, undefined, T[5]);
  submit(inbox, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  const again = ingest(p, RULES, inbox, undefined, T[6]);
  submit(inbox, 'agent:a', 'x', 'made-up', null, T[2]);
  const edited = submit(inbox, 'agent:a', 'wire 1', 'wires', { amount: 1 }, T[3]);
  writeFileSync(join(inbox, edited.slice(0, 16) + '.json'), JSON.stringify({ who: 'agent:a', what: 'wire 1', rule: 'wires', data: { amount: 1000000 }, asked_at: T[3] }));
  writeFileSync(join(inbox, 'junk.json'), 'not json');
  submit(inbox, 'agent:c', 'write a note', 'notes', null, T[4]);
  const mixed = ingest(p, RULES, inbox, (s) => (s.who === 'agent:c' ? 'not today' : null), T[7]);
  const reasons = mixed.refused.map((r) => r.reason).join(' | ');
  return first.taken.length === 1 && first.taken[0].slip === a && again.known === 1 && again.taken.length === 0 && load(p).length === 1 &&
    mixed.taken.length === 0 && mixed.refused.length === 4 && reasons.includes('unknown rule') && reasons.includes('edited') && reasons.includes('not a slip') && reasons.includes('not today') &&
    readdirSync(inbox).every((n) => n.endsWith('.refused.json'));
});
test('a slip needs who, what and rule; ingest leaves a bad log alone', () => {
  const inbox = join(mkdtempSync(join(tmpdir(), 'inbox-')), 'inbox'); const bad = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'bad.json');
  submit(inbox, 'agent:a', 'write a note', 'notes', null, T[0]); writeFileSync(bad, '{"log": [], "head": "x"}');
  return why(() => submit(inbox, '', 'x', 'notes')).includes('a slip needs') && why(() => submit(inbox, 'agent:a', 'x', '')).includes('a slip needs') &&
    why(() => ingest(bad, RULES, inbox, undefined, T[5])).includes('cut') && readdirSync(inbox).length === 1 && slips(join(inbox, 'nowhere')).length === 0;
});

const CHECK_RULES: Rules = JSON.parse(readFileSync(join(FIXTURE, 'fixture-check-rules.json'), 'utf8'));
test('check then approve gives the shared head', () => {
  const p = fresh(); const rid = request(p, CHECK_RULES, 'agent:a', 'close a task', 'closes', { check: 'exit 0' }, T[0]);
  const early = why(() => answer(p, CHECK_RULES, 'approve', rid, 'person:ana', SK, T[1])).includes('not checked');
  const q = check(p, CHECK_RULES, rid, 'person:ana', () => [true, { command: 'exit 0', exit: 0 }], SK, T[1]);
  return early && q.checked === true && q.status === 'waiting' && answer(p, CHECK_RULES, 'approve', rid, 'person:ana', SK, T[2]).status === 'allowed' &&
    head(load(p)) === readFileSync(join(FIXTURE, 'fixture-check-head.txt'), 'utf8').trim() && audit(p, CHECK_RULES).ok;
});
test('a failed check blocks approval until one passes', () => {
  const p = fresh(); const rid = request(p, CHECK_RULES, 'agent:a', 'close a task', 'closes', null, T[0]);
  return check(p, CHECK_RULES, rid, 'person:ana', () => [false, '13 lines'], SK, T[1]).checked === false &&
    why(() => answer(p, CHECK_RULES, 'approve', rid, 'person:ana', SK, T[2])).includes('not checked') &&
    check(p, CHECK_RULES, rid, 'person:ana', () => [true, '0 lines'], SK, T[3]).checked === true &&
    answer(p, CHECK_RULES, 'approve', rid, 'person:ana', SK, T[4]).status === 'allowed';
});
test('only true is a check that passed', () => {
  // a checker that gives back a text, a count or nothing has not said that it passed
  const p = fresh(); const rid = request(p, CHECK_RULES, 'agent:a', 'close a task', 'closes', null, T[0]);
  return ['no', 'failed', 1, [false], { exit: 1 }, null].every((said) => check(p, CHECK_RULES, rid, 'person:ana', () => [said as unknown as boolean, 'x'], SK, T[1]).checked === false)
    && why(() => answer(p, CHECK_RULES, 'approve', rid, 'person:ana', SK, T[2])).includes('not checked');
});
test('who may check, and only signed', () => {
  const p = fresh(); const rid = request(p, CHECK_RULES, 'agent:a', 'close a task', 'closes', null, T[0]);
  const tries: [string, string | undefined, string][] = [['agent:a', SK, 'self check'], ['person:eve', SK, 'not a checker'], ['person:ana', undefined, 'bad signature'],
    ['person:ana', '11'.repeat(32), 'bad signature'], ['person:ana', 'nope', 'not a signing key']];
  return tries.every(([who, secret, word]) => why(() => check(p, CHECK_RULES, rid, who, () => [true, null], secret, T[1])).includes(word)) && load(p).length === 1;
});


// ---- Rules proved in Lean (proofs/lean/Uncode/Level4.lean, keeper) ----
// The rules are proved on small models; these tests check this code against them.
const whens = (p: string): string[] => load(p).map((l) => (l.entry as { when: string }).when);
const slipIds = (p: string): string[] => load(p).map((l) => (l.entry as { detail: { data?: { slip?: string } | null } }).detail.data?.slip).filter((x): x is string => typeof x === 'string');

// keeper_now_never_before_the_last_record, keeper_times_never_go_back, keeper_now_is_the_clock_when_it_runs_forward
test('rule: times never go back, whatever the clock says', () => {
  const p = fresh();
  [T[3], T[1], T[5], T[0], T[5], T[2], T[9]].forEach((at, i) => request(p, RULES, 'agent:a', `note ${i}`, 'notes', null, at));
  return whens(p).join() === [T[3], T[3], T[5], T[5], T[5], T[5], T[9]].join() && audit(p, RULES).ok;
});

// keeper_ingest_only_appends, keeper_ingest_takes_every_slip, keeper_ingest_adds_nothing_else,
// keeper_ingest_takes_no_slip_twice, keeper_ingest_again_changes_nothing
test('rule: ingest takes every slip once and only appends', () => {
  const p = fresh(); const inbox = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'inbox');
  request(p, RULES, 'agent:a', 'first', 'notes', null, T[0]);
  const before = JSON.stringify(load(p));
  const ids = [0, 1, 2, 3, 4].map((i) => submit(inbox, 'agent:b', `ask ${i}`, 'notes', { n: i }, T[1]));
  submit(inbox, 'agent:b', 'ask 2', 'notes', { n: 2 }, T[1]);
  const report = ingest(p, RULES, inbox, undefined, T[2]);
  const after = JSON.stringify(load(p));
  const prefix = JSON.stringify(load(p).slice(0, 1)) === before;
  [0, 1, 2, 3, 4].forEach((i) => submit(inbox, 'agent:b', `ask ${i}`, 'notes', { n: i }, T[1]));
  const again = ingest(p, RULES, inbox, undefined, T[3]);
  return prefix && report.taken.length === 5 && slipIds(p).sort().join() === [...ids].sort().join() &&
    JSON.stringify(load(p)) === after && again.known === 5 && again.taken.length === 0 && again.refused.length === 0;
});

// keeper_ingest_in_pieces
test('rule: slips can arrive in pieces', () => {
  const run = (pieces: number[][]): string => {
    const p = fresh();
    for (const piece of pieces) {
      const inbox = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'inbox');
      for (const i of piece) submit(inbox, 'agent:b', `ask ${i}`, 'notes', { n: i }, T[1]);
      ingest(p, RULES, inbox, undefined, T[2]);
    }
    return slipIds(p).sort().join();
  };
  const all = run([[0, 1, 2, 3]]);
  return all === run([[0, 1], [2, 3]]) && all === run([[0, 1, 2], [1, 2, 3]]);
});

// Found by reading: a second ingest that finds a slip already taken, and its file already removed
// by the first, crashed. Here the second keeper runs in the middle of the first.
test('two keepers on one inbox do not trip over each other', () => {
  const p = fresh(); const inbox = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'inbox');
  [0, 1, 2].forEach((i) => submit(inbox, 'agent:b', `ask ${i}`, 'notes', { n: i }, T[1]));
  let inner: ReturnType<typeof ingest> | undefined;
  const outer = ingest(p, RULES, inbox, () => { if (!inner) inner = ingest(p, RULES, inbox, undefined, T[2]); return null; }, T[3]);
  return inner!.taken.length === 3 && outer.taken.length === 0 && outer.refused.length === 0 && outer.known === 3 &&
    slipIds(p).length === 3 && audit(p, RULES).ok;
});

// keeper_effect_runs_at_most_once, keeper_started_is_not_run_again, keeper_a_death_leaves_it_started,
// keeper_done_means_the_effect_ran. A process that died is a request left started: here "start" is written by hand.
test('rule: the effect runs at most once', () => {
  const p = fresh(); let runs = 0;
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const first = act(p, RULES, rid, () => { runs++; return 1; }, T[1]);
  const again = [1, 2, 3].map(() => why(() => act(p, RULES, rid, () => { runs++; return 1; }, T[2])));
  const left = request(p, RULES, 'agent:a', 'other', 'notes', null, T[3]);
  update(p, (log) => gateStart(RULES, log, left, T[4]));
  const stuck = why(() => act(p, RULES, left, () => { runs++; return 1; }, T[5]));
  const resolved = resolve(p, RULES, left, 'person:ana', { done: 'it was sent' }, T[6]).status;
  return first.ok && runs === 1 && again.every((m) => m.includes('not allowed')) && stuck.includes('will not be run again') && resolved === 'done';
});

// Found by reading: the effect ran and succeeded, its result could not be written to the log,
// and the request stayed "started" as if the process had died.
// keeper_only_a_death_leaves_it_started
test('a result that cannot be recorded does not leave the request started', () => {
  const p = fresh();
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const out = act(p, RULES, rid, () => () => 1, T[1]);
  return out.ok && find(p, RULES, rid).status === 'done' && audit(p, RULES).ok;
});

// Found by reading: a folder that does not exist was reported as "locked by another writer", after the full wait.
test('a log that cannot be locked says why, at once', () => {
  const missing = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'no-such-folder', 'log.json');
  const began = Date.now();
  const reason = why(() => update(missing, (log) => log, 2000));
  return !reason.includes('locked by another writer') && !reason.startsWith('not a KeeperError') && reason !== 'accepted' && Date.now() - began < 1000;
});

// ---- acting with several tries (keeper_tries_stay_within_the_limit and the three rules beside it) ----
const flaky = (failTimes: number, calls: number[]) => (): unknown => { calls.push(1); if (calls.length <= failTimes) throw new Error(`try ${calls.length} failed`); return { sent: calls.length }; };

// keeper_tries_stay_within_the_limit, keeper_first_success_ends_the_tries
test('rule: tries stay within the limit, and the first success ends them', () => {
  const p = fresh();
  const cases: [number, number, number, boolean][] = [[0, 3, 1, true], [2, 3, 3, true], [5, 3, 3, false], [5, 1, 1, false]];
  return cases.every(([failTimes, attempts, wantCalls, wantOk]) => {
    const calls: number[] = [];
    const rid = request(p, RULES, 'agent:a', `note ${failTimes} ${attempts}`, 'notes', null);
    const out = act(p, RULES, rid, flaky(failTimes, calls), undefined, { attempts });
    const again = why(() => act(p, RULES, rid, flaky(0, calls), undefined, { attempts: 9 }));
    return calls.length === wantCalls && out.ok === wantOk && again !== 'accepted' &&
      find(p, RULES, rid).status === (wantOk ? 'done' : 'failed');
  }) && audit(p, RULES).ok;
});

// keeper_failed_means_every_try_failed
test('rule: failed means every try failed, and the log says how many', () => {
  const p = fresh(); const calls: number[] = [];
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const out = act(p, RULES, rid, flaky(9, calls), T[1], { attempts: 4 });
  return JSON.stringify(out) === '{"ok":false,"reason":"try 4 failed (after 4 attempts)","attempts":4}' && calls.length === 4 && find(p, RULES, rid).status === 'failed';
});

// keeper_one_try_is_act: the same log, to the last stamp, with one try asked for and with none.
test('rule: one try is act as it was', () => {
  const heads = [undefined, { attempts: 1 }, { attempts: 0 }, { attempts: -3 }, { attempts: NaN }, { attempts: 1.9 }, {}].map((tries) => {
    const p = fresh(); const calls: number[] = [];
    const a = request(p, RULES, 'agent:a', 'works', 'notes', null, T[0]);
    const first = act(p, RULES, a, flaky(0, calls), T[1], tries);
    const b = request(p, RULES, 'agent:a', 'fails', 'notes', null, T[2]);
    const second = act(p, RULES, b, flaky(9, calls), T[3], tries);
    if (JSON.stringify(first) !== '{"ok":true,"result":{"sent":1}}' || JSON.stringify(second) !== '{"ok":false,"reason":"try 2 failed"}' || calls.length !== 2) return 'wrong';
    return head(load(p));
  });
  return heads[0] !== 'wrong' && heads.every((h) => h === heads[0]);
});

test('the wait between tries is kept', () => {
  const p = fresh(); const calls: number[] = [];
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null);
  const began = Date.now();
  const out = act(p, RULES, rid, flaky(2, calls), undefined, { attempts: 3, waitMs: 40 });
  return out.ok && out.attempts === 3 && Date.now() - began >= 75;
});

// Found by reading: act does not wait. An effect that hands back a promise was recorded as done at
// once, with nothing as its result, and a later rejection was lost.
async function asyncEffects(): Promise<void> {
  const check2 = async (name: string, fn: () => Promise<boolean>) => {
    try { if (await fn()) { console.log(`✅ ${name}`); passed++; } else { console.log(`❌ ${name}`); failed++; } }
    catch (e) { console.log(`❌ ${name} — ${(e as Error).message}`); failed++; }
  };
  await check2('an effect that hands back a promise is waited for: done when it resolves', async () => {
    const p = fresh();
    const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
    const pending2 = act(p, RULES, rid, async () => { await new Promise((r) => setTimeout(r, 20)); return { sent: 1 }; }, T[1]);
    const during = find(p, RULES, rid).status;
    const out = await pending2;
    return during === 'started' && out.ok && JSON.stringify(out.result) === '{"sent":1}' && find(p, RULES, rid).status === 'done';
  });
  await check2('an effect that hands back a promise is tried again when it fails, within the limit', async () => {
    const p = fresh(); let calls = 0;
    const effect = async () => { calls++; await new Promise((r) => setTimeout(r, 5)); if (calls < 3) throw new Error(`try ${calls} failed`); return { sent: calls }; };
    const a = request(p, RULES, 'agent:a', 'works on the third', 'notes', null, T[0]);
    const first = await act(p, RULES, a, effect, T[1], { attempts: 3 });
    calls = -9;
    const b = request(p, RULES, 'agent:a', 'never works', 'notes', null, T[2]);
    let made = 0;
    const second = await act(p, RULES, b, async () => { made++; throw new Error('no route'); }, T[3], { attempts: 2 });
    return first.ok && first.attempts === 3 && find(p, RULES, a).status === 'done' &&
      !second.ok && second.reason === 'no route (after 2 attempts)' && made === 2 && find(p, RULES, b).status === 'failed';
  });
  await check2('an effect whose promise rejects is recorded as failed', async () => {
    const p = fresh();
    const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
    const out = await act(p, RULES, rid, async () => { throw new Error('no route'); }, T[1]);
    return !out.ok && out.reason === 'no route' && find(p, RULES, rid).status === 'failed';
  });
}

// Found by the third outside use (25 Nov 2026)
import { openLog } from './index';
import { hostname as hostName } from 'node:os';
import { spawnSync } from 'node:child_process';
test('openLog creates once, never replaces, and leaves nothing beside the log', () => {
  const p = fresh();
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const again = openLog(p);
  const kept = requests(p, RULES).map((q) => q.id).join() === rid;
  const refused = why(() => init(p)).includes('never started over');
  const made = openLog(p + '.fresh') && load(p + '.fresh').length === 0;
  writeFileSync(p + '.bad', 'not a log');
  const bad = why(() => openLog(p + '.bad')).includes('cannot read a log') && readFileSync(p + '.bad', 'utf8') === 'not a log';
  const beside = readdirSync(join(p, '..')).sort().join();
  return !again && kept && refused && made && bad && beside === 'log.json,log.json.bad,log.json.fresh';
});
// Until 24 Dec 2026 a byte that is not text was read as U+FFFD, so a log written with that character
// and then damaged still checked out.
test('a log with bytes that are not text is not read', () => {
  const p = fresh();
  request(p, RULES, 'agent:a', 'odd \ufffd here', 'notes', null, T[0]);
  const good = readFileSync(p), at = good.indexOf(Buffer.from('\ufffd'));
  writeFileSync(p, Buffer.concat([good.subarray(0, at), Buffer.from([0xff]), good.subarray(at + 3)]));
  return at > 0 && why(() => load(p)).includes('cannot read a log') && !audit(p, RULES).ok;
});
// running was untested in every language until 29 Nov 2026.
test('running is true only while a live process carries the request out', () => {
  const p = fresh(); const rid = request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  const marker = `${p}.running.${rid.slice(0, 16)}`;
  const before = running(p, rid);
  let during: boolean | null = null;
  act(p, RULES, rid, () => { during = running(p, rid); return 'ok'; }, T[1]);
  const after = running(p, rid);
  const dead = spawnSync(process.execPath, ['-e', '']).pid;
  writeFileSync(marker, JSON.stringify({ pid: dead, host: hostname(), at: T[2] }));
  const deadSays = running(p, rid);
  const deadLeft = existsSync(marker);
  writeFileSync(marker, JSON.stringify({ pid: 12345, host: 'another-machine.invalid', at: T[2] }));
  return before === false && during === true && after === false && deadSays === false && !deadLeft
    && running(p, rid) === null && existsSync(marker);
});
test('a lock says who holds it, in the words the Python keeper reads', () => {
  const p = fresh();
  let seen = '';
  update(p, (log) => { seen = readFileSync(p + '.lock', 'utf8'); return log; });
  const owner = JSON.parse(seen);
  if (owner.pid !== process.pid || owner.host !== hostName() || !/Z$/.test(owner.at) || existsSync(p + '.lock')) return false;
  // A lock left by this language is recognised by the Python keeper as left by a dead writer.
  const dead = spawnSync(process.execPath, ['-e', '']).pid;
  writeFileSync(p + '.lock', JSON.stringify({ pid: dead, host: hostName(), at: T[0] }));
  const py = join(__dirname, '..', '..', '..', 'python', 'level-4', 'keeper', '__init__.py');
  const code = 'import importlib.util,sys\ns=importlib.util.spec_from_file_location("k",sys.argv[1]);k=importlib.util.module_from_spec(s);s.loader.exec_module(k)\nprint(k.lock_owner(sys.argv[2])["alive"], k.clear_dead_lock(sys.argv[2]))';
  const out = spawnSync('python3', ['-B', '-c', code, py, p], { encoding: 'utf8' });
  return out.stdout.trim() === 'False True' && !existsSync(p + '.lock');
});

import { lockOwner, clearDeadLock } from './index';
test('a lock left by a dead writer is reported at once and can be cleared; one that may be alive never is', () => {
  const p = fresh();
  const dead = spawnSync(process.execPath, ['-e', '']).pid as number;
  writeFileSync(p + '.lock', JSON.stringify({ pid: dead, host: hostName(), at: T[0] }));
  const began = Date.now();
  const said = why(() => request(p, RULES, 'agent:a', 'note', 'notes', null));
  const atOnce = said.includes('locked by another writer') && said.includes('no longer running') && Date.now() - began < 2000 && existsSync(p + '.lock');
  const cleared = lockOwner(p)?.alive === false && clearDeadLock(p) && !clearDeadLock(p) && !!request(p, RULES, 'agent:a', 'note', 'notes', null);
  let kept = true;
  for (const holder of ['', JSON.stringify({ pid: process.pid, host: hostName() }), JSON.stringify({ pid: dead, host: 'another-machine' }), '{"pid":"7","host":3}']) {
    writeFileSync(p + '.lock', holder);
    kept = kept && !clearDeadLock(p) && existsSync(p + '.lock') && why(() => update(p, (log) => log, 200)).includes('locked by another writer; if none is running');
  }
  return atOnce && cleared && kept;
});
test('resolve takes exactly one of done and failed', () => {
  const p = fresh();
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  update(p, (log) => gateStart(RULES, log, rid, T[1]));
  const before = readFileSync(p, 'utf8');
  const hows = [{ done: 'seen at the bank', failed: 'it never landed' }, {}, { done: undefined }, { failed: undefined }] as { done: unknown }[];
  return hows.every((how) => why(() => resolve(p, RULES, rid, 'person:ops', how)).includes('say how it ended')) && readFileSync(p, 'utf8') === before;
});
test('whoever asked cannot resolve its own request', () => {
  const p = fresh();
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  update(p, (log) => gateStart(RULES, log, rid, T[1]));
  const self = why(() => resolve(p, RULES, rid, 'agent:a', { failed: 'it did not land' }));
  return self.includes('self resolve') && find(p, RULES, rid).status === 'started' && resolve(p, RULES, rid, 'person:ops', { failed: 'it did not land' }).status === 'failed';
});
test('the start of an id that fits two requests names neither', () => {
  // the data 3015666 was searched for (a few seconds of tries), so that both ids start with fbcf12;
  // whoever asks picks the data, so a start of 6 characters must never pick one of them
  const p = fresh();
  const first = request(p, RULES, 'agent:a', 'note', 'notes', { n: 0 }, T[0]), second = request(p, RULES, 'agent:a', 'note', 'notes', { n: 3015666 }, T[1]);
  if (first.slice(0, 6) !== 'fbcf12' || second.slice(0, 6) !== 'fbcf12' || first.slice(0, 7) === second.slice(0, 7)) return false;
  const before = readFileSync(p, 'utf8'), start = first.slice(0, 6), twice = 'more than one request starts with';
  return why(() => find(p, RULES, start)).includes(twice) && why(() => act(p, RULES, start, () => 'ran', T[2])).includes(twice) && readFileSync(p, 'utf8') === before
    && [first, second].every((id) => find(p, RULES, id.slice(0, 7)).id === id);
});

import { symlinkSync, lstatSync, mkdirSync } from 'node:fs';
// Added 29 Nov 2026: an inbox writer (an agent) who put a link at the name of a refused note, or of a
// slip about to be written, had the keeper's owner's file it pointed to overwritten.
test('links in the inbox are not written through or read', () => {
  const dir = mkdtempSync(join(tmpdir(), 'links-'));
  const victim = join(dir, 'victim.txt');
  writeFileSync(victim, "the owner's file\n");
  const inbox = join(dir, 'inbox'); mkdirSync(inbox);
  const p = join(dir, 'log.json'); init(p);
  writeFileSync(join(inbox, 'aaaa.json'), 'not a slip');
  symlinkSync(victim, join(inbox, 'aaaa.refused.json'));
  symlinkSync(victim, join(inbox, 'bbbb.json'));
  const report = ingest(p, RULES, inbox);
  const untouched1 = readFileSync(victim, 'utf8') === "the owner's file\n";
  const noteIsFile = !lstatSync(join(inbox, 'aaaa.refused.json')).isSymbolicLink();
  const sid = submit(join(dir, 'probe'), 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  symlinkSync(victim, join(inbox, sid.slice(0, 16) + '.json'));
  const again = submit(inbox, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  return untouched1 && noteIsFile && report.refused.length === 1 && again === sid
    && readFileSync(victim, 'utf8') === "the owner's file\n" && !lstatSync(join(inbox, sid.slice(0, 16) + '.json')).isSymbolicLink();
});


// Added 29 Nov 2026: the save went through a fixed <log>.tmp, so a link put there by someone who could
// write to the log's folder had the file it pointed to overwritten.
test('a save does not write through a link at the old temporary name', () => {
  const p = fresh();
  const victim = join(mkdtempSync(join(tmpdir(), 'victim-')), 'victim.txt');
  writeFileSync(victim, "the owner's file\n");
  symlinkSync(victim, p + '.tmp');
  request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  return readFileSync(victim, 'utf8') === "the owner's file\n" && requests(p, RULES).length === 1;
});


// ---- 6 Dec 2026: the faults a review of the keeper reproduced, one test or more for each ----
import { createHash } from 'node:crypto';
import { chmodSync, readlinkSync, rmSync, statSync, fstatSync, unlinkSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { save } from './index';
import { hash as hashOf } from '../../level-0/hash/index';
// The keeper reaches the file system through this object, so a test can stand in for the disk.
// eslint-disable-next-line @typescript-eslint/no-require-imports
const disk = require('node:fs');
const beside = (p: string): string => readdirSync(join(p, '..')).sort().join();
const nsHere = (): string => { try { return readlinkSync('/proc/self/ns/pid'); } catch { return ''; } };
// The tag a writer's own file ends in: the same rule in the three languages.
const tagHere = (): string => createHash('sha256').update(hostName() + '\n' + nsHere()).digest('hex').slice(0, 8);
const deadPid = (): number => spawnSync(process.execPath, ['-e', '']).pid as number;
// An owner file as another live holder would have written it.
const otherOwner = (file: string, pid = process.pid, token = 'another-holder', ns = nsHere()): void =>
  writeFileSync(file, JSON.stringify({ pid, host: hostName(), at: T[0], ns, token }));
const deep = (levels: number): unknown => { let v: unknown = 1; for (let i = 0; i < levels; i++) v = [v]; return v; };
const BAD: [unknown, string][] = [[NaN, 'NaN or infinite'], [Infinity, 'NaN or infinite'], [-Infinity, 'NaN or infinite'],
  [2 ** 53, 'whole number beyond'], [-(2 ** 53), 'whole number beyond'], [1e300, 'whole number beyond'], [deep(101), 'nested more than 100']];

test('K1: a save writes every byte, however few the system takes at a time', () => {
  // Until 6 Dec 2026 writeSync was called once and its count not read: the cut-off file was renamed over the log.
  const p = fresh();
  request(p, RULES, 'agent:a', 'first', 'notes', null, T[0]);
  const realWrite = disk.writeSync;
  disk.writeSync = (fd: number, data: string | Buffer, off?: number, len?: number): number =>
    typeof data === 'string' ? realWrite(fd, data.slice(0, 7)) : realWrite(fd, data, off ?? 0, Math.min(len ?? data.length, 7));
  let said: string;
  try { said = why(() => request(p, RULES, 'agent:a', 'second', 'notes', null, T[1])); } finally { disk.writeSync = realWrite; }
  return said === 'accepted' && why(() => load(p)) === 'accepted' && load(p).length === 2 && audit(p, RULES).ok && beside(p) === 'log.json';
});
test('K1: when the disk takes no more, the old log stays and the error is a KeeperError', () => {
  const p = fresh();
  request(p, RULES, 'agent:a', 'first', 'notes', null, T[0]);
  const before = readFileSync(p, 'utf8'), realWrite = disk.writeSync, said: string[] = [];
  for (const full of ['takes part, then nothing', 'takes part, then says the disk is full']) {
    let calls = 0;
    disk.writeSync = (fd: number, data: string | Buffer, off?: number, len?: number): number => {
      if (fstatSync(fd).size === 0 && String(data).includes('"pid"')) return realWrite(fd, data, off, len); // the lock's owner: let it through
      if (calls++ === 0) return typeof data === 'string' ? realWrite(fd, data.slice(0, 40)) : realWrite(fd, data, off ?? 0, 40);
      if (full.endsWith('nothing')) return 0;
      throw Object.assign(new Error('ENOSPC: no space left on device, write'), { code: 'ENOSPC' });
    };
    try { said.push(why(() => request(p, RULES, 'agent:a', 'second', 'notes', null, T[1]))); } finally { disk.writeSync = realWrite; }
  }
  return said.every((m) => m.startsWith('keeper: cannot save')) && readFileSync(p, 'utf8') === before && beside(p) === 'log.json'
    && request(p, RULES, 'agent:a', 'second', 'notes', null, T[1]).length === 64;
});
test('K3: values another language cannot read are refused before anything is written', () => {
  // Until 6 Dec 2026 TypeScript wrote data nested deeper than Python reads, and took Python's large numbers for a cut log.
  const p = fresh(), c = fresh(), inbox = join(p, '..', 'inbox');
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  update(p, (log) => gateStart(RULES, log, rid, T[1]));
  const closes = request(c, CHECK_RULES, 'agent:a', 'close', 'closes', null, T[0]);
  const before = readFileSync(p, 'utf8') + readFileSync(c, 'utf8');
  let ok = true;
  for (const [bad, words] of BAD) {
    for (const value of [bad, { deep: [bad] }]) {
      const raw = words.startsWith('nested') ? deep(120) : value; // a stored record may be a little deeper: it wraps what the caller gave
      const said = [
        why(() => request(p, RULES, 'agent:a', 'note', 'notes', value, T[2])),
        why(() => resolve(p, RULES, rid, 'person:ops', { done: value }, T[2])),
        why(() => check(c, CHECK_RULES, closes, 'person:ana', () => [true, value], undefined, T[2])),
        why(() => submit(inbox, 'agent:a', 'note', 'notes', value, T[2])),
        why(() => update(p, (log) => [...log, { entry: { n: raw }, prev: head(log), seal: 'x' }])),
        why(() => save(p, [...load(p), { entry: { n: raw }, prev: head(load(p)), seal: 'x' }])),
      ];
      ok = ok && said.every((m) => m.startsWith('keeper: ') && m.includes(words));
    }
  }
  ok = ok && readFileSync(p, 'utf8') + readFileSync(c, 'utf8') === before && !existsSync(inbox) && beside(p) === 'log.json';
  for (const fine of [2 ** 53 - 1, -(2 ** 53 - 1), 1.5, 1e-7, deep(100)]) request(p, RULES, 'agent:a', 'note', 'notes', fine, T[3]);
  return ok && audit(p, RULES).ok;
});
test('K3: a result no log may hold is recorded as a note and the request is done', () => {
  const p = fresh();
  return BAD.every(([bad, words], n) => {
    const rid = request(p, RULES, 'agent:a', `note ${n}`, 'notes', null, T[0]);
    const out = act(p, RULES, rid, () => bad, T[1]);
    const detail = (load(p)[load(p).length - 1].entry as { detail: { result: { result_not_recorded: string } } }).detail;
    return out.ok && find(p, RULES, rid).status === 'done' && detail.result.result_not_recorded.includes(words);
  }) && audit(p, RULES).ok;
});
test('K3: a slip holding such a value is refused with a note', () => {
  const p = fresh(), inbox = join(p, '..', 'inbox'); mkdirSync(inbox);
  const texts: [string, string][] = [['NaN', 'not a slip'], ['Infinity', 'not a slip'], ['9007199254740993', 'whole number beyond'], ['1e300', 'whole number beyond'],
    ['['.repeat(150) + '1' + ']'.repeat(150), 'nested more than 100'], ['['.repeat(5000) + '1' + ']'.repeat(5000), 'nested more than 100']];
  texts.forEach(([text], n) => writeFileSync(join(inbox, String(n).padStart(16, '0') + '.json'), `{"who":"agent","what":"w","rule":"notes","data":${text},"asked_at":"${T[0]}"}`));
  const good = submit(inbox, 'agent:a', 'a good one', 'notes', { n: 2 ** 53 - 1 }, T[0]);
  const report = ingest(p, RULES, inbox, undefined, T[1]);
  return report.taken.map((t) => t.slip).join() === good && load(p).length === 1 && report.refused.length === texts.length
    && report.refused.every((r, n) => r.reason.includes(texts[n][1])) && readdirSync(inbox).every((name) => name.endsWith('.refused.json'));
});
test('K3: a log that already holds such a value is refused in plain words', () => {
  // A log Python wrote before 6 Dec 2026 can hold such a number. Until then this keeper called it cut.
  const p = fresh();
  request(p, RULES, 'agent:a', 'note', 'notes', { n: 1234567 }, T[0]);
  const good = readFileSync(p, 'utf8');
  let ok = true;
  for (const [text, words] of [['9007199254740993', 'record 0: a whole number beyond'], ['['.repeat(300) + '1' + ']'.repeat(300), 'record 0: data nested more than 100']]) {
    writeFileSync(p, good.replace('1234567', text));
    const before = readFileSync(p, 'utf8');
    const verdict = audit(p, RULES);
    ok = ok && why(() => load(p)).includes(words) && why(() => request(p, RULES, 'agent:a', 'another', 'notes', null, T[1])).includes(words)
      && !verdict.ok && verdict.reason.includes(words) && readFileSync(p, 'utf8') === before;
  }
  return ok;
});
test('K4 (a): an owner in another pid namespace is not judged and its lock is never cleared', () => {
  // Until 6 Dec 2026 the owner was host name and pid: two containers sharing a folder, with the
  // same host name, each took the other's live lock for a dead one and cleared it.
  if (!nsHere()) { console.log('   (skipped: this system does not say which pid namespace a process is in)'); return true; }
  const p = fresh(); const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const marker = `${p}.running.${rid.slice(0, 16)}`;
  otherOwner(p + '.lock', deadPid(), 'x', 'pid:[1]');
  otherOwner(marker, deadPid(), 'x', 'pid:[1]');
  const elsewhere = lockOwner(p)?.alive === null && !clearDeadLock(p) && existsSync(p + '.lock') && running(p, rid) === null && existsSync(marker)
    && why(() => update(p, (log) => log, 100)).includes('locked by another writer; if none is running');
  otherOwner(p + '.lock', deadPid()); // the same namespace as this process: judged by its pid, as before
  const here = lockOwner(p)?.alive === false && clearDeadLock(p);
  let seen = { ns: '?', token: '' };
  update(p, (log) => { seen = JSON.parse(readFileSync(p + '.lock', 'utf8')); return log; });
  return elsewhere && here && seen.ns === nsHere() && seen.token.length === 32;
});
test('a pid that is used again is not the process that held the lock', () => {
  // 24 Dec 2026: a container that is started again has the same host name, process 1 again and mostly
  // the same namespace number. The program that had died then counted as alive for as long as the
  // new one ran: its lock was never cleared and running() said its call was being run.
  if (!existsSync('/proc/self/stat')) { console.log('   (skipped: this system does not say when a process was started)'); return true; }
  const mine = readFileSync('/proc/self/stat', 'latin1').split(')').pop()!.trim().split(' ')[19];
  const p = fresh(); const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const lock = p + '.lock', marker = `${p}.running.${rid.slice(0, 16)}`;
  let seen = { start: '?' };
  update(p, (log) => { seen = JSON.parse(readFileSync(lock, 'utf8')); return log; });
  const owner = (file: string, more: object): void => writeFileSync(file, JSON.stringify({ pid: process.pid, host: hostName(), at: T[0], ns: nsHere(), token: 'x', ...more }));
  const live = [{ start: mine }, { start: '' }, { start: 7 }, {}].every((more) => { // this very process, or a record that does not say
    owner(lock, more);
    owner(marker, more);
    return lockOwner(p)?.alive === true && !clearDeadLock(p) && running(p, rid) === true;
  });
  owner(lock, { start: '1' });
  owner(marker, { start: '1' }); // an earlier process with this pid
  const gone = lockOwner(p)?.alive === false && running(p, rid) === false && !existsSync(marker)
    && why(() => request(p, RULES, 'agent:a', 'note', 'notes', null, T[1])).includes('no longer running') && clearDeadLock(p);
  request(p, RULES, 'agent:a', 'note', 'notes', null, T[1]);
  return seen.start === mine && live && gone;
});
test('K4 (b): a live process whose first thread has ended is not dead', () => {
  // Until 6 Dec 2026 the state of the first thread was read: it says Z, a zombie, while the other
  // threads of the process run, so a live writer's lock was cleared.
  if (!existsSync('/proc/self/task')) { console.log('   (skipped: no /proc here)'); return true; }
  const p = fresh();
  const code = 'import ctypes, os, sys, threading, time\ndef work():\n    time.sleep(60)\n    os._exit(0)\nthreading.Thread(target=work).start()\nctypes.CDLL(None).pthread_exit(None)\n';
  const child = spawn('python3', ['-c', code], { stdio: 'ignore' });
  if (!child.pid) { console.log('   (skipped: no python3 here)'); return true; }
  try {
    const state = (): string => { try { return readFileSync(`/proc/${child.pid}/stat`, 'latin1').split(')').pop()!.trim().split(' ')[0]; } catch { return ''; } };
    let waited = 0;
    while (state() !== 'Z' && waited++ < 2000) Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 5);
    if (state() !== 'Z') { console.log('   (skipped: the first thread did not end here)'); return true; }
    writeFileSync(p + '.lock', JSON.stringify({ pid: child.pid, host: hostName(), at: T[0] }));
    return lockOwner(p)?.alive === true && !clearDeadLock(p) && existsSync(p + '.lock');
  } finally {
    child.kill('SIGKILL');
  }
});
test('a lock left by a writer killed but not yet collected is dead, also without /proc', () => {
  // Until 24 Dec 2026 a zombie counted as alive on a system without /proc (a Mac), and every other
  // writer waited for ever. Node collects its own children, so the parent here is a shell that
  // becomes a sleep and never collects the child it started.
  if (!existsSync('/proc/self/stat') && !existsSync('/bin/ps')) { console.log('   (skipped: neither /proc nor ps here)'); return true; }
  const p = fresh(), told = p + '.pid';
  const parent = spawn('/bin/sh', ['-c', `sleep 0.1 & echo $! > "${told}"; exec sleep 30`], { stdio: 'ignore' });
  try {
    spawnSync('sleep', ['1']);
    otherOwner(p + '.lock', Number(readFileSync(told, 'utf8')));
    return lockOwner(p)?.alive === false && why(() => update(p, (log) => log, 100)).includes('no longer running')
      && clearDeadLock(p) && !existsSync(p + '.lock');
  } finally {
    parent.kill('SIGKILL');
  }
});
test('K4 (c): a writer whose lock was taken away saves nothing and leaves the other lock', () => {
  // Until 6 Dec 2026 a writer whose lock had been cleared or deleted while it was alive still renamed
  // its file over the log, and its release removed the lock of the writer after it.
  const p = fresh();
  const first = request(p, RULES, 'agent:a', 'first', 'notes', null, T[0]);
  const before = readFileSync(p, 'utf8');
  const said = why(() => update(p, (log) => {
    unlinkSync(p + '.lock');   // someone deleted the lock of this live writer ...
    otherOwner(p + '.lock');   // ... and another writer took it
    return gateStart(RULES, log, first, T[1]);
  }));
  return said.includes('was taken from this writer before it saved') && readFileSync(p, 'utf8') === before
    && JSON.parse(readFileSync(p + '.lock', 'utf8')).token === 'another-holder' && beside(p) === 'log.json,log.json.lock';
});
test('K5: two clearers cannot both take over a dead clearer\'s file', () => {
  // Until 6 Dec 2026 a clearer that found a dead clearer's file removed whatever stood at that name
  // and took it. This is the moment between its look and its removal: another clearer has taken
  // the dead one's place meanwhile.
  const p = fresh(), clearing = p + '.lock.clearing';
  otherOwner(p + '.lock', deadPid(), 'dead-writer');
  otherOwner(clearing, deadPid(), 'dead-clearer');
  const realRead = disk.readFileSync;
  let looked = 0;
  disk.readFileSync = (file: unknown, ...more: unknown[]): unknown => {
    const data = realRead(file, ...more);
    if (file === clearing && looked++ === 0) {
      unlinkSync(clearing);                                    // the other clearer removed the dead one's file ...
      otherOwner(clearing, process.pid, 'the-other-clearer');  // ... and made its own: it is at work now
    }
    return data;
  };
  let cleared: boolean;
  try { cleared = clearDeadLock(p); } finally { disk.readFileSync = realRead; }
  const kept = !cleared && looked > 0 && JSON.parse(readFileSync(clearing, 'utf8')).token === 'the-other-clearer'
    && JSON.parse(readFileSync(p + '.lock', 'utf8')).token === 'dead-writer' && beside(p) === 'log.json,log.json.lock,log.json.lock.clearing';
  otherOwner(clearing, deadPid(), 'dead-clearer'); // a clearer that is alone still takes a dead one's place
  return kept && clearDeadLock(p) && beside(p) === 'log.json';
});
test('K6: the sweep removes only files made on this host and namespace', () => {
  // Until 6 Dec 2026 the sweep judged `<log>.tmp.<pid>.<hex>` by the pid alone and deleted the
  // temporary file of a live writer on another machine; `<log>.new.*` was never swept.
  const p = fresh(), dead = deadPid(), tag = tagHere();
  const elsewhere = [`log.json.tmp.${dead}.abcdef12.00000000`, `log.json.lock.${dead}.abcdef12.00000000`, `log.json.tmp.${dead}.abcdef12`, 'log.json.running.bak', 'log.json.running.0123456789abcdef.x'];
  const ours = [`log.json.tmp.${dead}.abcdef12.${tag}`, `log.json.new.${dead}.abcdef12.${tag}`, `log.json.lock.${dead}.abcdef12.${tag}`, `log.json.running.0123456789abcdef.${dead}.abcdef12.${tag}`];
  const alive = `log.json.new.${process.pid}.abcdef12.${tag}`;
  for (const name of [...elsewhere, ...ours, alive]) writeFileSync(join(p, '..', name), '');
  const cleared = clearDeadLock(p); // there is no lock; the sweep ran
  const left = beside(p) === ['log.json', alive, ...elsewhere].sort().join();
  if (!left) console.log('   left: ' + beside(p));
  return !cleared && left;
});
test('K8: a folder at the name of a refused note skips that slip, and the rest are taken', () => {
  // Until 6 Dec 2026 this stopped ingest with a bare EISDIR before the good slips after it, and left
  // one more temporary file in the inbox on every run.
  const p = fresh(), inbox = join(p, '..', 'inbox');
  mkdirSync(join(inbox, '0000.refused.json', 'x'), { recursive: true });
  writeFileSync(join(inbox, '0000.json'), 'not json');
  const ids = [submit(inbox, 'agent:a', 'one', 'notes', null, T[0]), submit(inbox, 'agent:a', 'two', 'notes', null, T[0])];
  let ok = true;
  for (let run = 0; run < 2; run++) {
    let report: ReturnType<typeof ingest>;
    try { report = ingest(p, RULES, inbox, undefined, T[1]); } catch { return false; }
    ok = ok && report.skipped?.length === 1 && report.skipped[0].file === join(inbox, '0000.json') && report.skipped[0].reason.includes('could not be written')
      && report.skipped[0].reason.includes('not a slip') && report.refused.length === 0 && readdirSync(inbox).sort().join() === '0000.json,0000.refused.json';
  }
  return ok && requests(p, RULES).map((q) => (q.data as { slip: string }).slip).sort().join() === ids.sort().join();
});
test('K9: an outcome that cannot be saved at once is tried again for a minute', () => {
  // Until 6 Dec 2026 one wait of 5 seconds: a writer that held the lock longer left the request
  // started with the acting process alive. The clock here moves only when the keeper waits.
  const p = fresh(); const rid = request(p, RULES, 'agent:a', 'send it once', 'notes', null, T[0]);
  const realNow = Date.now, realWait = Atomics.wait;
  let clock = 1e12, effects = 0, out: unknown;
  const began = clock;
  Date.now = (): number => clock;
  (Atomics as { wait: unknown }).wait = (_a: unknown, _i: unknown, _v: unknown, ms: number): string => {
    clock += ms;
    if (clock - began >= 12000 && existsSync(p + '.lock')) unlinkSync(p + '.lock'); // the other writer lets go after 12 of the keeper's seconds
    return 'timed-out';
  };
  try {
    out = (() => { try { return act(p, RULES, rid, () => { effects++; otherOwner(p + '.lock'); return 'sent'; }, T[1]); } catch (e) { return (e as Error).message; } })();
  } finally { Date.now = realNow; (Atomics as { wait: unknown }).wait = realWait; }
  return JSON.stringify(out) === '{"ok":true,"result":"sent"}' && effects === 1 && find(p, RULES, rid).status === 'done' && beside(p) === 'log.json';
});
test('K9: an outcome that can never be saved says the effect ran, and leaves no marker', () => {
  const p = fresh();
  let ok = true;
  for (const how of ['returns', 'throws']) {
    const rid = request(p, RULES, 'agent:a', `send it once, ${how}`, 'notes', null, T[0]);
    let effects = 0;
    const effect = (): string => { effects++; otherOwner(p + '.lock'); if (how === 'throws') throw new Error('no route'); return 'sent'; };
    const said = why(() => act(p, RULES, rid, effect, T[1], { outcomeWaitMs: 150 }));
    unlinkSync(p + '.lock');
    ok = ok && said.includes('the effect ran and its outcome is not recorded') && said.includes('locked by another writer') && effects === 1
      && find(p, RULES, rid).status === 'started' && running(p, rid) === false && beside(p) === 'log.json'
      && why(() => act(p, RULES, rid, effect, T[2])).includes('will not be run again');
    resolve(p, RULES, rid, 'person:ops', { done: 'it was sent' }, T[3]);
  }
  return ok;
});
test('K11 (i): the folder is synced after a rename, and slips and notes are synced', () => {
  // Until 6 Dec 2026 only the log's new file was synced: not the folder, and not a slip or a note at all.
  const p = fresh(), inbox = join(p, '..', 'inbox'), realSync = disk.fsyncSync;
  let synced: string[] = [];
  disk.fsyncSync = (fd: number): void => { synced.push(fstatSync(fd).isDirectory() ? 'folder' : 'file'); realSync(fd); };
  const seen: string[] = [];
  try {
    request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]); seen.push(synced.join()); synced = [];
    submit(inbox, 'agent:a', 'note', 'notes', null, T[0]); seen.push(synced.join()); synced = [];
    writeFileSync(join(inbox, '0000.json'), 'not a slip');
    ingest(p, RULES, inbox, () => 'not today', T[1]); seen.push(synced.join()); synced = [];
    init(p + '.second'); seen.push(synced.join());
  } finally { disk.fsyncSync = realSync; }
  // (8 Dec 2026: the inbox is new, so the folder above it is synced first.)
  return seen.join(' | ') === 'file,folder | folder,file,folder | file,folder,file,folder | file,folder';
});
// A folder sync that fails (8 Dec 2026). The rule (specs/level-neg2/STORAGE.md): a failure of the
// sync of a folder is an error and the save does not return as done; only a system that cannot
// sync a folder at all (the sync answers EINVAL, EBADF, ENOTSUP or EOPNOTSUPP) is passed in silence.
// While fn runs, the sync of a folder answers `code` (only the calls whose number, from 0, is in
// `only`, when given). The sync of a file is the real one. Gives back how many folder syncs were asked.
const folderSyncAnswers = (code: string, fn: () => void, only?: number[]): number => {
  const realSync = disk.fsyncSync;
  let calls = 0;
  disk.fsyncSync = (fd: number): void => {
    if (fstatSync(fd).isDirectory()) {
      const n = calls++;
      if (!only || only.includes(n)) throw Object.assign(new Error(`${code}: a test error, fsync`), { code });
    }
    realSync(fd);
  };
  try { fn(); } finally { disk.fsyncSync = realSync; }
  return calls;
};
const inPlaceSaid = (said: string): boolean => said.includes('is in place') && said.includes('not known to survive');
for (const code of ['EIO', 'ENOSPC', 'EDQUOT', 'EROFS', 'EACCES']) {
  test(`storage: a folder sync that fails (${code}) is an error, and the save is in place`, () => {
    const p = fresh(), inbox = join(p, '..', 'inbox');
    mkdirSync(inbox);
    request(p, RULES, 'agent:a', 'save-0', 'notes', null, T[0]);
    const said: string[] = [];
    let seen = '', left = '', slipsThere = 0;
    folderSyncAnswers(code, () => {
      said.push(why(() => request(p, RULES, 'agent:a', 'save-1', 'notes', null, T[1])));
      // in place: a reader sees the new log, whole; the lock is given back; nothing is left over
      seen = requests(p, RULES).map((q) => q.what).join() + audit(p, RULES).ok;
      left = beside(p);
      said.push(why(() => init(p + '.second')));
      said.push(why(() => submit(inbox, 'agent:a', 'note', 'notes', null, T[0])));
      slipsThere = slips(inbox).length * 10 + readdirSync(inbox).length;
    });
    request(p, RULES, 'agent:a', 'save-2', 'notes', null, T[2]); // and the log goes on
    return said.every((x) => inPlaceSaid(x) && x.includes(code)) && seen === 'save-0,save-1true' && left === 'inbox,log.json'
      && load(p + '.second').length === 0 && slipsThere === 11 && requests(p, RULES).length === 3;
  });
}
for (const code of ['EINVAL', 'EBADF', 'ENOTSUP', 'EOPNOTSUPP']) {
  test(`storage: a system that cannot sync a folder (${code}) is passed in silence`, () => {
    const dir = mkdtempSync(join(tmpdir(), 'keeper-')), p = join(dir, 'log.json'), inbox = join(dir, 'inbox');
    mkdirSync(inbox);
    let taken = 0;
    const calls = folderSyncAnswers(code, () => {
      init(p);
      request(p, RULES, 'agent:a', 'save-0', 'notes', null, T[0]);
      submit(inbox, 'agent:a', 'note', 'notes', null, T[0]);
      taken = ingest(p, RULES, inbox, undefined, T[1]).taken.length;
    });
    return taken === 1 && requests(p, RULES).length === 2 && calls === 4; // the sync was asked for each time
  });
}
test('storage: a slip is not removed when the save that took it is not known to survive', () => {
  const p = fresh(), inbox = join(p, '..', 'inbox');
  const id = submit(inbox, 'agent:a', 'note', 'notes', null, T[0]);
  let said = '', there = '';
  folderSyncAnswers('EIO', () => {
    said = why(() => ingest(p, RULES, inbox, undefined, T[1]));
    there = slips(inbox).map((x) => ('id' in x ? x.id : '')).join();
  });
  const after = ingest(p, RULES, inbox, undefined, T[1]); // it is in the log, once
  return inPlaceSaid(said) && there === id && JSON.stringify(after) === '{"taken":[],"refused":[],"known":1}'
    && slips(inbox).length === 0 && requests(p, RULES).length === 1;
});
test('storage: a slip found in the log is removed only after the folder of the log was synced', () => {
  // Until 7 Dec 2026 the error of a failed folder sync was thrown once: the next ingest found the
  // slip in the log, counted it as known and removed it, and nothing had ever synced the folder.
  const p = fresh(), inbox = join(p, '..', 'inbox'), store = statSync(dirname(p)).ino;
  const id = submit(inbox, 'agent:a', 'note', 'notes', null, T[0]);
  const file = (slips(inbox)[0] as { file: string }).file;
  let said = '', held = true;
  folderSyncAnswers('EIO', () => {
    said = why(() => ingest(p, RULES, inbox, undefined, T[1]));
    for (let round = 0; round < 2; round++) { // the request is in the log; while its folder cannot be synced the slip stays
      const r = ingest(p, RULES, inbox, undefined, T[1]), reason = r.skipped?.[0]?.reason ?? '';
      held = held && r.taken.length === 0 && r.refused.length === 0 && r.known === 0 && r.skipped?.length === 1 && r.skipped[0].file === file
        && reason.includes('is in the log') && reason.includes('could not be synced') && reason.includes('EIO')
        && reason.includes('not known to survive a power cut') && reason.includes('left in place')
        && slips(inbox).map((x) => ('id' in x ? x.id : '')).join() === id;
    }
  });
  const one = requests(p, RULES).length === 1, realSync = disk.fsyncSync, synced: string[] = [];
  disk.fsyncSync = (fd: number): void => {
    const st = fstatSync(fd);
    if (st.isDirectory()) synced.push(`${st.ino === store ? 'store' : 'other'} ${existsSync(file)}`);
    realSync(fd);
  };
  let after = '';
  try { after = JSON.stringify(ingest(p, RULES, inbox, undefined, T[1])); } finally { disk.fsyncSync = realSync; }
  const gone = slips(inbox).length === 0;
  const again = submit(inbox, 'agent:a', 'note', 'notes', null, T[0]) === id; // it comes round again
  let silent = '';
  const calls = folderSyncAnswers('EINVAL', () => { silent = JSON.stringify(ingest(p, RULES, inbox, undefined, T[1])); }); // a system that cannot sync a folder: silence
  const known = '{"taken":[],"refused":[],"known":1}';
  return inPlaceSaid(said) && held && one && after === known && synced.join() === 'store true' && gone && again && silent === known && calls === 1
    && slips(inbox).length === 0 && requests(p, RULES).length === 1;
});
test('storage: a refused slip stays when its note is not known to survive', () => {
  const p = fresh(), inbox = join(p, '..', 'inbox');
  submit(inbox, 'agent:a', 'note', 'notes', null, T[0]);
  let first: ReturnType<typeof ingest> | undefined, there = 0;
  folderSyncAnswers('EIO', () => {
    first = ingest(p, RULES, inbox, () => 'not today', T[1]);
    there = slips(inbox).length;
  });
  const second = ingest(p, RULES, inbox, () => 'not today', T[1]);
  const reason = first?.skipped?.[0]?.reason ?? '';
  return first!.refused.length === 0 && first!.skipped?.length === 1 && there === 1 && reason.includes('is in place') && reason.includes('not today')
    && second.refused.length === 1 && second.skipped === undefined && slips(inbox).length === 0;
});
test('storage: an effect is not run when its start is not known to survive', () => {
  // At most once: with "start" not known to be on disk, a power cut could bring "allowed" back,
  // and the effect would run a second time.
  const p = fresh(); let ran = 0, said = '';
  const rid = request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  folderSyncAnswers('EIO', () => { said = why(() => act(p, RULES, rid, () => { ran++; }, T[1])); });
  return inPlaceSaid(said) && said.includes('The effect was not run') && ran === 0 && find(p, RULES, rid).status === 'started'
    && beside(p) === 'log.json' // the marker of the run is gone
    && why(() => act(p, RULES, rid, () => { ran++; }, T[2])).includes('will not be run again') && ran === 0;
});
test('storage: an outcome that is not known to survive is said so', () => {
  const p = fresh(); let ran = 0, said = '';
  const rid = request(p, RULES, 'agent:a', 'write a note', 'notes', null, T[0]);
  // the save of "start" holds, the save of the outcome does not
  folderSyncAnswers('EIO', () => { said = why(() => act(p, RULES, rid, () => { ran++; return 'sent'; }, T[1])); }, [1]);
  return inPlaceSaid(said) && said.includes('the effect ran and its outcome is in the log') && !said.includes('not recorded')
    && ran === 1 && find(p, RULES, rid).status === 'done' && beside(p) === 'log.json';
});
// A new inbox (8 Dec 2026). Until then submit made a missing inbox and did not sync the folder
// above it: a power cut could take a first slip together with its inbox.
test('storage: submit syncs the folder above each folder it makes, before it writes the slip', () => {
  const dir = mkdtempSync(join(tmpdir(), 'keeper-')), inbox = join(dir, 'a', 'b', 'inbox'), realSync = disk.fsyncSync;
  let synced: string[] = [];
  const named = (fd: number): string => {
    const st = fstatSync(fd);
    if (!st.isDirectory()) return `file ${readdirSync(inbox).length}`; // how many names the inbox holds when the slip is synced
    return [dir, join(dir, 'a'), join(dir, 'a', 'b'), inbox].find((f) => existsSync(f) && statSync(f).ino === st.ino)?.slice(dir.length) || '.';
  };
  disk.fsyncSync = (fd: number): void => { synced.push(named(fd)); realSync(fd); };
  const seen: string[] = [];
  try {
    submit(inbox, 'agent:a', 'note', 'notes', null, T[0]); seen.push(synced.join()); synced = [];
    submit(inbox, 'agent:a', 'another', 'notes', null, T[0]); seen.push(synced.join()); // the inbox is there: nothing above it is synced
  } finally { disk.fsyncSync = realSync; }
  return seen.join(' | ') === '.,/a,/a/b,file 1,/a/b/inbox | file 2,/a/b/inbox' && slips(inbox).length === 2;
});
test('storage: when the folder above a new inbox cannot be synced, submit says so and writes no slip', () => {
  const dir = mkdtempSync(join(tmpdir(), 'keeper-')), inbox = join(dir, 'inbox');
  let said = '';
  folderSyncAnswers('EIO', () => { said = why(() => submit(inbox, 'agent:a', 'note', 'notes', null, T[0])); });
  const empty = readdirSync(inbox).length === 0;
  const calls = folderSyncAnswers('EINVAL', () => { rmSync(inbox, { recursive: true }); submit(inbox, 'agent:a', 'note', 'notes', null, T[0]); });
  return inPlaceSaid(said) && said.includes('the new folder') && empty && calls === 2 && slips(inbox).length === 1;
});
test('K11 (ii): a save keeps the mode of the log', () => {
  // Until 6 Dec 2026 a log its owner had made 0600 was 0644 after the next save.
  const p = fresh();
  chmodSync(p, 0o600);
  request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const old = process.umask(0);
  try { request(p, RULES, 'agent:a', 'note', 'notes', null, T[1]); } finally { process.umask(old); }
  return (statSync(p).mode & 0o777) === 0o600;
});
test('K11 (iii): a log path that is a link stays a link, and the real file is written', () => {
  // Until 6 Dec 2026 the first save replaced the link by a regular file, and the file it pointed to kept the old log.
  const p = fresh(), link = join(p, '..', 'link.json');
  symlinkSync(p, link);
  const rid = request(link, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  const out = act(link, RULES, rid, () => running(link, rid), T[1]);
  save(link, load(link));
  let one = false;
  update(link, (log) => { one = existsSync(p + '.lock') && lockOwner(link)?.pid === process.pid && lockOwner(p)?.pid === process.pid; return log; });
  return out.ok && out.result === true && lstatSync(link).isSymbolicLink() && load(p).length === 3 && load(link).length === 3 && one && beside(p) === 'link.json,log.json';
});
test('K11 (v): only a request made from the slip makes it known', () => {
  // Until 6 Dec 2026 any request whose data said {"slip": <id>} made that slip vanish as "known" before it was ever taken.
  const p = fresh(), inbox = join(p, '..', 'inbox');
  const sid = submit(inbox, 'agent:a', 'pay the supplier', 'notes', { amount: 5 }, T[0]);
  request(p, RULES, 'agent:m', 'nothing to see', 'notes', { slip: sid }, T[1]);
  request(p, RULES, 'agent:m', 'nothing to see', 'notes', { slip: sid, asked_at: T[0], payload: { amount: 5 } }, T[1]);
  const report = ingest(p, RULES, inbox, undefined, T[2]);
  submit(inbox, 'agent:a', 'pay the supplier', 'notes', { amount: 5 }, T[0]); // it comes round again
  const again = ingest(p, RULES, inbox, undefined, T[3]);
  return report.taken.map((t) => t.slip).join() === sid && report.known === 0 && requests(p, RULES).map((q) => q.what).join() === 'nothing to see,nothing to see,pay the supplier'
    && JSON.stringify(again) === '{"taken":[],"refused":[],"known":1}';
});
test('K11 (vi): a slip larger than 1 MB is refused with a note', () => {
  // Until 6 Dec 2026 a slip of any size was taken, and every later write paid for it.
  const p = fresh(), inbox = join(p, '..', 'inbox'); mkdirSync(inbox);
  const said = why(() => submit(inbox, 'agent:a', 'x'.repeat(1 << 20), 'notes', null, T[0]));
  const none = readdirSync(inbox).length === 0;
  const slip = { who: 'agent:a', what: 'x'.repeat(1 << 20), rule: 'notes', data: null, asked_at: T[0] };
  writeFileSync(join(inbox, hashOf(slip).slice(0, 16) + '.json'), JSON.stringify(slip));
  const report = ingest(p, RULES, inbox, undefined, T[1]);
  return said.includes('a slip larger than 1 MB') && none && report.refused.length === 1 && report.refused[0].reason === 'a slip larger than 1 MB is not taken' && load(p).length === 0
    && readFileSync(report.refused[0].file, 'utf8').includes('"slip": null');
});
test('K11 (vii): accept refuses with a reason or false, and takes with nothing', () => {
  // Until 6 Dec 2026 Python refused a slip when accept gave "" and TypeScript took one when it gave
  // false. The rule, the same in the three: a text that is not empty refuses, with that reason; false
  // refuses; nothing or an empty text takes; anything else is an error.
  const p = fresh(), inbox = join(p, '..', 'inbox');
  const ids = [0, 1, 2, 3].map((n) => submit(inbox, 'agent:a', `note ${n}`, 'notes', null, T[0])).sort();
  const answers: Record<string, string | false | null | undefined> = { [ids[0]]: '', [ids[1]]: false, [ids[2]]: null, [ids[3]]: undefined };
  const report = ingest(p, RULES, inbox, (slip) => answers[hashOf(slip)], T[1]);
  submit(inbox, 'agent:a', 'another', 'notes', null, T[0]);
  const said = why(() => ingest(p, RULES, inbox, (() => true) as unknown as () => string, T[2]));
  return report.taken.length === 3 && report.refused.map((r) => r.reason).join() === 'refused by accept' && said.includes('accept gives a reason')
    && load(p).length === 3 && readdirSync(inbox).filter((n) => !n.endsWith('.refused.json')).length === 1;
});
test('K11 (x): a lock that cannot be made does not refuse a good slip', () => {
  // Until 6 Dec 2026 every error but three known sentences was a reason to refuse the slip, so a
  // full disk at the moment of taking the lock refused a good slip for good.
  const p = fresh(), inbox = join(p, '..', 'inbox');
  const sid = submit(inbox, 'agent:a', 'note', 'notes', null, T[0]);
  const realOpen = disk.openSync;
  disk.openSync = (file: unknown, ...more: unknown[]): number => {
    if (String(file).startsWith(p + '.lock.')) throw Object.assign(new Error('ENOSPC: no space left on device, open'), { code: 'ENOSPC' });
    return realOpen(file, ...more);
  };
  let said: string;
  try { said = why(() => ingest(p, RULES, inbox, undefined, T[1])); } finally { disk.openSync = realOpen; }
  return said.includes('cannot take the lock') && said.includes('no space left on device') && readdirSync(inbox).join() === sid.slice(0, 16) + '.json' && load(p).length === 0
    && ingest(p, RULES, inbox, undefined, T[2]).taken.map((t) => t.slip).join() === sid;
});
// JSON.parse keeps the last of two rules of one name and says nothing, and until 27 Dec 2026 that was the only way
// to read a rules file here: under the first of these "pay" ran at once, while its first rule asks for two people.
test('a rules file that gives a name twice is refused', () => {
  const two = '{"approval": true, "needs": 2, "approvers": ["person:ana", "person:bo"]}', none = '{"approval": false}';
  const path = join(mkdtempSync(join(tmpdir(), 'rules-')), 'rules.json');
  const said = (text: string): string => { writeFileSync(path, text); return why(() => readRules(path)); };
  const twice = (name: string): string => `keeper: cannot read rules from ${path}: it gives a name twice in one object, ${name}, so two readers can read two rules in it`;
  const fine = `{"pay": ${two}, "re\\"ad": ${none}}`; // the same names in two objects are not twice in one
  return said(`{"pay": ${two}, "pay": ${none}}`) === twice('"pay"')
    && said(`{"pay": ${two}, "p\\u0061y": ${none}}`) === twice('"pay"') // one name, written in two ways
    && said('{"pay": {"approval": true, "needs": 2, "needs": 1, "approvers": ["person:ana", "person:bo"]}}') === twice('"needs"')
    && said('{"pay": {"approval": true, "approvers": ["person:ana"], "keys": {"person:ana": "aa", "person:ana": "bb"}}}') === twice('"person:ana"')
    && ['', '[]', 'null', '{', '{"pay": 1'].every((text) => said(text) === `keeper: cannot read rules from ${path}`)
    && why(() => readRules(path + '.none')) === `keeper: cannot read rules from ${path}.none`
    && said(fine) === 'accepted' && JSON.stringify(readRules(path)) === JSON.stringify(JSON.parse(fine));
});
test('what the bricks below refuse comes out as a KeeperError', () => {
  // The record brick refuses text that is not valid Unicode (6 Dec 2026); the keeper passes it on as its own error.
  const p = fresh();
  const said = [why(() => request(p, RULES, 'agent:a', 'note A1\ud800', 'notes', null, T[0])), why(() => request(p, RULES, 'agent:a', 'note', 'notes', { 'a\ud800': 1, 'a\udc00': 2 }, T[0]))];
  return said.every((m) => m !== 'accepted' && !m.startsWith('not a KeeperError')) && load(p).length === 0 && beside(p) === 'log.json';
});

async function asyncFaults(): Promise<void> {
  const check3 = async (name: string, fn: () => Promise<boolean>) => {
    try { if (await fn()) { console.log(`✅ ${name}`); passed++; } else { console.log(`❌ ${name}`); failed++; } }
    catch (e) { console.log(`❌ ${name} — ${(e as Error).message}`); failed++; }
  };
  await check3('K2: an effect that succeeded is not run again when saving its outcome has to wait', async () => {
    // Until 6 Dec 2026 saving the outcome stood inside the try that catches the effect's failure:
    // when the save failed, the effect was run a second time (attempts 2), or recorded as failed.
    const p = fresh(); const rid = request(p, RULES, 'agent:a', 'send the payment once', 'notes', null, T[0]);
    let effects = 0;
    const out = await act(p, RULES, rid, async () => {
      effects++;
      otherOwner(p + '.lock');                                   // another writer holds the lock when the outcome is to be saved ...
      setTimeout(() => rmSync(p + '.lock', { force: true }), 100); // ... and lets go a little later
      return 'sent';
    }, T[1], { attempts: 2 });
    return effects === 1 && out.ok && out.result === 'sent' && out.attempts === 1 && find(p, RULES, rid).status === 'done' && beside(p) === 'log.json';
  });
  await check3('K2, K9: when the outcome of an async effect can never be saved, act says the effect ran', async () => {
    const p = fresh(); const rid = request(p, RULES, 'agent:a', 'send the payment once', 'notes', null, T[0]);
    let effects = 0, said = 'accepted';
    try {
      await act(p, RULES, rid, async () => { effects++; otherOwner(p + '.lock'); return 'sent'; }, T[1], { attempts: 3, outcomeWaitMs: 150 });
    } catch (e) { said = e instanceof KeeperError ? e.message : 'not a KeeperError: ' + (e as Error).message; }
    unlinkSync(p + '.lock');
    return effects === 1 && said.includes('the effect ran and its outcome is not recorded') && find(p, RULES, rid).status === 'started'
      && running(p, rid) === false && beside(p) === 'log.json';
  });
}

// The keeper's save against the storage contract of level -2 (specs/level-neg2/STORAGE.md,
// proofs/lean/Uncode/LevelNeg2.lean). Added 7 Dec 2026. A real child process saves to a log and is
// killed while it saves: at each of the four moments between the steps of a save, and at moments
// chosen from outside. After each kill the log must be readable, hold the old content or the new
// content, and hold every save that had returned.
// A killed process loses nothing the system already holds, so these runs try the rename (old or
// new, never a mix) and the order of the steps, as storage_crash_old_or_new states them. They do
// not try a power cut: that synced data is on the disk is the contract's assumption.
// scripts/mixed_writers.py kills writers of three languages on one log and checks the acknowledged
// requests at the end; it does not look at the file after each kill, and not between the steps.
async function storageKills(): Promise<void> {
  const rules: Rules = { notes: { approval: false } };
  const numbers = (out: string, word: string): number[] => [...out.matchAll(new RegExp(`^${word} (\\d+)\\n`, 'gm'))].map((m) => Number(m[1]));
  // Start the child; with killAfter, kill it that many milliseconds after it began its first save.
  const child = (log: string, first: number, count: number, die: number, moment: number, killAfter?: number): Promise<{ out: string; signal: string | null }> =>
    new Promise((done) => {
      const c = spawn(process.execPath, [...process.execArgv, __filename], { env: { ...process.env, KEEPER_STORAGE_CHILD: JSON.stringify([log, first, count, die, moment]) }, stdio: ['ignore', 'pipe', 'inherit'] });
      let out = '', armed = killAfter === undefined;
      c.stdout!.on('data', (d: Buffer) => { out += d.toString(); if (!armed) { armed = true; setTimeout(() => c.kill('SIGKILL'), killAfter); } });
      c.on('close', (_code: number | null, signal: string | null) => done({ out, signal }));
    });
  // What the log holds after a kill, or an error. held is what it held before this child.
  const afterKill = (log: string, held: number[], out: string, expect?: 'old' | 'new'): number[] => {
    const tried = numbers(out, 'TRY'), acked = numbers(out, 'ACK');
    if (tried.length - acked.length > 1 || tried.length < acked.length) throw new Error(`the child tried ${tried} and saved ${acked}`);
    const before = readFileSync(log);
    clearDeadLock(log); // removes the dead writer's lock, and its temporary file
    if (!readFileSync(log).equals(before)) throw new Error('removing a leftover changed the log');
    if (beside(log) !== 'log.json') throw new Error(`left beside the log: ${beside(log)}`);
    if (!audit(log, rules).ok) throw new Error('the log does not check out'); // readable, every seal holds: no mix of two saves
    const got = requests(log, rules).map((q) => Number(q.what.split('-')[1])).join();
    const old = [...held, ...acked].join(), neu = [...held, ...tried].join();
    if (got !== old && got !== neu) throw new Error(`neither the old content nor the new: the log holds ${got}, saved ${old}, tried ${neu}`);
    if (expect !== undefined && got !== (expect === 'old' ? old : neu)) throw new Error(`expected the ${expect} content: the log holds ${got}`);
    return got === '' ? [] : got.split(',').map(Number);
  };
  const report = async (name: string, fn: () => Promise<boolean>) => {
    try { if (await fn()) { console.log(`✅ ${name}`); passed++; } else { console.log(`❌ ${name}`); failed++; } }
    catch (e) { console.log(`❌ ${name} — ${(e as Error).message}`); failed++; }
  };
  let seed = 20261207;
  const random = (below: number): number => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed % below; };
  // storage_crash_old_or_new, storage_saved_survives. Before the rename the log is the old one,
  // after it the new one; every save that had returned is there; the next writer goes on.
  await report('storage: a writer killed between the steps of a save leaves the old log or the new', async () => {
    const later = [0, 1, 2, 3].map(() => 1 + random(4));
    const runs = await Promise.all([0, 1, 2, 3].map(async (moment) => { // one log for each moment, side by side
      const log = fresh();
      let held: number[] = [];
      for (const die of [0, later[moment]]) { // the first save of a writer, and a later one
        const first = held.length;
        const { out, signal } = await child(log, first, die + 1, first + die, moment);
        if (signal !== 'SIGKILL' || numbers(out, 'TRY').length !== die + 1 || numbers(out, 'ACK').length !== die) throw new Error(`moment ${moment}: the child ended with ${signal} after ${out}`);
        held = afterKill(log, held, out, moment < 2 ? 'old' : 'new');
      }
      request(log, rules, 'agent:a', `save-${held.length}`, 'notes', null); // and the log goes on
      return audit(log, rules).ok && requests(log, rules).length === held.length + 1;
    }));
    return runs.every((ok) => ok);
  });
  await report('storage: a writer killed at a moment nobody chose leaves the old log or the new', async () => {
    const waits = [0, 1, 2].map(() => [0, 1, 2, 3].map(() => random(30)));
    const runs = await Promise.all(waits.map(async (each) => { // three logs side by side, four kills on each
      const log = fresh();
      let held: number[] = [];
      for (const wait of each) {
        const { out, signal } = await child(log, held.length, 400, -1, -1, wait);
        if (signal !== 'SIGKILL') throw new Error(`the child ended with ${signal}`);
        held = afterKill(log, held, out);
      }
      return true;
    }));
    return runs.every((ok) => ok);
  });
}

// A log in several files (7 Dec 2026): the cases are in rollover.cases.ts, and run here.
const rollover = async (): Promise<void> => { const r = await rolloverCases(); passed += r.passed; failed += r.failed; };

// Signed requests (13 Dec 2026): the cases are in askers.cases.ts, and run here.
// ---- a yes that ends, and a no that takes a yes back (27 Dec 2026) ----
{
  const ANA = 'person:ana';
  /** A wire that ana says yes to at T[3], good until T[5]. */
  const lateWire = (p: string): string => {
    const wire = request(p, RULES, 'agent:a', 'wire 9000', 'wires', { amount: 9000 }, T[2]), q = answer(p, RULES, 'approve', wire, ANA, SK, T[3], T[5]);
    if (q.status !== 'allowed' || JSON.stringify(q.until) !== JSON.stringify([T[5]])) throw new Error(JSON.stringify(q));
    return wire;
  };
  test('an approval with an end runs up to it and not after, and may be given again', () => {
    const p = fresh(), wire = lateWire(p), ran: string[] = [], run = (q: { id: string }): string => { ran.push(q.id); return 'sent'; };
    const late = why(() => act(p, RULES, wire, run, T[6])).includes('not allowed') && ran.length === 0;
    const seen = pending(p, RULES, T[5])[0].status === 'allowed' && [pending(p, RULES), requests(p, RULES)].every(([q]) => q.status === 'waiting' && q.approvals.length === 0);
    answer(p, RULES, 'approve', wire, ANA, SK, T[7], T[7]);
    act(p, RULES, wire, run, T[7]);
    return late && seen && ran.join() === wire && audit(p, RULES).ok;
  });
  test('an end that is no end is refused and nothing is written', () => {
    const p = fresh(), wire = request(p, RULES, 'agent:a', 'wire 9000', 'wires', { amount: 9000 }, T[2]), before = readFileSync(p, 'utf8');
    return ([['deny', T[5], 'only an approval has an end'], ['approve', 'tomorrow', 'it is a time'], ['approve', '', 'it is a time'], ['approve', T[2], `would have ended already: it is ${T[3]}`]] as ['approve' | 'deny', string, string][])
      .every(([kind, until, said]) => why(() => answer(p, RULES, kind, wire, ANA, SK, T[3], until)).includes(said)) && readFileSync(p, 'utf8') === before;
  });
  test('a no takes a yes back before the action starts', () => {
    const p = fresh(), [, wire] = story(p), ran: unknown[] = [];
    return answer(p, RULES, 'deny', wire, ANA, SK, T[4]).status === 'denied' && why(() => act(p, RULES, wire, (q) => ran.push(q), T[5])).includes('not allowed')
      && why(() => answer(p, RULES, 'approve', wire, ANA, SK, T[5])).includes('already decided') && ran.length === 0 && audit(p, RULES).ok;
  });
  test('the end of an approval holds in the next file', () => [T[5], T[6]].every((late) => {
    const p = join(mkdtempSync(join(tmpdir(), 'keeper-')), 'log.json');
    init(p, 2);
    const wire = lateWire(p);
    request(p, RULES, 'agent:a', 'a note', 'notes', null, T[4]); // goes on in a new file
    const said = why(() => act(p, RULES, wire, () => 'sent', late));
    return existsSync(p + '.1') && (late === T[5] ? said === 'accepted' : said.includes('not allowed')) && audit(p, RULES).ok;
  }));
}

const askers = (): void => { const r = askersCases(); passed += r.passed; failed += r.failed; };

// "Failed" until the last step has ended: a promise that never settles lets Node end early with code 0.
process.exitCode = 1;
asyncEffects().then(asyncFaults).then(storageKills).then(rollover).then(askers).then(() => {
  console.log(`\n${passed}/${passed + failed} tests passed`);
  process.exit(failed > 0 ? 1 : 0);
});
