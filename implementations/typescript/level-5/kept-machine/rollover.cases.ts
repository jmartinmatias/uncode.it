/**
 * kept-machine: on a keeper log that goes on in new files (specs/level-5/kept-machine/SPEC.md,
 * "A log in several files"; the rules are proved in Lean on a model, `kept_roll_*` in
 * proofs/lean/Uncode/Level5.lean). 7 Dec 2026.
 *
 * The cases of implementations/python/level-5/kept-machine/test_kept_machine_rollover.py, in
 * TypeScript. kept-machine.test.ts runs them (the test runner starts one file for each brick).
 * Until this day the TypeScript kept machine read the whole history from one file and refused a
 * rolled log. A process that has read nothing yet is made here by `forget()`, which drops what
 * this process keeps of the older files; the kill cases use real processes.
 */
import { spawn } from 'node:child_process';
import { mkdtempSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, join } from 'node:path';
import { build, head, type Chain } from '../../level-1/chain/index';
import * as gate from '../../level-3/gate/index';
import type { Context, MachineConfig } from '../../level-3/state-machine/state-machine';
import * as keeper from '../../level-4/keeper/index';
import { keptMachine, forget, KeptMachineError, type KeptMachine, type Rules } from './index';

const FREE: Rules = { free: { approval: false } } as unknown as Rules;
type N = Context & { n: number };
const COUNTER: MachineConfig<N> = { initial: 'count', context: { n: 0 }, states: { count: { on: { TICK: { target: 'count', action: (c) => { c.n += 1; } } } } } };
const counter = (log: string): KeptMachine<N> => keptMachine<N>(log, FREE, 'agent:a', 'counter', COUNTER, 'free');

// The child of the kill cases: this file started again, with what to do in KEPT_ROLL_CHILD. It
// sends TICK under the keys tick-<n>. While it sends number `die`, which rolls the log over (a
// limit of 3: every step is three records), it kills itself at `moment` of the roll-over. The
// moments are those of specs/level-neg2/STORAGE.md, "A log that goes on in a new file".
if (process.env.KEPT_ROLL_CHILD) {
  const [log, first, count, die, moment] = JSON.parse(process.env.KEPT_ROLL_CHILD) as [string, number, number, number, number];
  const fs = require('node:fs'), link = fs.linkSync, rename = fs.renameSync, fsync = fs.fsyncSync;
  let now = first, syncs = 0;
  const stop = (at: number): void => {
    if (now !== die || moment !== at) return;
    process.kill(process.pid, 'SIGKILL');
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 60000); // nothing more is done while the signal is on its way
  };
  const m = counter(log);
  fs.linkSync = (src: string, dst: string): void => {
    if (src === log) stop(0);
    link(src, dst);
    if (src === log) stop(1);
  };
  fs.renameSync = (src: string, dst: string): void => {
    rename(src, dst);
    if (dst.startsWith(log + '.') && /^[0-9]+$/.test(dst.slice(log.length + 1))) stop(2);
    if (dst === log) stop(5);
  };
  fs.fsyncSync = (fd: number): void => {
    fsync(fd);
    if (now === die) {
      syncs++;
      stop(({ 1: 3, 2: 4, 3: 6 } as Record<number, number>)[syncs] ?? -1);
    }
  };
  for (let n = first; n < first + count; n++) {
    now = n;
    fs.writeSync(1, `TRY ${n}\n`);
    m.send('TICK', null, `tick-${n}`);
    fs.writeSync(1, `ACK ${n} ${m.context().n}\n`);
  }
  process.exit(0);
}

