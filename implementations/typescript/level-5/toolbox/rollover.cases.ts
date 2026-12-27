/**
 * toolbox: on a keeper log that goes on in new files (specs/level-5/toolbox/SPEC.md, "A log in
 * several files"; the rules are proved in Lean on a model, `toolbox_roll_*` in
 * proofs/lean/Uncode/Level5.lean). 7 Dec 2026.
 *
 * The cases of implementations/python/level-5/toolbox/test_toolbox_rollover.py, in TypeScript.
 * toolbox.test.ts runs them (the test runner starts one file for each brick). Until this day the
 * TypeScript toolbox read the whole history from one file and refused a rolled log.
 *
 * A process that has read nothing yet is made here by `forget()`, which drops what this process
 * keeps of the older files; the kill cases use real processes. A death while a tool runs is a
 * request left started: the start is written by hand, as in toolbox.test.ts, or the process ends.
 */
import { spawn, spawnSync } from 'node:child_process';
import { appendFileSync, existsSync, mkdtempSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { build, head, type Chain } from '../../level-1/chain/index';
import * as gate from '../../level-3/gate/index';
import * as keeper from '../../level-4/keeper/index';
import { FORMS, anew, countReads, dieAt, forge, namesRead, readWhole, when, words, writeForm, type Form } from '../../level-4/keeper/rollover.kit';
import { toolbox, history, timeline, forget, ToolboxError, type Rules, type Story, type Tool, type Toolbox } from './index';

const FREE: Rules = { free: { approval: false } } as unknown as Rules;

// The child of the kill cases: this file started again, with what to do in TOOLBOX_ROLL_CHILD.
if (process.env.TOOLBOX_ROLL_CHILD) {
  const job = JSON.parse(process.env.TOOLBOX_ROLL_CHILD) as { kind: string; work: string; repeatable?: boolean; first?: number; count?: number; die?: number; roll?: number; moment?: number };
  const fs = require('node:fs');
  const log = join(job.work, 'log.json'), out = join(job.work, 'out.txt');
  if (job.kind === 'program') {
    // Three steps under keys; the process ends in the middle of step 2, the first time.
    if (!existsSync(log)) keeper.init(log, 2);
    const append = (args: unknown): unknown => {
      appendFileSync(out, `${args}\n`);
      if (args === 2 && !existsSync(join(job.work, 'died'))) {
        writeFileSync(join(job.work, 'died'), '');
        process.exit(3);
      }
      return args;
    };
    const box = toolbox(log, FREE, 'agent:a', { append: { fn: append, rule: 'free', repeatable: job.repeatable === true } });
    (async (): Promise<void> => {
      for (const n of [1, 2, 3]) if ((await box.call('append', n, `step-${n}`)).status === 'started') process.exit(4);
      process.exit(0);
    })();
  } else {
    // The child calls the tool `mark` under the keys call-<n>. While it makes call number `die` it
    // kills itself at `moment` of the roll-over number `roll` that the call makes (a call writes
    // three times: the request, the start, the outcome; with a limit of 2 each of them rolls the
    // log over). The moments are those of specs/level-neg2/STORAGE.md, "A log that goes on in a
    // new file".
    let now = job.first!;
    const box = toolbox(log, FREE, 'agent:a', { mark: { fn: (args: unknown) => { appendFileSync(out, `${args}\n`); return args; }, rule: 'free' } });
    const rolled = dieAt(log, job.moment, (roll) => now === job.die && roll === job.roll);
    (async (): Promise<void> => {
      for (let n = job.first!; n < job.first! + job.count!; n++) {
        now = n; rolled.count = 0;
        fs.writeSync(1, `TRY ${n}\n`);
        fs.writeSync(1, `END ${n} ${(await box.call('mark', n, `call-${n}`)).status}\n`);
      }
      process.exit(0);
    })();
  }
}

const RULES: Rules = { free: { approval: false }, money: { approval: true, approvers: ['person:ana'] } } as unknown as Rules;
const OK = '{"ok":true,"at":-1,"reason":""}';
const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);
const why = async (fn: () => unknown): Promise<string> => {
  try { await fn(); return 'accepted'; } catch (e) { return e instanceof ToolboxError ? e.message : 'not a ToolboxError: ' + (e as Error).message; }
};
const must = (ok: boolean, what: string): void => { if (!ok) throw new Error(what); };
const times = (ran: unknown[], args: unknown): number => ran.filter((a) => same(a, args)).length;

