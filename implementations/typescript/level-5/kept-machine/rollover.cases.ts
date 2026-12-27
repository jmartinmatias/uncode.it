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
import { join } from 'node:path';
import * as gate from '../../level-3/gate/index';
import type { Context, MachineConfig } from '../../level-3/state-machine/state-machine';
import * as keeper from '../../level-4/keeper/index';
import { FORMS, anew, countReads, dieAt, forge, namesRead, readWhole, when, words, writeForm, type Form } from '../../level-4/keeper/rollover.kit';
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
  const fs = require('node:fs');
  let now = first;
  const m = counter(log);
  dieAt(log, moment, () => now === die);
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
/** The files of a log one of whose older files was changed: parts would refuse it. */
const files2 = (path: string): number => (gate.carried(keeper.load(path, true))!.file as number) + 1;
const size = (path: string): number => keeper.parts(path).reduce((sum, part) => sum + part.length, 0);
const plain = (events: object[]): object[] => events.map((e) => Object.fromEntries(Object.entries(e).filter(([name]) => name !== 'id')));
type Machines = Record<string, Record<string, { last: string; file: number; steps: number }>>;
/** What the older files hold of agent:a: the finished requests under a key, and the steps of a machine. */
const older = (path: string): { keyed: (key: string) => [string, number][]; last: (name: string) => { last: string; file: number } | null; steps: (name: string) => number } => {
  const past = new keeper.Past(path), newest = keeper.load(path, true);
  return { keyed: (key) => past.keyed(newest, 'agent:a', key), last: (name) => past.lastStep(newest, 'agent:a', name), steps: (name) => past.steps(newest, 'agent:a', name) };
};

/** Every read of a file of the log while `use` runs. */
function counting<T>(path: string, use: () => T): { got: T; read: [string, number][] } {
  const { read, stop } = countReads(path);
  try { return { got: use(), read }; } finally { stop(); }
}