const RULES: Rules = { free: { approval: false }, money: { approval: true, approvers: ['person:ana'] } } as unknown as Rules;
type C = Context & { step: number; fails: number; last?: unknown };
const CONFIG: MachineConfig<C> = {
  initial: 'planning',
  context: { step: 0, fails: 0 },
  states: {
    planning: { on: { PROPOSE: 'acting', FINISH: 'done' } },
    acting: { on: {
      OK: { target: 'acting', action: (c) => { c.fails = 0; } },
      FAIL: { target: 'acting', guard: (c) => c.fails < 2, action: (c) => { c.fails += 1; } },
      NEXT: { target: 'planning', action: (c, p) => { c.step += 1; c.last = p; } },
    } },
    done: {},
  },
};
const OK = '{"ok":true,"at":-1,"reason":""}';
const two = (n: number): string => String(n).padStart(2, '0');
const when = (n: number): string => `2026-12-07T${two(10 + Math.floor(n / 3600))}:${two(Math.floor(n / 60) % 60)}:${two(n % 60)}Z`;
const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);
const why = (fn: () => unknown): string => {
  try { fn(); return 'accepted'; } catch (e) { return e instanceof KeptMachineError ? e.message : 'not a KeptMachineError: ' + (e as Error).message; }
};
const must = (ok: boolean, what: string): void => { if (!ok) throw new Error(what); };
const machine = (path: string, who = 'agent:a', name = 'run'): KeptMachine<C> => keptMachine<C>(path, RULES, who, name, CONFIG, 'free');
const isOk = (r: { kind: string } | null): boolean => r !== null && r.kind === 'ok';
const value = (r: { kind: string; value?: unknown } | null): unknown => (r !== null && r.kind === 'ok' ? r.value : undefined);
function newLog(limit: number | null = 4, name = 'log.json', folder = mkdtempSync(join(tmpdir(), 'kept-roll-'))): string {
  const path = join(folder, name);
  if (limit === null) keeper.init(path); else keeper.init(path, limit);
  return path;
}
/** Other work in the same log: `count` finished requests of three records each. */
function notes(path: string, count: number, start = 0): void {
  for (let n = start; n < start + count; n++) {
    const id = keeper.request(path, RULES, 'agent:b', `note-${n}`, 'free', { n }, when(n));
    must(keeper.act(path, RULES, id, (q) => (q.data as { n: number }).n, when(n)).ok, `note ${n} was not carried out`);
  }
}
const files = (path: string): number => keeper.parts(path).length;
const size = (path: string): number => keeper.parts(path).reduce((sum, part) => sum + part.length, 0);
const plain = (events: object[]): object[] => events.map((e) => Object.fromEntries(Object.entries(e).filter(([name]) => name !== 'id')));
type Carry = { file: number; keys: Record<string, Record<string, [string, number][]>>; machines: Record<string, Record<string, { last: string; file: number; steps: number }>> };
const carryOf = (path: string): Carry => gate.carried(keeper.load(path, true)) as unknown as Carry;

/** Every read of a file of the log while `use` runs: [the name of the file, how many records it holds]. */
function counting<T>(path: string, use: () => T): { got: T; read: [string, number][] } {
  const fs = require('node:fs'), real = fs.readFileSync, name = basename(path), read: [string, number][] = [];
  fs.readFileSync = (file: unknown, ...rest: unknown[]): unknown => {
    const text = real(file, ...rest);
    if (typeof file === 'string' && (basename(file) === name || (basename(file).startsWith(name + '.') && /^[0-9]+$/.test(basename(file).slice(name.length + 1))))) {
      const stored = JSON.parse(String(text)) as { log?: unknown[]; rolled?: unknown[] };
      read.push([basename(file), (stored.log ?? stored.rolled ?? []).length]);
    }
    return text;
  };
  try {
    return { got: use(), read };
  } finally {
    fs.readFileSync = real;
  }
}
const namesRead = (read: [string, number][]): string => [...new Set(read.map(([name]) => name))].sort().join();

/** Rewrite the carry record of the newest file and seal the file again. */
function forge(path: string, change: (d: Record<string, unknown>) => void): void {
  const stored = JSON.parse(readFileSync(path, 'utf8')) as { rolled: Chain; limit: number };
  const entries = stored.rolled.map((link) => JSON.parse(JSON.stringify(link.entry)) as { detail: Record<string, unknown> });
  change(entries[0].detail);
  const now = new Map<string, string>(); // a request of this file has a new id once the carry record has changed
  let links: Chain = [];
  entries.forEach((entry, at) => {
    if (typeof entry.detail?.ref === 'string' && now.has(entry.detail.ref)) entry.detail.ref = now.get(entry.detail.ref);
    links = build([...links.map((link) => link.entry), entry]);
    now.set(stored.rolled[at].seal, head(links));
  });
  writeFileSync(path, JSON.stringify({ rolled: links, head: head(links), limit: stored.limit }));
}