function boxWith(path: string, ran: unknown[], failTimes = 0, extra: Partial<Tool> = {}, who = 'agent:a'): Toolbox {
  const note = (args: unknown): unknown => {
    ran.push(args);
    if (times(ran, args) <= failTimes) throw new Error('not yet');
    return { did: args };
  };
  return toolbox(path, RULES, who, { note: { fn: note, rule: 'free', ...extra }, pay: { fn: note, rule: 'money' } });
}
function newLog(limit: number | null = 4, name = 'log.json', folder = mkdtempSync(join(tmpdir(), 'toolbox-roll-'))): string {
  const path = join(folder, name);
  if (limit === null) keeper.init(path); else keeper.init(path, limit);
  return path;
}
/** `count` finished calls under keys of their own: three records each. */
async function fill(box: Toolbox, count: number, start = 0): Promise<void> {
  for (let n = start; n < start + count; n++) must((await box.call('note', { n }, `fill-${n}`, when(n))).status === 'done', `fill ${n} is not done`);
}
const files = (path: string): number => keeper.parts(path).length;
const size = (path: string): number => keeper.parts(path).reduce((sum, part) => sum + part.length, 0);
/** A story without what differs between a log in one file and the same log in several: the ids. */
const plain = (story: object): object => Object.fromEntries(Object.entries(story).filter(([name]) => name !== 'id'));
/** What a process that dies while the tool runs leaves in the log: the start, and nothing after it. */
const leaveStarted = (path: string, id: string, n: number): void => { keeper.update(path, (log) => gate.start(RULES, log, id, when(n)), undefined, RULES); };
/** The finished requests of agent:a under this key in the older files: [[id, file], ...]. */
const keyed = (path: string, key: string): [string, number][] => new keeper.Past(path).keyed(keeper.load(path, true), 'agent:a', key);

/** Every read of a file of the log while `use` runs. */
async function counting<T>(path: string, use: () => T | Promise<T>): Promise<{ got: T; read: [string, number][] }> {
  const { read, stop } = countReads(path);
  try { return { got: await use(), read }; } finally { stop(); }
}

function program(work: string, repeatable: boolean): number | null {
  return spawnSync(process.execPath, [...process.execArgv, __filename], { env: { ...process.env, TOOLBOX_ROLL_CHILD: JSON.stringify({ kind: 'program', work, repeatable }) }, stdio: ['ignore', 'ignore', 'inherit'] }).status;
}
// The kill comes killAfter ms after the child has begun its call number `tries`: on a crowded machine
// a kill by the clock alone came before the child had done anything (25 Dec 2026).
function killed(work: string, first: number, count: number, die = -1, roll = -1, moment = -1, killAfter = -1, tries = 1): Promise<{ out: string; signal: string | null; code: number | null }> {
  return new Promise((done) => {
    const c = spawn(process.execPath, [...process.execArgv, __filename], { env: { ...process.env, TOOLBOX_ROLL_CHILD: JSON.stringify({ kind: 'killed', work, first, count, die, roll, moment }) }, stdio: ['ignore', 'pipe', 'inherit'] });
    let out = '', armed = false;
    c.stdout!.on('data', (d: Buffer) => { out += d.toString(); if (killAfter >= 0 && !armed && out.split('TRY ').length > tries) { armed = true; setTimeout(() => c.kill('SIGKILL'), killAfter); } });
    c.on('close', (code, signal) => done({ out, signal, code }));
  });
}
const ranIn = (work: string): string[] => (existsSync(join(work, 'out.txt')) ? readFileSync(join(work, 'out.txt'), 'utf8').split(/\s+/).filter(Boolean) : []);

/** A run of calls of every kind; gives every story a caller saw and the final history. */
async function aLife(path: string): Promise<unknown> {
  const ran: unknown[] = [], seen: Story[] = [];
  const box = boxWith(path, ran, 1, { repeatable: true });
  seen.push(await box.call('note', 'a', 'a', when(1))); // fails once: failed
  seen.push(await box.call('pay', 5, 'p', when(2))); // waits for ana
  seen.push(await box.call('note', 'b', 'b', when(3))); // fails once: failed
  seen.push(box.retry('a', when(4))); // asked once more
  seen.push(await box.call('note', 'a', 'a', when(5))); // done at the second request
  keeper.answer(path, RULES, 'approve', seen[1].id, 'person:ana', undefined, when(6));
  seen.push(await box.call('pay', 5, 'p', when(7))); // allowed now: runs, fails once
  seen.push(await box.call('note', 'c', null, when(8))); // no key
  seen.push(await box.call('pay', 6, 'q', when(9)));
  keeper.answer(path, RULES, 'deny', seen[seen.length - 1].id, 'person:ana', undefined, when(10));
  seen.push(await box.call('pay', 6, 'q', when(11))); // denied: not run
  seen.push(await box.call('note', 'a', 'a', when(12))); // done long ago
  seen.push(await box.call('note', 'b', 'b', when(13))); // failed stays failed
  return [seen.map(plain), box.history().map(plain), ran];
}

