/**
 * keeper — Holdout Scenario Tests
 */
import { mkdtempSync, readFileSync, writeFileSync, existsSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { init, load, update, now, requests, pending, find, audit, request, answer, check, act, resolve, submit, slips, ingest, KeeperError, Rules } from './index';
import { cpSync, readdirSync } from 'node:fs';
import { head } from '../../level-1/chain/index';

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
const story = (p: string): [string, string] => {
  const note = request(p, RULES, 'agent:a', 'write a note', 'notes', { text: 'hi' }, T[0]);
  act(p, RULES, note, (q) => ({ written: (q.data as { text: string }).text }), T[1]);
  const wire = request(p, RULES, 'agent:a', 'wire 9000', 'wires', { amount: 9000 }, T[2]);
  answer(p, RULES, 'approve', wire, 'person:ana', SK, T[3]);
  return [note, wire];
};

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
test('init never starts a log over', () => why(() => init(fresh())).includes('never started over'));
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
  const out = act(p, RULES, rid, () => { throw new Error('disk full'); }, T[1]);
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
test('who may check, and only signed', () => {
  const p = fresh(); const rid = request(p, CHECK_RULES, 'agent:a', 'close a task', 'closes', null, T[0]);
  const tries: [string, string | undefined, string][] = [['agent:a', SK, 'self check'], ['person:eve', SK, 'not a checker'], ['person:ana', undefined, 'bad signature'],
    ['person:ana', '11'.repeat(32), 'bad signature'], ['person:ana', 'nope', 'not a signing key']];
  return tries.every(([who, secret, word]) => why(() => check(p, CHECK_RULES, rid, who, () => [true, null], secret, T[1])).includes(word)) && load(p).length === 1;
});

console.log(`\n${passed}/${passed + failed} tests passed`);
process.exit(failed > 0 ? 1 : 0);