function child(log: string, first: number, count: number, die = -1, moment = -1, killAfter = -1): Promise<{ out: string; signal: string | null }> {
  return new Promise((done) => {
    const c = spawn(process.execPath, [...process.execArgv, __filename], { env: { ...process.env, KEPT_ROLL_CHILD: JSON.stringify([log, first, count, die, moment]) }, stdio: ['ignore', 'pipe', 'inherit'] });
    let out = '', armed = false;
    c.stdout!.on('data', (d: Buffer) => { out += d.toString(); if (killAfter >= 0 && !armed) { armed = true; setTimeout(() => c.kill('SIGKILL'), killAfter); } });
    c.on('close', (_code, signal) => done({ out, signal }));
  });
}
const words = (text: string): string => text.split(/\s+/).filter(Boolean).join(' ');

function aLife(path: string): unknown {
  const m = machine(path), seen: unknown[] = [];
  const other = machine(path, 'agent:a', 'other');
  const script = ['PROPOSE', 'FAIL', 'NOPE', 'FAIL', 'FAIL', 'OK', 'NEXT', 'PROPOSE', 'NEXT', 'FINISH', 'PROPOSE'];
  script.forEach((event, n) => {
    const r = machine(path).send(event, { n }, n % 2 ? `e-${n}` : null, when(n));
    seen.push([isOk(r), machine(path).state(), machine(path).context()]);
    if (n % 3 === 0) seen.push(isOk(other.send(other.state() === 'planning' ? 'PROPOSE' : 'NEXT', null, null, when(n))));
  });
  script.forEach((event, n) => { // the keyed ones again: nothing is sent twice
    if (n % 2) {
      const r = machine(path).send(event, { n }, `e-${n}`, when(100 + n));
      seen.push([isOk(r), machine(path).state()]);
    }
  });
  return [seen, plain(m.events()), plain(other.events())];
}