export async function rolloverCases(): Promise<{ passed: number; failed: number }> {
  let passed = 0, failed = 0;
  const test = async (name: string, fn: () => boolean | Promise<boolean>): Promise<void> => {
    let ok = false, note = '';
    try { ok = await fn(); } catch (e) { note = ' — ' + (e as Error).message; }
    console.log(`${ok ? '✅' : '❌'} ${name}${note}`);
    if (ok) passed++; else failed++;
  };

  /** The case, for logs whose carry records are of each of these forms: see rollover.kit. */
  const inForms = async (forms: readonly Form[], name: string, fn: (form: Form) => boolean | Promise<boolean>): Promise<void> => {
    for (const form of forms) {
      await test(form === 'new' ? name : `${name} (${form === 'old' ? 'a log of the old form' : 'a log begun in the old form'})`, async () => {
        writeForm(form);
        try { return await fn(form); } finally { writeForm('new'); }
      });
    }
  };

  // ---- a keyed call finished before a roll-over is not run again (toolbox_roll_finished_call_is_not_run_again) ----
  await inForms(FORMS, 'roll: a keyed call finished in the first file and called again in the third runs nothing', async () => {
    const path = newLog(), ran: unknown[] = [];
    const box = boxWith(path, ran);
    const first = await box.call('note', { n: 'once' }, 'k', when(0));
    must(first.status === 'done' && same(first.result, { did: { n: 'once' } }) && files(path) === 1, 'the first call');
    await fill(box, 3, 1);
    must(files(path) >= 3 && ran.length === 4, 'the log did not roll over');
    const before = size(path);
    const again = await boxWith(path, ran).call('note', { n: 'once' }, 'k', when(50)); // the restart
    return same(again, first) && ran.length === 4 && size(path) === before // nothing was written
      && same(box.story('k'), first) && box.ask('note', { n: 'once' }, 'k') === first.id && JSON.stringify(keeper.audit(path, RULES)) === OK;
  });

  await test('roll: a process that has read nothing yet finds the old call too', async () => {
    const path = newLog(), ran: unknown[] = [];
    const box = boxWith(path, ran);
    const first = await box.call('note', 1, 'k', when(0));
    await fill(box, 5, 1);
    must(files(path) >= 4, 'the log did not roll over');
    forget();
    const again = await boxWith(path, ran).call('note', 1, 'k', when(60));
    return same(again, first) && times(ran, 1) === 1;
  });

  await test('roll: a key used in an old file for a different call is refused', async () => {
    const path = newLog(), ran: unknown[] = [];
    const box = boxWith(path, ran);
    await box.call('note', 1, 'k', when(0));
    await fill(box, 3, 1);
    forget();
    const args = await why(() => box.call('note', 2, 'k')), tool = await why(() => box.call('pay', 1, 'k'));
    return args.includes('already used for a different call') && tool.includes('already used for a different call') && times(ran, 2) === 0 && times(ran, 1) === 1;
  });

  // ---- the same answers as on one file (toolbox_roll_call_answers_as_on_the_whole_history) ----
  for (const limit of [2, 3, 4, 5, 7]) {
    await inForms(FORMS, `roll: every call is answered on a rolled log as on a log in one file (a limit of ${limit})`, async () => {
      const folder = mkdtempSync(join(tmpdir(), 'toolbox-roll-'));
      const one = newLog(null, 'one.json', folder), rolled = newLog(limit, 'rolled.json', folder);
      const want = await aLife(one), got = await aLife(rolled);
      if (!same(got, want)) throw new Error(`rolled ${JSON.stringify(got)}\n one file ${JSON.stringify(want)}`);
      const strip = (items: object[]): object[] => items.map(plain);
      return files(rolled) >= 3 && files(one) === 1 && keeper.audit(rolled, RULES).ok
        && same(history(rolled, RULES).map(plain), history(one, RULES).map(plain)) && same(strip(timeline(rolled, RULES)), strip(timeline(one, RULES)));
    });
  }

  // ---- a retry after a failure, across a roll-over ----
  await test('roll: a retry after a failure in an older file', async () => {
    const path = newLog(), ran: unknown[] = [];
    const box = boxWith(path, ran, 1, { repeatable: true });
    const failedCall = await box.call('note', 'x', 'k', when(0));
    must(failedCall.status === 'failed' && same(ran, ['x']), 'the first call did not fail');
    await fill(boxWith(path, []), 3, 1);
    must(files(path) >= 3, 'the log did not roll over');
    must(same(await box.call('note', 'x', 'k', when(40)), failedCall) && same(ran, ['x']), 'a failure is final until retry');
    const asked = box.retry('k', when(41));
    must(asked.status === 'allowed' && asked.id !== failedCall.id && asked.key === 'k', 'the retry');
    const done = await box.call('note', 'x', 'k', when(42));
    return done.status === 'done' && done.id === asked.id && same(ran, ['x', 'x']) && (await why(() => box.retry('k'))).includes('is done, not failed')
      && box.history().filter((s) => s.key === 'k').map((s) => s.status).join() === 'failed,done' && keeper.audit(path, RULES).ok;
  });

  await test('roll: a retry is refused across files as in one', async () => {
    const path = newLog();
    const box = boxWith(path, [], 1); // not repeatable
    await box.call('note', 'x', 'k', when(0));
    await fill(boxWith(path, []), 3, 1);
    forget();
    return (await why(() => box.retry('k'))).includes('is not repeatable') && (await why(() => box.retry('nope'))).includes("no call of this toolbox has the key 'nope'");
  });

  // ---- a call left started in an older file ----
  await test('roll: a call left started before a roll-over is not run again and is reported', async () => {
    const path = newLog(), ran: unknown[] = [];
    const tools = { pay: { fn: (args: unknown) => { ran.push(args); return args; }, rule: 'free' } };
    const id = toolbox(path, RULES, 'agent:a', tools).ask('pay', 7, 'p', when(0));
    leaveStarted(path, id, 0); // the process is stopped while the tool runs
    await fill(boxWith(path, []), 3, 1);
    must(files(path) >= 3, 'the log did not roll over');
    forget();
    const after = toolbox(path, RULES, 'agent:a', tools);
    const story = await after.call('pay', 7, 'p', when(40));
    must(story.status === 'started' && story.started_at === when(0) && story.id === id && ran.length === 0, `the call left started: ${JSON.stringify(story)}`);
    must(same(after.stuck(), [story]), 'it is not reported as stuck');
    keeper.resolve(path, RULES, story.id, 'person:ana', { done: 'the money left' }, when(41));
    const resolved = await after.call('pay', 7, 'p', when(42));
    return resolved.status === 'done' && resolved.resolved_by === 'person:ana' && resolved.started_at === when(0) && ran.length === 0 && after.stuck().length === 0;
  });

  await test('roll: a repeatable call left started before a roll-over is asked again once', async () => {
    const path = newLog(), ran: unknown[] = [];
    const id = boxWith(path, [], 0, { repeatable: true }).ask('note', 7, 'p', when(0));
    leaveStarted(path, id, 0);
    await fill(boxWith(path, []), 3, 1);
    forget();
    const box = boxWith(path, ran, 0, { repeatable: true });
    const done = await box.call('note', 7, 'p', when(40));
    must(done.status === 'done' && same(ran, [7]) && done.id !== id, 'it was not asked again and run');
    return box.history().filter((s) => s.key === 'p').map((s) => s.status).join() === 'failed,done'
      && same(await box.call('note', 7, 'p', when(41)), done) && same(ran, [7]);
  });

  await test('roll: an approval given after a roll-over lets the call run once', async () => {
    const path = newLog(), ran: unknown[] = [];
    const box = boxWith(path, ran);
    const waiting = await box.call('pay', 9, 'p', when(0));
    must(waiting.status === 'waiting', 'the call does not wait');
    await fill(box, 3, 1);
    must(files(path) >= 3 && same(await box.call('pay', 9, 'p', when(40)), waiting), 'it does not wait after the roll-over');
    keeper.answer(path, RULES, 'approve', waiting.id, 'person:ana', undefined, when(41));
    const stories = await box.runAllowed(2, when(42));
    return stories.map((s) => s.status).join() === 'done' && same(stories[0].approved_by, ['person:ana']) && stories[0].asked_at === when(0) && times(ran, 9) === 1
      && same(await box.call('pay', 9, 'p', when(43)), stories[0]) && times(ran, 9) === 1;
  });

  // ---- what a call reads ----
  /** The reads but for one of each older file, `count` of them: the check of the whole log that comes before a tool runs. */
  const besidesTheCheck = (read: [string, number][], name: string, count: number): [string, number][] => {
    const rest = [...read];
    for (let n = 1; n <= count; n++) {
      const at = rest.findIndex(([file]) => file === `${name}.${n}`);
      must(at >= 0, `${name}.${n} was not read before the tool ran`);
      rest.splice(at, 1);
    }
    return rest;
  };
  await test('roll: a call reads each older file once to check it and nothing else more however long the history', async () => {
    // Counted, not timed: a call with a new key and a call with an old one read the newest file a
    // fixed number of times. The new one runs a tool, so the whole log is checked first (25 Dec 2026).
    // Besides that no older file is read but the one that holds the old call.
    const seen: Record<string, [number, number]> = {};
    const folder = mkdtempSync(join(tmpdir(), 'toolbox-roll-'));
    for (const [name, calls] of [['short', 5], ['long', 41]] as [string, number][]) {
      const path = newLog(6, name + '.json', folder), ran: unknown[] = [];
      const box = boxWith(path, ran);
      await box.call('note', 'first', 'first', when(0));
      await fill(box, calls, 1);
      const all = (await counting(path, () => box.call('note', 'new', 'new-key', when(200)))).read;
      const fresh = besidesTheCheck(all, name + '.json', files(path) - 1);
      const old = (await counting(path, () => box.call('note', 'first', 'first', when(201)))).read;
      must(namesRead(fresh) === name + '.json' && fresh.every(([, count]) => count <= 7), `a new key read ${JSON.stringify(fresh)}`);
      // the old call's story is read from the one file that holds it, the first
      must(old.every(([file, count]) => [name + '.json', name + '.json.1'].includes(file) && count <= 7), `an old key read ${JSON.stringify(old)}`);
      seen[name] = [fresh.length, old.length];
    }
    must(files(join(folder, 'short.json')) === 4 && files(join(folder, 'long.json')) === 26, 'the logs are not in 4 and in 26 files');
    // the same handful of reads of one small file, after 4 files or after 26 (one read more or
    // less, by where in its newest file each log stood)
    if (!Object.values(seen).every(([fresh, old]) => fresh <= 8 && old <= 6)) throw new Error(JSON.stringify(seen));
    return true;
  });

  await test('roll: a key an older file no longer names is not asked anew', async () => {
    // (26 Dec 2026, a second reader) The carry record that names the key is changed and sealed again, the call made,
    // and the file put back. The call was refused before it ran, but a new request under the key had been written:
    // the next call ran the tool a second time, and the audit had nothing to say.
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    await box.call('note', 'first', 'first', when(0));
    await fill(box, 9, 1);
    must(files(path) > 4, 'too few files');
    const file = `${path}.2`, good = readFileSync(file), was = readFileSync(path, 'utf8');
    const stored = JSON.parse(good.toString('utf8')) as { goes_on: { entry: { detail: { ended: { key?: string }[] } }; seal: string }[] }, link = stored.goes_on[0];
    link.entry.detail.ended = link.entry.detail.ended.filter((row) => row.key !== 'first');
    link.seal = build([link.entry])[0].seal;
    writeFileSync(file, JSON.stringify(stored, null, 1) + '\n');
    for (const use of [() => boxWith(path, ran).call('note', 'first', 'first', when(20)), () => boxWith(path, ran).ask('note', 'first', 'first', when(20))]) {
      forget();
      const said = await why(use);
      must(said.includes('log.json.2 does not start with the record the file after it names') && readFileSync(path, 'utf8') === was, said);
    }
    writeFileSync(file, good);
    return same((await boxWith(path, ran).call('note', 'first', 'first', when(21))).result, { did: 'first' }) && ran.filter((a) => a === 'first').length === 1;
  });

  await inForms(FORMS, 'roll: a result changed in an older file is not handed back', async () => {
    const path = newLog(6), ran: unknown[] = []; // the last stamp of the file is as it was: only its own seals tell
    const box = boxWith(path, ran);
    await box.call('note', 'first', 'first', when(0));
    await fill(box, 9, 1);
    const file = `${path}.1`, good = readFileSync(file, 'utf8');
    writeFileSync(file, good.replace('"did": "first"', '"did": "nothing of the kind"'));
    must(readFileSync(file, 'utf8') !== good, 'nothing was changed');
    forget();
    const said = await why(() => boxWith(path, ran).call('note', 'first', 'first', when(20)));
    must(said.includes('log.json.1: broken link at record 2: the file was changed'), said);
    writeFileSync(file, good);
    return same((await boxWith(path, ran).call('note', 'first', 'first', when(21))).result, { did: 'first' }) && ran.filter((a) => a === 'first').length === 1;
  });

  await inForms(FORMS, 'roll: a result in an older file written anew is not handed back', async () => {
    // (27 Dec 2026) Every seal of the file was made again, far behind a carry record of the second form, which gives
    // the number of the file and not its last stamp: the toolbox handed back what the file then said.
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    await box.call('note', 'first', 'first', when(0));
    await fill(box, 11, 1);
    must(files(path) >= 7, 'the log is too short');
    const file = `${path}.1`, good = readFileSync(file, 'utf8');
    let seen = 0;
    anew(file, (d) => { if (same(d.result, { did: 'first' })) { d.result = { did: 'nothing of the kind' }; seen++; } });
    must(seen === 1 && keeper.load(file).length === 6, 'the file was not written anew');
    for (const use of [(b: Toolbox) => b.call('note', 'first', 'first', when(20)), (b: Toolbox) => b.story('first'), (b: Toolbox) => b.history()]) {
      forget();
      const said = await why(() => use(boxWith(path, ran)));
      must(said.includes('log.json.1 does not end at the stamp the file after it names'), said);
    }
    writeFileSync(file, good);
    return same((await boxWith(path, ran).call('note', 'first', 'first', when(21))).result, { did: 'first' }) && times(ran, 'first') === 1;
  });

  await inForms(FORMS, 'roll: a program that has run a call reads no more for a far one', async () => {
    // (27 Dec 2026) The check before a tool runs has gone over every file, so nothing is read again on the way
    // back past a carry record of the second form: only the file the call ended in.
    const path = newLog(6), ran: unknown[] = [], ran2: unknown[] = [];
    const box = boxWith(path, ran);
    await box.call('note', 'first', 'first', when(0));
    await fill(box, 11, 1);
    forget();
    await boxWith(path, ran2).call('note', 'new', 'never-used', when(20));
    const { got, read } = await counting(path, () => boxWith(path, ran2).call('note', 'first', 'first', when(21)));
    must(namesRead(read) === 'log.json,log.json.1', `read ${JSON.stringify(read)}`);
    return same(got.result, { did: 'first' }) && same(ran2, ['new']);
  });

  await test('roll: an older file that was cut is refused at a call of a key that ended in it', async () => {
    // The file before the newest must end at the stamp the carry record names. Here its last
    // record is taken away and the file is made whole again without it: it reads as a good file,
    // it still holds the call of the key, and it is not the file the log goes on from.
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    await box.call('note', 'first', 'first', when(0));
    await fill(box, 1, 1);
    await box.call('note', 'later', 'later', when(10));
    must(files(path) === 2 && keyed(path, 'first')[0][1] === 1, 'the call of the key did not end in the file before the newest');
    const stored = JSON.parse(readFileSync(path + '.1', 'utf8')) as { log: Chain; head: string };
    stored.log = stored.log.slice(0, -1);
    stored.head = head(stored.log);
    writeFileSync(path + '.1', JSON.stringify(stored));
    must(keeper.load(path + '.1', true).length === 5, 'the cut file does not read as a file of five records');
    forget();
    const said = await why(() => box.call('note', 'first', 'first', when(11)));
    return said.includes('does not end at the stamp the file after it names') && same(ran.filter((a) => a === 'first'), ['first']);
  });

  await inForms(FORMS, 'roll: the first look of a new process reads the newest file and at most one older file', async () => {
    // Counted from a cold start, at 20 files. The carry records name every finished call with its key
    // and the file it ended in, so a new process reads the newest file, and for a key whose call ended
    // in an older file that one file. (Of the others it reads the carry record they start with: the
    // keeper's cases of looking back count that.) Past a carry record of the second form it reads each file
    // down to that one, once (27 Dec 2026).
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    const first = await box.call('note', 'first', 'first', when(0));
    let n = 1;
    for (; files(path) < 9; n++) await fill(box, 1, n);
    const middle = await box.call('note', 'middle', 'middle', when(n));
    while (files(path) < 20) await fill(box, 1, ++n);
    const where: Record<string, [string, number][]> = { first: keyed(path, 'first'), middle: keyed(path, 'middle') };
    must(files(path) === 20 && size(path) > 110, 'the log is not in 20 files');
    must(same(where.first, [[first.id, 1]]) && where.middle[0][0] === middle.id && where.middle[0][1] >= 8 && where.middle[0][1] <= 10, `the carry record: ${JSON.stringify([where.first, where.middle])}`);
    for (const [key, told] of [['first', first], ['middle', middle]] as [string, Story][]) {
      forget();
      const ran2: unknown[] = [];
      const { got, read } = await counting(path, () => boxWith(path, ran2).call('note', key, key, when(900)));
      must(same(got, told) && ran2.length === 0, `the call of ${key} was not told as it was`);
      const old = readWhole(path, where[key][0][1]);
      must(namesRead(read) === ['log.json', ...old].sort().join(), `${key} read ${JSON.stringify(read)}`);
      must(read.length <= old.length + 7 && read.every(([, count]) => count <= 7), `${key} read ${JSON.stringify(read)}`); // in the new form at most 56 records, of more than 110
    }
    forget();
    const ran2: unknown[] = [];
    const { got, read: all } = await counting(path, () => boxWith(path, ran2).call('note', 'new', 'never-used', when(901)));
    const read = besidesTheCheck(all, 'log.json', 19); // this one runs a tool: the whole log is checked first
    // besides that no older file, but for the one this very call filled and left behind it
    return got.status === 'done' && same(ran2, ['new']) && ['log.json', 'log.json,log.json.20'].includes(namesRead(read)) && read.length <= 10 && read.every(([, count]) => count <= 7)
      && keeper.audit(path, RULES).ok;
  });

  await inForms(FORMS, 'roll: a call started in one file and ended in a later one is told whole to a new process', async () => {
    const path = newLog(), ran: unknown[] = [];
    const tools = { pay: { fn: (args: unknown) => { ran.push(args); return args; }, rule: 'free' } };
    const id = toolbox(path, RULES, 'agent:a', tools).ask('pay', 7, 'p', when(0));
    leaveStarted(path, id, 0);
    await fill(boxWith(path, []), 3, 1);
    const started = files(path);
    keeper.resolve(path, RULES, toolbox(path, RULES, 'agent:a', tools).story('p').id, 'person:ana', { done: 'the money left' }, when(41));
    await fill(boxWith(path, []), 6, 50);
    const ended = keyed(path, 'p')[0][1];
    must(1 < started && started <= ended && ended < files(path) - 2, `started in file ${started}, ended in ${ended} of ${files(path)}`);
    forget();
    const { got: story, read } = await counting(path, () => toolbox(path, RULES, 'agent:a', tools).call('pay', 7, 'p', when(90)));
    // the file it ended in, and back from there to the file that holds its start: the first
    const want = [...new Set(['log.json', ...[...Array(ended).keys()].map((at) => `log.json.${at + 1}`), ...readWhole(path, ended)])].sort().join();
    return story.status === 'done' && story.resolved_by === 'person:ana' && story.started_at === when(0) && story.asked_at === when(0) && story.ended_at === when(41)
      && ran.length === 0 && namesRead(read) === want;
  });

  await inForms(FORMS, 'roll: a key a machine step was recorded under is refused for a call on a rolled log as on one file', async () => {
    const folder = mkdtempSync(join(tmpdir(), 'toolbox-roll-'));
    for (const [name, limit] of [['one.json', null], ['rolled.json', 4]] as [string, number | null][]) {
      const path = newLog(limit, name, folder);
      const id = keeper.request(path, RULES, 'agent:a', 'event', 'free', { machine: 'run', n: 0, event: 'GO', payload: null, key: 'k' }, when(0));
      must(keeper.act(path, RULES, id, () => ({ state: 's', context: {} }), when(0)).ok, 'the step');
      const ran: unknown[] = [];
      await fill(boxWith(path, ran), 3, 1);
      forget();
      const said = await why(() => boxWith(path, ran).call('note', 1, 'k', when(50)));
      must(said.includes("the key 'k' was already used for a different call") && times(ran, 1) === 0, `${name}: ${said}`);
    }
    return files(join(folder, 'one.json')) === 1 && files(join(folder, 'rolled.json')) >= 3;
  });

  await test('roll: a carry record that names a request its file does not hold stops the call', async () => {
    // The toolbox believes the carry record, as every writer does; `audit` does not. One that names
    // under a key a request which the file before it does not hold is found at the first call.
    const path = newLog(6), ran: unknown[] = [];
    await fill(boxWith(path, ran), 5, 1);
    must(files(path) >= 3, 'the log did not roll over');
    forge(path, (d) => { (d.ended as object[]).push({ id: 'f'.repeat(64), who: 'agent:a', rule: 'free', how: 'done', key: 'k' }); });
    forget();
    const said = await why(() => boxWith(path, ran).call('note', 1, 'k', when(60)));
    return /does not hold the request .* the carry record names under a key/.test(said) && ran.length === 5 && !keeper.audit(path, RULES).ok;
  });

  await inForms(['old'], 'roll: a carry record that names the wrong file for a key stops the call', async () => {
    // The same for one of the old form, which names the file of every key.
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    await box.call('note', 1, 'k', when(0));
    await fill(box, 5, 1);
    must(files(path) >= 3, 'the log did not roll over');
    forge(path, (d) => { (d.keys as Record<string, Record<string, [string, number][]>>)['agent:a'].k[0][1] = 2; });
    forget();
    const said = await why(() => boxWith(path, ran).call('note', 1, 'k', when(60)));
    const verdict = keeper.audit(path, RULES);
    return /does not hold the request .* the carry record names under a key/.test(said) && times(ran, 1) === 1
      && verdict.ok === false && verdict.reason.includes('names another file than the one a request ended in');
  });

  await test('roll: a call runs nothing on a log that does not check out', async () => {
    // The approval of a call stands in the carry record, put there by hand. Until 25 Dec 2026 the
    // toolbox believed it and ran the tool; now the whole log is checked first.
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    must((await box.call('pay', 1, 'k', when(0))).status === 'waiting', 'it does not wait');
    await fill(box, 3, 5);
    must(files(path) >= 2, 'the log did not roll over');
    forge(path, (d) => { Object.assign((d.open as object[])[0], { status: 'allowed', approvals: ['person:ana'] }); });
    forget();
    const said = await why(() => boxWith(path, ran).call('pay', 1, 'k', when(60)));
    must(said.includes('the log does not check out, and nothing was run: the carry record alters an open request'), said);
    return times(ran, 1) === 0;
  });

  await inForms(['old'], 'roll: a log rolled over in the first form of the carry record is refused', async () => {
    const path = newLog(6), ran: unknown[] = [];
    const box = boxWith(path, ran);
    await fill(box, 4);
    forge(path, (d) => { delete d.keys; delete d.machines; });
    for (const use of [() => box.call('note', 9, 'new', when(60)), () => box.story('fill-0'), () => box.stuck(), () => box.history(), () => box.runAllowed(), () => history(path, RULES), () => timeline(path, RULES)]) {
      const said = await why(use);
      must(said.includes('carry record of the first form'), said);
    }
    return times(ran, 9) === 0;
  });

  // ---- kills ----
  await test('roll: a restart in another process repeats nothing on a log that rolls at every write', async () => {
    const work = mkdtempSync(join(tmpdir(), 'toolbox-roll-'));
    const codes = [program(work, false), program(work, false), program(work, false)];
    // killed in the middle of step 2; the restart: step 1 is not repeated, step 2 is left started
    const log = join(work, 'log.json');
    return same(codes, [3, 4, 4]) && same(ranIn(work), ['1', '2']) && files(log) >= 3 && keeper.audit(log, FREE).ok;
  });

  await test('roll: a repeatable step killed on a log that rolls is asked again and the job ends', async () => {
    const work = mkdtempSync(join(tmpdir(), 'toolbox-roll-'));
    const codes = [program(work, true), program(work, true), program(work, true)];
    // step 2 asked again and run, step 3 run; and nothing more
    return same(codes, [3, 0, 0]) && same(ranIn(work), ['1', '2', '2', '3']);
  });

  for (const roll of [1, 2, 3]) {
    for (let moment = 0; moment < 7; moment++) {
      await test(`roll: a call killed at moment ${moment} of roll-over ${roll} of its three never runs its tool twice`, async () => {
        // roll 1: the request rolls the log over; 2: the start; 3: the outcome. Whatever the
        // moment, the calls before stay done and are not run again, the killed call ran at most
        // once, and the next process goes on: it finishes the call when the kill came before the
        // start was on disk, and leaves it started for a person when it came after.
        const work = mkdtempSync(join(tmpdir(), 'toolbox-roll-')), log = join(work, 'log.json');
        keeper.init(log, 2);
        must(words((await killed(work, 0, 2)).out) === 'TRY 0 END 0 done TRY 1 END 1 done', 'the two calls before');
        const child = await killed(work, 2, 1, 2, roll, moment);
        must(child.signal === 'SIGKILL' && words(child.out) === 'TRY 2', `the child ended with ${child.signal} after ${child.out}`);
        keeper.clearDeadLock(log);
        must(JSON.stringify(keeper.audit(log, FREE)) === OK, 'the log after the kill');
        // each write is on disk from moment 5 of its roll-over on; the tool runs between the start and the outcome
        must(same(ranIn(work), roll === 3 ? ['0', '1', '2'] : ['0', '1']), `ran ${ranIn(work)}`);
        const started = (roll === 2 && moment >= 5) || (roll === 3 && moment < 5); // the start is on disk and the outcome is not
        const after = await killed(work, 0, 4);
        must(after.code === 0 && words(after.out) === `TRY 0 END 0 done TRY 1 END 1 done TRY 2 END 2 ${started ? 'started' : 'done'} TRY 3 END 3 done`, `the next process: ${after.out}`);
        must(same(ranIn(work), roll === 2 && started ? ['0', '1', '3'] : ['0', '1', '2', '3']), `ran ${ranIn(work)} in the end`);
        const box = toolbox(log, FREE, 'agent:a', { mark: { fn: (a: unknown) => a, rule: 'free' } });
        return box.history().map((s) => s.key).join() === 'call-0,call-1,call-2,call-3' // one request per key
          && box.stuck().map((s) => s.key).join() === (started ? 'call-2' : '') && keeper.audit(log, FREE).ok;
      });
    }
  }

  await test('roll: calls killed from outside while the log rolls over again and again', async () => {
    const work = mkdtempSync(join(tmpdir(), 'toolbox-roll-')), log = join(work, 'log.json');
    keeper.init(log, 2);
    let seed = 20261207, at = 0;
    const random = (): number => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
    for (let round = 0; round < 8; round++) {
      const child = await killed(work, at, 400, -1, -1, -1, Math.floor(random() * 80), round % 2 ? 4 : 1);
      must(child.signal === 'SIGKILL', `the child ended with ${child.signal}`);
      const tried = child.out.split('\n').filter((line) => line.startsWith('TRY ')).map((line) => Number(line.split(' ')[1]));
      keeper.clearDeadLock(log);
      must(JSON.stringify(keeper.audit(log, FREE)) === OK, `the log after kill ${round}`);
      at = tried[tried.length - 1]; // the next process begins with the call the kill cut short
    }
    const ran = ranIn(work);
    must(ran.length === new Set(ran).size, 'a tool ran twice');
    const box = toolbox(log, FREE, 'agent:a', { mark: { fn: (a: unknown) => a, rule: 'free' } });
    const keys = box.history().map((s) => s.key);
    must(keys.length === new Set(keys).size, 'a key has two requests');
    const done = box.history().filter((s) => s.status === 'done').map((s) => s.key);
    return done.every((key) => ran.includes(String(key).slice('call-'.length))) && files(log) > 3; // done means the tool ran
  });

  // ---- the limits of what was changed ----
  await test('roll: a log in one file is read and written as before', async () => {
    const path = newLog(null);
    await fill(boxWith(path, []), 6);
    return files(path) === 1 && readdirSync(join(path, '..')).join() === 'log.json' && !readFileSync(path, 'utf8').includes('"limit"');
  });

  await test('roll: story by key and by id across files', async () => {
    const path = newLog();
    const box = boxWith(path, []);
    const first = await box.call('note', 1, 'k', when(0));
    await fill(box, 3, 1);
    forget();
    const other = toolbox(path, RULES, 'agent:b', { note: { fn: (a: unknown) => a, rule: 'free' } });
    return same(box.story('k'), first) && same(box.story(first.id.slice(0, 10)), first)
      && (await why(() => box.story('zz'))).includes("no call of this toolbox has the key or id 'zz'")
      && other.history().length === 0 && (await other.call('note', 1, 'k', when(90))).id !== first.id; // a key is an asker's own
  });

  await test('roll: asking again a call that ended in an older file writes nothing', async () => {
    // What another process may leave between this one's look and its write: the call it saw
    // started has ended, and the log has rolled over since. (In Python a planted fault that took
    // such a call for one left started went through every other test.) The other process is
    // played here at the moment this one takes the lock for the second time: the first time is
    // `ask`, then it looks, then it takes the lock to ask again.
    const path = newLog(), ran: unknown[] = [];
    const box = boxWith(path, ran, 0, { repeatable: true });
    const id = box.ask('note', 1, 'k', when(0));
    leaveStarted(path, id, 0);
    const fs = require('node:fs'), open = fs.openSync;
    let locks = 0, before = -1;
    fs.openSync = (file: unknown, ...rest: unknown[]): unknown => {
      if (typeof file === 'string' && file.startsWith(path + '.lock.') && ++locks === 2) {
        fs.openSync = open;
        keeper.resolve(path, RULES, id, 'person:ana', { done: 'it is there' }, when(1));
        for (let n = 2; n < 5; n++) keeper.act(path, RULES, keeper.request(path, RULES, 'agent:b', `note ${n}`, 'free', null, when(n)), () => n, when(n));
        before = size(path);
      }
      return open(file, ...rest);
    };
    let told: Story;
    try {
      told = await box.call('note', 1, 'k', when(50));
    } finally {
      fs.openSync = open;
    }
    must(locks >= 2 && before > 0 && files(path) >= 3, `the other process did not get in between (${locks} locks)`);
    must(!keeper.pending(path, RULES).length && !gate.requests(RULES, keeper.load(path, true)).some((q) => q.id === id), 'the call is still in the newest file');
    return told.id === id && told.status === 'done' && told.resolved_by === 'person:ana' && size(path) === before && times(ran, 1) === 0;
  });

  return { passed, failed };
}
