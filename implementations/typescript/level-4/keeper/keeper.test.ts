/**
 * keeper — Holdout Scenario Tests
 */
import { mkdtempSync, readFileSync, writeFileSync, existsSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { init, load, update, now, requests, pending, find, audit, request, answer, check, act, resolve, submit, slips, ingest, running, KeeperError, Rules } from './index';
import { hostname } from 'node:os';
import { cpSync, readdirSync } from 'node:fs';
import { head } from '../../level-1/chain/index';
import { start as gateStart } from '../../level-3/gate/index';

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
test('whoever asked cannot resolve its own request', () => {
  const p = fresh();
  const rid = request(p, RULES, 'agent:a', 'note', 'notes', null, T[0]);
  update(p, (log) => gateStart(RULES, log, rid, T[1]));
  const self = why(() => resolve(p, RULES, rid, 'agent:a', { failed: 'it did not land' }));
  return self.includes('self resolve') && find(p, RULES, rid).status === 'started' && resolve(p, RULES, rid, 'person:ops', { failed: 'it did not land' }).status === 'failed';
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


asyncEffects().then(() => {
  console.log(`\n${passed}/${passed + failed} tests passed`);
  process.exit(failed > 0 ? 1 : 0);
});