export async function rolloverCases(): Promise<{ passed: number; failed: number }> {
  let passed = 0, failed = 0;
  const say = (name: string, ok: boolean, note = ''): void => {
    console.log(`${ok ? '✅' : '❌'} ${name}${note ? ' — ' + note : ''}`);
    if (ok) passed++; else failed++;
  };
  const test = (name: string, fn: () => boolean): void => {
    try { say(name, fn()); } catch (e) { say(name, false, (e as Error).message); }
  };
  const report = async (name: string, fn: () => Promise<boolean>): Promise<void> => {
    try { say(name, await fn()); } catch (e) { say(name, false, (e as Error).message); }
  };

  // ---- where it was (kept_roll_walk_back_finds_the_last_record, kept_roll_step_is_the_step_on_the_whole_log) ----
  test('roll: a machine whose last step is two files back is where it was after a restart', () => {
    const path = newLog();
    const m = machine(path);
    must(isOk(m.send('PROPOSE', null, null, when(0))) && isOk(m.send('FAIL', null, null, when(1))) && isOk(m.send('NEXT', { note: 'x' }, null, when(2))), 'the three steps');
    const made = files(path);
    notes(path, 3, 3);
    must(files(path) >= made + 2, 'its last step is not two files back');
    for (const cold of [false, true]) { // this process, and one that has read nothing yet
      if (cold) forget();
      const again = machine(path);
      must(again.state() === 'planning' && same(again.context(), { step: 1, fails: 1, last: { note: 'x' } }) && again.can('PROPOSE') && !again.can('NEXT'), `where it is (${cold ? 'cold' : 'warm'})`);
    }
    const again = machine(path);
    return isOk(again.send('PROPOSE', null, null, when(20))) && machine(path).state() === 'acting'
      && again.events().map((e) => e.n).join() === '0,1,2,3' && again.events().map((e) => e.event).join() === 'PROPOSE,FAIL,NEXT,PROPOSE'
      && JSON.stringify(keeper.audit(path, RULES)) === OK;
  });

  test('roll: a machine that never moved is at its start on a rolled log', () => {
    const path = newLog();
    notes(path, 4);
    must(files(path) >= 3, 'the log did not roll over');
    forget();
    const m = machine(path);
    return m.state() === 'planning' && same(m.context(), { step: 0, fails: 0 }) && m.events().length === 0
      && !isOk(m.send('NEXT')) && isOk(m.send('PROPOSE', null, null, when(30))) && machine(path).state() === 'acting';
  });

  test('roll: a refused event writes nothing on a rolled log', () => {
    const path = newLog(3), folder = join(path, '..');
    const m = machine(path);
    must(isOk(m.send('PROPOSE', null, null, when(0))), 'the first step'); // three records: the file is full
    const stored = (): string => readdirSync(folder).sort().map((name) => `${name}:${readFileSync(join(folder, name)).toString('latin1')}`).join('\n');
    const before = stored();
    return !isOk(m.send('PROPOSE', null, null, when(1))) && stored() === before && readdirSync(folder).join() === 'log.json';
  });

  // ---- a key ----
  test('roll: an event recorded under a key in the first file is not sent again in the third', () => {
    const path = newLog();
    const m = machine(path);
    must(value(m.send('PROPOSE', null, 'go', when(0))) === 'acting' && value(m.send('NEXT', 1, 'next', when(1))) === 'planning', 'the two steps');
    notes(path, 3, 2);
    must(files(path) >= 3, 'the log did not roll over');
    const before = size(path);
    for (const cold of [false, true]) {
      if (cold) forget();
      must(value(machine(path).send('PROPOSE', null, 'go', when(40))) === 'planning', 'Ok(the state it is in): nothing was sent');
    }
    return size(path) === before && m.events().length === 2 && why(() => m.send('FINISH', null, 'go')).includes('already used for a different event')
      && why(() => m.send('PROPOSE', { other: 1 }, 'go')).includes('already used for a different event');
  });

  test('roll: sendOutcome is sent once across files', () => {
    const path = newLog();
    const m = machine(path);
    m.send('PROPOSE', null, null, when(0));
    const story = { id: 'c'.repeat(64), status: 'done' };
    must(value(m.sendOutcome(story, { done: 'NEXT' }, null, when(1))) === 'planning', 'the outcome');
    notes(path, 3, 2);
    forget();
    return value(m.sendOutcome(story, { done: 'NEXT' }, null, when(40))) === 'planning' && m.events().length === 2;
  });

  // ---- the same answers as on one file ----
  for (const limit of [2, 3, 4, 5, 7]) {
    test(`roll: every event is answered on a rolled log as on a log in one file (a limit of ${limit})`, () => {
      const folder = mkdtempSync(join(tmpdir(), 'kept-roll-'));
      const one = newLog(null, 'one.json', folder), rolled = newLog(limit, 'rolled.json', folder);
      const want = aLife(one), got = aLife(rolled);
      if (!same(got, want)) throw new Error(`rolled ${JSON.stringify(got)}\n one file ${JSON.stringify(want)}`);
      return files(rolled) >= 4 && files(one) === 1 && keeper.audit(rolled, RULES).ok;
    });
  }

  test('roll: onlyIn reads a rolled log', () => {
    const path = newLog();
    const m = machine(path);
    m.send('PROPOSE', null, null, when(0));
    notes(path, 3, 1);
    forget();
    return m.onlyIn('acting')() === null && String(m.onlyIn('planning')()).includes("is in 'acting'");
  });

  // ---- what a call reads ----
  test('roll: a step reads the newest file and no more however long the history', () => {
    // Counted, not timed: once this process has read the older files, a step with a key and a
    // look at the state read the newest file once each and no older file.
    const seen: Record<string, number> = {};
    const folder = mkdtempSync(join(tmpdir(), 'kept-roll-'));
    for (const [name, count] of [['short', 4], ['long', 40]] as [string, number][]) {
      const path = newLog(6, name + '.json', folder);
      const m = machine(path);
      m.send('PROPOSE', null, 'first', when(0));
      notes(path, count, 1);
      m.state();
      const { read } = counting(path, () => {
        m.state();
        m.send('FAIL', null, 'new', when(300));
        m.send('PROPOSE', null, 'first', when(301)); // an old key
      });
      must(namesRead(read) === name + '.json' && read.every(([, records]) => records <= 8), `${name} read ${JSON.stringify(read)}`); // a step is three records at once
      seen[name] = read.length;
    }
    must(files(join(folder, 'short.json')) >= 3 && files(join(folder, 'long.json')) >= 21, 'the logs did not roll over');
    // one read for each of the three, and one more when the step is the one that rolls the log over
    if (!Object.values(seen).every((count) => count >= 3 && count <= 4)) throw new Error(JSON.stringify(seen));
    return true;
  });

  test('roll: the first look and the first step of a new process read at most the older files the carry record names', () => {
    // Counted from a cold start, at 20 files. The carry record names, for each machine, its last
    // step and the file that step is in, and counts its steps; and under each key the finished
    // requests and their files. So a new process reads the newest file, the one older file of the
    // last step, and for an old key the one older file of that key.
    const path = newLog(6);
    const m = machine(path);
    must(isOk(m.send('PROPOSE', null, 'first', when(0))), 'the first step');
    let n = 0;
    for (; files(path) < 9; n++) notes(path, 1, n);
    must(isOk(m.send('FAIL', null, 'second', when(n))), 'the second step');
    while (files(path) < 20) notes(path, 1, ++n);
    const carry = carryOf(path), held = carry.machines['agent:a'].run, keys = carry.keys['agent:a'];
    must(files(path) === 20 && size(path) > 110, 'the log is not in 20 files');
    must(held.steps === 2 && held.file >= 8 && held.file <= 10 && keys.first[0][1] === 1 && same(keys.second, [[held.last, held.file]]), `the carry record: ${JSON.stringify([held, keys.first, keys.second])}`);
    const last = `log.json.${held.file}`, first = 'log.json.1';
    const cold = <T>(use: (m: KeptMachine<C>) => T, name = 'run'): [T, string] => {
      forget();
      const { got, read } = counting(path, () => use(machine(path, 'agent:a', name)));
      must(read.length <= 4 && read.every(([, records]) => records <= 8), `read ${JSON.stringify(read)}`); // so at most 32 records read, of more than 110
      return [got, namesRead(read)];
    };
    must(same(cold((k) => [k.state(), k.context()]), [['acting', { step: 0, fails: 1 }], `log.json,${last}`]), 'a look');
    must(same(cold((k) => k.state(), 'never'), ['planning', 'log.json']), 'a machine that never moved');
    let [got, read] = cold((k) => k.send('PROPOSE', null, 'first', when(900)));
    must(value(got) === 'acting' && read === ['log.json', first, last].sort().join() && m.events().length === 2, `an old key: ${read}`); // where it is, and what the key was used for
    [got, read] = cold((k) => k.send('PROPOSE', null, 'new', when(901)));
    must(!isOk(got) && read === `log.json,${last}`, `a refused event: ${read}`);
    [got, read] = cold((k) => k.send('FAIL', null, 'third', when(902)));
    must(isOk(got) && read === `log.json,${last}`, `a step: ${read}`);
    forget();
    return same(m.events().map((e) => [e.n, e.event, e.key]), [[0, 'PROPOSE', 'first'], [1, 'FAIL', 'second'], [2, 'FAIL', 'third']])
      && why(() => machine(path).send('OK', null, 'second', when(903))).includes("the key 'second' was already used for a different event") && keeper.audit(path, RULES).ok;
  });

  test("roll: a key of a tool call and of another machine is not this machine's", () => {
    // The carry record names every finished request of an asker under a key, whatever it is: a
    // tool call, a step of another machine. A machine takes for its own only its own steps.
    const path = newLog(6);
    const id = keeper.request(path, RULES, 'agent:a', 'note', 'free', { tool: 'note', args: 1, key: 'k' }, when(0));
    must(keeper.act(path, RULES, id, () => 1, when(0)).ok, 'the tool call');
    must(isOk(machine(path, 'agent:a', 'other').send('PROPOSE', null, 'k', when(1))), 'the step of the other machine');
    notes(path, 6, 2);
    must(files(path) >= 3 && carryOf(path).keys['agent:a'].k.length === 2, 'the carry record does not name the two under the key');
    forget();
    const m = machine(path);
    return m.state() === 'planning' && value(m.send('FINISH', null, 'k', when(50))) === 'done' // the key is new to this machine
      && m.events().map((e) => e.n).join() === '0' && machine(path, 'agent:a', 'other').state() === 'acting';
  });

  test('roll: a carry record that names a wrong last step stops the machine', () => {
    // The kept machine believes the carry record, as every writer does; `audit` does not.
    const path = newLog(6);
    must(isOk(machine(path).send('PROPOSE', null, null, when(0))), 'the step');
    notes(path, 6, 1);
    const note = keeper.requests(path, RULES)[1].id;
    must(files(path) >= 3, 'the log did not roll over');
    forge(path, (d) => { (d.machines as Carry['machines'])['agent:a'].run.last = note; });
    forget();
    const said = why(() => machine(path).state()), verdict = keeper.audit(path, RULES);
    return /does not hold the step .* the carry record names as the last of a machine/.test(said)
      && verdict.ok === false && verdict.reason.includes('names a last step of a machine that is not its last');
  });

  test('roll: a carry record that names a step of another machine as the last stops the machine', () => {
    // The file the carry record names holds the request, done, but it is a step of the machine
    // "other" of the same owner: this machine does not take the state of another for its own.
    const path = newLog(6);
    must(isOk(machine(path).send('PROPOSE', null, null, when(0))), 'the step');
    must(isOk(machine(path, 'agent:a', 'other').send('PROPOSE', null, null, when(1))), 'the step of the other machine');
    const other = machine(path, 'agent:a', 'other').events()[0].id;
    notes(path, 6, 2);
    const held = carryOf(path).machines['agent:a'];
    must(files(path) >= 3 && held.other.last === other && held.other.file === held.run.file, 'the two steps are not in one older file');
    forge(path, (d) => { (d.machines as Carry['machines'])['agent:a'].run.last = other; });
    forget();
    return /does not hold the step .* the carry record names as the last of a machine/.test(why(() => machine(path).state()))
      && why(() => machine(path).send('FAIL', null, null, when(60))).includes('does not hold the step');
  });

  test('roll: a log rolled over in the first form of the carry record is refused', () => {
    const path = newLog(6);
    const m = machine(path);
    must(isOk(m.send('PROPOSE', null, null, when(0))), 'the step');
    notes(path, 4, 1);
    forge(path, (d) => { delete d.keys; delete d.machines; });
    return [() => m.state(), () => m.send('FAIL', null, null, when(60)), () => m.events(), () => m.context(), () => m.can('FAIL'), () => m.onlyIn('acting')()]
      .every((use) => why(use).includes('carry record of the first form'));
  });

  // ---- kills ----
  for (let moment = 0; moment < 7; moment++) {
    await report(`roll: a step killed at moment ${moment} of a roll-over is recorded whole or not at all`, async () => {
      const log = newLog(3);
      must(words((await child(log, 0, 2)).out) === 'TRY 0 ACK 0 1 TRY 1 ACK 1 2', 'the two steps before');
      const killed = await child(log, 2, 1, 2, moment);
      must(killed.signal === 'SIGKILL' && words(killed.out) === 'TRY 2', `the child ended with ${killed.signal} after ${killed.out}`);
      keeper.clearDeadLock(log);
      must(JSON.stringify(keeper.audit(log, FREE)) === OK, 'the log after the kill');
      const recorded = moment >= 5; // from the rename of the new file on, the step is in the log
      forget();
      const m = counter(log);
      must(same(m.context(), { n: recorded ? 3 : 2 }) && m.events().length === (recorded ? 3 : 2), `after the kill: ${JSON.stringify(m.context())}`);
      // the next process sends the same step again under its key: it is in the log once
      must(words((await child(log, 2, 2)).out) === 'TRY 2 ACK 2 3 TRY 3 ACK 3 4', 'the next process');
      forget();
      return m.events().map((e) => e.key).join() === 'tick-0,tick-1,tick-2,tick-3' && m.events().map((e) => e.n).join() === '0,1,2,3'
        && same(m.events().map((e) => e.context), [{ n: 1 }, { n: 2 }, { n: 3 }, { n: 4 }]) && keeper.audit(log, FREE).ok && files(log) >= 3;
    });
  }

  await report('roll: steps killed from outside while the log rolls over again and again', async () => {
    const log = newLog(3);
    let seed = 20261207, at = 0;
    const random = (): number => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
    for (let round = 0; round < 8; round++) {
      const killed = await child(log, at, 400, -1, -1, Math.floor(random() * 80));
      must(killed.signal === 'SIGKILL', `the child ended with ${killed.signal}`);
      const tried = killed.out.split('\n').filter((line) => line.startsWith('TRY ')).map((line) => Number(line.split(' ')[1]));
      keeper.clearDeadLock(log);
      must(JSON.stringify(keeper.audit(log, FREE)) === OK, `the log after kill ${round}`);
      at = tried[tried.length - 1]; // the next process sends again the step the kill cut short
      forget();
      const m = counter(log), events = m.events(), keys = events.map((e) => e.key).join();
      const upTo = (count: number): string => [...Array(count).keys()].map((k) => `tick-${k}`).join();
      must(keys === upTo(at) || keys === upTo(at + 1), `after kill ${round} the steps are ${keys}`);
      must(same(m.context(), { n: events.length }), 'a step was counted twice or not at all'); // every step counted once
    }
    return files(log) > 3;
  });

  return { passed, failed };
}