// The kill comes killAfter ms after the child has begun its call number `tries`: on a crowded machine
// a kill by the clock alone came before the child had done anything (25 Dec 2026).
function child(log: string, first: number, count: number, die = -1, moment = -1, killAfter = -1, tries = 1): Promise<{ out: string; signal: string | null }> {
  return new Promise((done) => {
    const c = spawn(process.execPath, [...process.execArgv, __filename], { env: { ...process.env, KEPT_ROLL_CHILD: JSON.stringify([log, first, count, die, moment]) }, stdio: ['ignore', 'pipe', 'inherit'] });
    let out = '', armed = false;
    c.stdout!.on('data', (d: Buffer) => { out += d.toString(); if (killAfter >= 0 && !armed && out.split('TRY ').length > tries) { armed = true; setTimeout(() => c.kill('SIGKILL'), killAfter); } });
    c.on('close', (_code, signal) => done({ out, signal }));
  });
}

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
  /** The case, for logs whose carry records are of each of these forms: see rollover.kit. */
  const inForms = (forms: readonly Form[], name: string, fn: (form: Form) => boolean): void => {
    for (const form of forms) {
      test(form === 'new' ? name : `${name} (${form === 'old' ? 'a log of the old form' : 'a log begun in the old form'})`, () => {
        writeForm(form);
        try { return fn(form); } finally { writeForm('new'); }
      });
    }
  };
  const report = async (name: string, fn: () => Promise<boolean>): Promise<void> => {
    try { say(name, await fn()); } catch (e) { say(name, false, (e as Error).message); }
  };

  // ---- where it was (kept_roll_walk_back_finds_the_last_record, kept_roll_step_is_the_step_on_the_whole_log) ----
  inForms(FORMS, 'roll: a machine whose last step is two files back is where it was after a restart', () => {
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
  inForms(FORMS, 'roll: an event recorded under a key in the first file is not sent again in the third', () => {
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
    inForms(FORMS, `roll: every event is answered on a rolled log as on a log in one file (a limit of ${limit})`, () => {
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
  inForms(FORMS, 'roll: a step reads the newest file and no more however long the history', () => {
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
    // one read for each of the three, and one more when the step is the one that rolls the log over (two when
    // the new file has a carry record of the second form, for the way back then goes through the full one)
    if (!Object.values(seen).every((count) => count >= 3 && count <= 5)) throw new Error(JSON.stringify(seen));
    return true;
  });

  inForms(FORMS, 'roll: the first look and the first step of a new process read at most the older files the carry record names', () => {
    // Counted from a cold start, at 20 files. The carry records name every step with its machine, its
    // key and the file it was done in. So a new process reads the newest file, the one older file of the
    // last step, and for an old key the one older file of that key. (Of the others it reads the carry
    // record they start with: the keeper's cases of looking back count that.) Past a carry record of the
    // second form it reads each file down to the one it needs, once: only so is that one known to be the
    // one the log goes on from (27 Dec 2026).
    const path = newLog(6);
    const m = machine(path);
    must(isOk(m.send('PROPOSE', null, 'first', when(0))), 'the first step');
    let n = 0;
    for (; files(path) < 9; n++) notes(path, 1, n);
    must(isOk(m.send('FAIL', null, 'second', when(n))), 'the second step');
    while (files(path) < 20) notes(path, 1, ++n);
    const past = older(path), held = past.last('run')!;
    must(files(path) === 20 && size(path) > 110, 'the log is not in 20 files');
    must(past.steps('run') === 2 && held.file >= 8 && held.file <= 10 && past.keyed('first')[0][1] === 1 && same(past.keyed('second'), [[held.last, held.file]]), `the carry records: ${JSON.stringify(held)}`);
    const last = readWhole(path, held.file), both = readWhole(path, held.file, 1), all = (names: string[]): string => ['log.json', ...names].sort().join();
    must(last.length === 1 ? same(both, ['log.json.1', last[0]].sort()) || both.length === 3 : both.length === 19, `the way back: ${both}`); // new: at most 32 records read, of more than 110
    const cold = <T>(use: (m: KeptMachine<C>) => T, name = 'run'): [T, string] => {
      forget();
      const { got, read } = counting(path, () => use(machine(path, 'agent:a', name)));
      const names = read.map(([file]) => file).filter((file) => file !== 'log.json');
      must(names.length === new Set(names).size && read.length <= names.length + 2 && read.every(([, records]) => records <= 8), `read ${JSON.stringify(read)}`);
      return [got, namesRead(read)];
    };
    must(same(cold((k) => [k.state(), k.context()]), [['acting', { step: 0, fails: 1 }], all(last)]), 'a look');
    must(same(cold((k) => k.state(), 'never'), ['planning', 'log.json']), 'a machine that never moved');
    let [got, read] = cold((k) => k.send('PROPOSE', null, 'first', when(900)));
    must(value(got) === 'acting' && read === all(both) && m.events().length === 2, `an old key: ${read}`); // where it is, and what the key was used for
    [got, read] = cold((k) => k.send('PROPOSE', null, 'new', when(901)));
    must(!isOk(got) && read === all(last), `a refused event: ${read}`);
    [got, read] = cold((k) => k.send('FAIL', null, 'third', when(902)));
    must(isOk(got) && read === all(last), `a step: ${read}`);
    forget();
    return same(m.events().map((e) => [e.n, e.event, e.key]), [[0, 'PROPOSE', 'first'], [1, 'FAIL', 'second'], [2, 'FAIL', 'third']])
      && why(() => machine(path).send('OK', null, 'second', when(903))).includes("the key 'second' was already used for a different event") && keeper.audit(path, RULES).ok;
  });

  inForms(FORMS, "roll: a key of a tool call and of another machine is not this machine's", () => {
    // The carry records name every finished request of an asker under a key, whatever it is: a
    // tool call, a step of another machine. A machine takes for its own only its own steps.
    const path = newLog(6);
    const id = keeper.request(path, RULES, 'agent:a', 'note', 'free', { tool: 'note', args: 1, key: 'k' }, when(0));
    must(keeper.act(path, RULES, id, () => 1, when(0)).ok, 'the tool call');
    must(isOk(machine(path, 'agent:a', 'other').send('PROPOSE', null, 'k', when(1))), 'the step of the other machine');
    notes(path, 6, 2);
    must(files(path) >= 3 && older(path).keyed('k').length === 2, 'the carry record does not name the two under the key');
    forget();
    const m = machine(path);
    return m.state() === 'planning' && value(m.send('FINISH', null, 'k', when(50))) === 'done' // the key is new to this machine
      && m.events().map((e) => e.n).join() === '0' && machine(path, 'agent:a', 'other').state() === 'acting';
  });

  inForms(FORMS, 'roll: a state changed in an older file is not gone on from', () => {
    // (26 Dec 2026, a second reader) One word of the file the last step is in was changed, its stamps left as they
    // were: the machine went on from the state it then read, and with the word put back the audit was good.
    const path = newLog(4);
    machine(path).send('PROPOSE', null, undefined, when(0));
    notes(path, 6, 1);
    const file = `${path}.1`, good = readFileSync(file, 'utf8'), was = readFileSync(path, 'utf8');
    must(good.split('"state": "acting"').length === 2, 'the state is not there once');
    writeFileSync(file, good.replace('"state": "acting"', '"state": "planning"'));
    for (const use of [() => machine(path).state(), () => machine(path).send('PROPOSE', null, undefined, when(20))]) {
      forget();
      const said = why(use);
      must(said.includes('log.json.1: broken link at record 2: the file was changed') && readFileSync(path, 'utf8') === was, said);
    }
    writeFileSync(file, good);
    return machine(path).state() === 'acting';
  });

  inForms(FORMS, 'roll: a state in an older file written anew is not gone on from', () => {
    // (27 Dec 2026) Every seal of the file was made again, far behind a carry record of the second form: the machine
    // said it was in a state it never was in, and its next step was written from there. With the old file
    // put back the audit was good.
    const path = newLog(4);
    machine(path).send('PROPOSE', null, undefined, when(0));
    notes(path, 8, 1);
    const file = `${path}.1`, good = readFileSync(file, 'utf8'), was = readFileSync(path, 'utf8'), second = readFileSync(`${path}.2`, 'utf8');
    const headOf = (text: string): string => (JSON.parse(text) as { head: string }).head;
    let seen = 0;
    anew(file, (d) => { const result = d.result as { state?: string } | undefined; if (result?.state === 'acting') { result.state = 'planning'; seen++; } });
    must(seen === 1 && files2(path) >= 7 && keeper.load(file).length === 4, 'the file was not written anew');
    for (const use of [(m: KeptMachine<C>) => m.state(), (m: KeptMachine<C>) => m.context(), (m: KeptMachine<C>) => m.events(), (m: KeptMachine<C>) => m.send('PROPOSE', null, undefined, when(20))]) {
      forget();
      const said = why(() => use(machine(path)));
      must(said.includes('log.json.1 does not end at the stamp the file after it names') && readFileSync(path, 'utf8') === was, said);
    }
    // the file after it, made to name the new one and its seals left as they were, does not vouch for it
    writeFileSync(`${path}.2`, second.replace(headOf(good), headOf(readFileSync(file, 'utf8'))));
    forget();
    const said = why(() => machine(path).state());
    must(said.includes('log.json.2: broken link at'), said);
    writeFileSync(file, good);
    writeFileSync(`${path}.2`, second);
    return machine(path).state() === 'acting';
  });

  inForms(FORMS, 'roll: two logs that begin alike are two for one process', () => {
    // (26 Dec 2026, a second reader) The first steps have the same id, for an id is the stamp of what was asked and of
    // the head of the log: by it alone the second machine was given the context of the first.
    const seen = [0, 100].map((n) => {
      const path = newLog(4);
      const m = keptMachine<N>(path, RULES, 'agent:a', 'counter', { ...COUNTER, context: { n } }, 'free');
      m.send('TICK', null, undefined, when(0));
      const id = m.events()[0].id;
      notes(path, 6, 1);
      return { id, n: m.context().n };
    });
    return seen[0].id === seen[1].id && same(seen.map((one) => one.n), [1, 101]);
  });

  test('roll: a carry record that calls another request a step stops the machine', () => {
    // The kept machine believes the carry record, as every writer does; `audit` does not.
    const path = newLog(6);
    must(isOk(machine(path).send('PROPOSE', null, null, when(0))), 'the step');
    notes(path, 6, 1);
    must(files(path) >= 3, 'the log did not roll over');
    forge(path, (d) => { const rows = d.ended as object[]; Object.assign(rows[rows.length - 1], { who: 'agent:a', machine: 'run' }); });
    forget();
    const verdict = keeper.audit(path, RULES);
    return [() => machine(path).state(), () => machine(path).send('FAIL', null, null, when(60))].every((use) => /does not hold the step .* the carry record names as the last of a machine/.test(why(use)))
      && verdict.ok === false && verdict.reason.includes('alters a finished request of the file before it');
  });

  inForms(['old'], 'roll: a carry record that names a wrong last step stops the machine', () => {
    // The same for one of the old form, which names the last step of every machine.
    const path = newLog(6);
    must(isOk(machine(path).send('PROPOSE', null, null, when(0))), 'the step');
    notes(path, 6, 1);
    const note = keeper.requests(path, RULES)[1].id;
    must(files(path) >= 3, 'the log did not roll over');
    forge(path, (d) => { (d.machines as Machines)['agent:a'].run.last = note; });
    forget();
    const said = why(() => machine(path).state()), verdict = keeper.audit(path, RULES);
    return /does not hold the step .* the carry record names as the last of a machine/.test(said)
      && verdict.ok === false && verdict.reason.includes('names a last step of a machine that is not its last');
  });

  inForms(['old'], 'roll: a carry record that names a step of another machine as the last stops the machine', () => {
    // The file the carry record names holds the request, done, but it is a step of the machine
    // "other" of the same owner: this machine does not take the state of another for its own.
    const path = newLog(6);
    must(isOk(machine(path).send('PROPOSE', null, null, when(0))), 'the step');
    must(isOk(machine(path, 'agent:a', 'other').send('PROPOSE', null, null, when(1))), 'the step of the other machine');
    const other = machine(path, 'agent:a', 'other').events()[0].id;
    notes(path, 6, 2);
    const past = older(path);
    must(files(path) >= 3 && past.last('other')!.last === other && past.last('other')!.file === past.last('run')!.file, 'the two steps are not in one older file');
    forge(path, (d) => { (d.machines as Machines)['agent:a'].run.last = other; });
    forget();
    return /does not hold the step .* the carry record names as the last of a machine/.test(why(() => machine(path).state()))
      && why(() => machine(path).send('FAIL', null, null, when(60))).includes('does not hold the step');
  });

  inForms(['old'], 'roll: a log rolled over in the first form of the carry record is refused', () => {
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
      const killed = await child(log, at, 400, -1, -1, Math.floor(random() * 80), round % 2 ? 4 : 1);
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
