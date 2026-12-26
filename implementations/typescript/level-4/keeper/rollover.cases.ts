/**
 * keeper: a log in several files (specs/level-4/keeper/SPEC.md, "A log in several files"; the rules
 * are proved in Lean on a model, `keeper_roll_*` in proofs/lean/Uncode/Level4.lean). 7 Dec 2026.
 *
 * The cases of implementations/python/level-4/keeper/test_keeper_rollover.py, in TypeScript, and
 * the same log written by the two languages in turn. keeper.test.ts runs them (the test runner
 * starts one file for each brick). They use small limits. They show: the log rolls over and every
 * file checks out; a call reads one file however long the history is; nothing is done twice
 * across files; what was pending goes on; a keeper that rolls answers every call as a keeper with
 * one file; a real kill at each moment of a roll-over leaves a log that is not rolled or is
 * rolled, never between; a log with no limit is written as it always was; the checker refuses
 * every forged carry record, in the words of the Python checker; and Python and TypeScript write
 * the same files, byte for byte, and go on from each other's.
 */
import { spawn, spawnSync } from 'node:child_process';
import { copyFileSync, cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, statSync, unlinkSync, utimesSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { Chain, GENESIS, append, build, head } from '../../level-1/chain/index';
import * as gate from '../../level-3/gate/index';
import { KeeperError, Past, RequestInfo, Rules, act, answer, audit, clearDeadLock, count, find, ingest, init, load, openLog, parts, pending, request, requests, resolve, save, setLimit, submit, update } from './index';
import { FORMS, countReads, dieAt, nameOf, when, writeForm, type Form } from './rollover.kit';

// The child of the kill tests: this file started again, with what to do in KEEPER_ROLL_CHILD. It
// files requests named save-<n>, says TRY <n> before each and ACK <n> after. While it files number
// `die`, which is the one that rolls the log over, it kills itself at `moment` (see dieAt).
if (process.env.KEEPER_ROLL_CHILD) {
  const [log, first, many, die, moment] = JSON.parse(process.env.KEEPER_ROLL_CHILD) as [string, number, number, number, number];
  const fs = require('node:fs');
  let n = first;
  dieAt(log, moment, () => n === die);
  for (; n < first + many; n++) {
    fs.writeSync(1, `TRY ${n}\n`);
    request(log, { notes: { approval: false } }, 'agent:a', `save-${n}`, 'notes', null);
    fs.writeSync(1, `ACK ${n}\n`);
  }
  process.exit(0);
}

const ROOT = join(__dirname, '..', '..', '..', '..');
const PY_KEEPER = join(ROOT, 'implementations', 'python', 'level-4', 'keeper', '__init__.py');
// RFC 8032 test key 1: a published test key, not a secret.
const SK = '9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60', PK = 'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a';
const RULES: Rules = { notes: { approval: false },
  wires: { approval: true, approvers: ['person:ana'], keys: { 'person:ana': PK } },
  two: { approval: true, approvers: ['person:ana', 'person:bo', 'person:cy'], needs: 2 } };
const NOTES: Rules = { notes: { approval: false } };
const OK = '{"ok":true,"at":-1,"reason":""}';

const dir = (): string => mkdtempSync(join(tmpdir(), 'keeper-roll-'));
const bytes = (file: string): string => readFileSync(file).toString('latin1');
const stored = (file: string): { log?: Chain; rolled?: Chain; goes_on?: Chain; head: string; limit?: number } => JSON.parse(readFileSync(file, 'utf8'));
/** The records of a file, whichever name they stand under. */
const linksIn = (file: string): Chain => { const it = stored(file); return it[nameOf(it)]!; };
const names = (folder: string): string => readdirSync(folder).sort().join();
const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);
/** The same value, whatever order the names of an object stand in. */
const sorted = (x: unknown): unknown => Array.isArray(x) ? x.map(sorted) : typeof x === 'object' && x !== null ? Object.keys(x).sort().map((name) => [name, sorted((x as Record<string, unknown>)[name])]) : x;
const alike = (a: unknown, b: unknown): boolean => same(sorted(a), sorted(b));
/** The bytes of a file whose first record is changed so and sealed again; the rest of it, its last stamp too, is as it was. */
function resealed(data: string, change: (d: Record<string, unknown>) => void): string {
  const stored = JSON.parse(Buffer.from(data, 'latin1').toString('utf8')) as Record<string, { entry: { detail: Record<string, unknown> }; seal: string }[]>;
  const link = Object.values(stored)[0][0];
  change(link.entry.detail);
  link.seal = build([link.entry])[0].seal;
  return Buffer.from(JSON.stringify(stored, null, 1) + '\n').toString('latin1');
}
const sameFile = (a: string, b: string): boolean => statSync(a).ino === statSync(b).ino && statSync(a).dev === statSync(b).dev;
const why = (fn: () => unknown): string => { try { fn(); return 'accepted'; } catch (e) { return e instanceof KeeperError ? e.message : 'not a KeeperError: ' + (e as Error).message; } };
const whats = (log: string, rules: Rules): string => requests(log, rules).map((q) => q.what).join();
type Machine = { last: string; file: number; steps: number };
const carryOf = (log: string): { file: number; from: string; first: string; records: number; open: RequestInfo[]; ended: gate.EndedRow[]; finished: Record<string, Record<string, string[]>>; slips: string[];
  keys: Record<string, Record<string, [string, number][]>>; machines: Record<string, Record<string, Machine>> } =>
  (load(log, true)[0].entry as { detail: ReturnType<typeof carryOf> }).detail;
/** What a process that dies while the effect runs leaves in the log: the start, and nothing after it. */
const die = (log: string, rules: Rules, id: string, n: number): Chain => update(log, (links) => gate.start(rules, links, id, when(n)), undefined, rules);

/** One finished note: request, start, done. Three records. */
function note(log: string, n: number): string {
  const id = request(log, RULES, 'agent:a', `note-${n}`, 'notes', { n }, when(n));
  if (!same(act(log, RULES, id, (q) => (q.data as { n: number }).n, when(n)), { ok: true, result: n })) throw new Error(`note ${n} was not carried out`);
  return id;
}

/** A log in three files whose newest holds the carry record and one request that nothing refers
 *  to, so that a forger can rewrite the carry and seal the file again. */
function rolled(folder = dir()): { log: string; rules: string; wire: string } {
  const log = join(folder, 'log.json'), rules = join(folder, 'rules.json');
  init(log, 5);
  const wire = request(log, RULES, 'agent:a', 'wire 100', 'wires', { amount: 100 }, when(0));
  note(log, 1);
  request(log, RULES, 'agent:a', 'pad', 'notes', null, when(2)); // five records: full
  note(log, 3);
  request(log, RULES, 'agent:a', 'pad 2', 'notes', null, when(4)); // the carry record and four: full
  request(log, RULES, 'agent:a', 'last', 'notes', null, when(5));
  if (parts(log).map((p) => p.length).join() !== '5,5,2' || !audit(log, RULES).ok) throw new Error('the log of the forgery tests is not in three files');
  writeFileSync(rules, JSON.stringify(RULES));
  return { log, rules, wire };
}

type Detail = ReturnType<typeof carryOf> & Record<string, unknown>;
/** Rewrite the carry record of the newest file and seal the whole file again, as a tamperer who
 *  can compute every stamp would. */
function forge(log: string, change: (d: Detail) => void): void {
  const was = stored(log), name = nameOf(was);
  const entries = JSON.parse(JSON.stringify(was[name]!.map((link) => link.entry))) as { detail: Detail }[];
  change(entries[0].detail);
  const links = build(entries);
  writeFileSync(log, JSON.stringify({ [name]: links, head: head(links), limit: was.limit }));
}

interface Verdict { checker: string; ok: boolean; reason: string; records: number; head: string; files?: number; at?: number }
/** The TypeScript checker, and the Python one, each as a program of its own. */
function checker(log: string, rules: string, python = false): { code: number | null; verdict: Verdict } {
  const out = python ? spawnSync('python3', ['-B', join(ROOT, 'verify', 'verify.py'), log, rules], { encoding: 'utf8' })
    : spawnSync(process.execPath, [...process.execArgv, join(ROOT, 'verify', 'verify.ts'), log, rules], { encoding: 'utf8' });
  if (!out.stdout.trim()) throw new Error(`the ${python ? 'python' : 'typescript'} checker said nothing: ${out.stderr.slice(-300)}`);
  return { code: out.status, verdict: JSON.parse(out.stdout.trim().split('\n').pop()!) };
}
const HAS_PYTHON = spawnSync('python3', ['-c', '']).status === 0;
/** Both checkers refuse, with the same words (and the same place). The reason is given back. */
function refusedByBoth(log: string, rules: string): string {
  const ts = checker(log, rules).verdict, inside = audit(log, RULES);
  if (ts.ok || inside.ok || inside.reason !== ts.reason) return `typescript: ${JSON.stringify(ts)} audit: ${JSON.stringify(inside)}`;
  if (HAS_PYTHON) {
    const py = checker(log, rules, true).verdict;
    if (py.ok || py.reason !== ts.reason || py.at !== ts.at || py.records !== ts.records || py.files !== ts.files) return `python says ${JSON.stringify(py)}, typescript ${JSON.stringify(ts)}`;
  }
  return ts.reason;
}

// The steps of the cross-language cases, carried out by the Python keeper: the same steps as
// `steps` below carries out with this one. Prints the ids and what each step answered.
const PY_STEPS = String.raw`
import importlib.util, json, sys
spec = importlib.util.spec_from_file_location("keeper_cross", sys.argv[1])
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
log, inbox, rules, SK = sys.argv[2], sys.argv[3], json.loads(sys.argv[4]), sys.argv[5]
form, real = sys.argv[8], k._carry
k._carry = lambda rules, old, second=False: real(rules, old, second or form == "old" or (form == "old and new" and (k.gate.carried(old) or {"file": 0})["file"] < 2))
steps, ids, out = json.loads(sys.argv[6]), json.loads(sys.argv[7]), []
def when(n):
    return "2026-12-07T%02d:%02d:%02dZ" % (10 + n // 3600, n // 60 % 60, n % 60)
def boom(q):
    raise RuntimeError("it broke")
for n, step in steps:
    kind = step[0]
    try:
        if kind == "init":
            k.init(log, limit=step[1]); got = "made"
        elif kind == "ask":
            ids.append(k.request(log, rules, "agent:a", "step %d é" % n, step[1], {"n": n, "text": "ü \U0001f600", "key": "k%d" % (n % 3), "machine": "m%d" % (n % 2)}, at=when(n))); got = "asked"
        elif kind in ("approve", "deny"):
            q = k.answer(log, rules, kind, ids[step[1]], step[2], SK if step[2] == "person:ana" else None, at=when(n)); got = [q["status"], q["approvals"]]
        elif kind == "act":
            got = k.act(log, rules, ids[step[1]], lambda q: q["data"], at=when(n))
        elif kind == "failact":
            got = k.act(log, rules, ids[step[1]], boom, at=when(n))
        elif kind == "die":
            k.update(log, lambda links: k.gate.start(rules, links, ids[step[1]], when(n)), rules=rules); got = "died"
        elif kind == "resolve":
            got = k.resolve(log, rules, ids[step[1]], "person:ops", done="seen", at=when(n))["status"]
        elif kind == "slip":
            k.submit(inbox, "agent:far", "slip %d" % step[2], step[1], {"n": step[2]}, at=when(step[2]))
            r = k.ingest(log, rules, inbox, at=when(n))
            ids.extend(t["id"] for t in r["taken"]); got = [len(r["taken"]), len(r["refused"]), r["known"]]
    except k.KeeperError as err:
        got = "refused: " + str(err)
    out.append(got)
print(json.dumps({"ids": ids, "out": out}))
`;
type Step = [number, (string | number)[]];
function pySteps(log: string, inbox: string, todo: Step[], ids: string[], form: Form = 'new'): { ids: string[]; out: unknown[] } {
  const run = spawnSync('python3', ['-B', '-c', PY_STEPS, PY_KEEPER, log, inbox, JSON.stringify(RULES), SK, JSON.stringify(todo), JSON.stringify(ids), form], { encoding: 'utf8' });
  if (run.status !== 0) throw new Error('the Python keeper stopped: ' + run.stderr.slice(-400));
  return JSON.parse(run.stdout);
}
function steps(log: string, inbox: string, todo: Step[], before: string[]): { ids: string[]; out: unknown[] } {
  const ids = [...before], out: unknown[] = [];
  for (const [n, step] of todo) {
    const kind = step[0], id = ids[step[1] as number];
    let got: unknown;
    try {
      if (kind === 'init') { init(log, step[1] as number); got = 'made'; }
      else if (kind === 'ask') { ids.push(request(log, RULES, 'agent:a', `step ${n} é`, step[1] as string, { n, text: 'ü \u{1f600}', key: `k${n % 3}`, machine: `m${n % 2}` }, when(n))); got = 'asked'; }
      else if (kind === 'approve' || kind === 'deny') { const q = answer(log, RULES, kind, id, step[2] as string, step[2] === 'person:ana' ? SK : undefined, when(n)); got = [q.status, q.approvals]; }
      else if (kind === 'act') got = act(log, RULES, id, (q) => q.data, when(n));
      else if (kind === 'failact') got = act(log, RULES, id, () => { throw new Error('it broke'); }, when(n));
      else if (kind === 'die') { die(log, RULES, id, n); got = 'died'; }
      else if (kind === 'resolve') got = resolve(log, RULES, id, 'person:ops', { done: 'seen' }, when(n)).status;
      else if (kind === 'slip') {
        submit(inbox, 'agent:far', `slip ${step[2]}`, step[1] as string, { n: step[2] }, when(step[2] as number));
        const r = ingest(log, RULES, inbox, undefined, when(n));
        ids.push(...r.taken.map((t) => t.id));
        got = [r.taken.length, r.refused.length, r.known];
      } else throw new Error('no such step: ' + kind);
    } catch (e) {
      if (!(e instanceof KeeperError)) throw e;
      got = 'refused: ' + e.message;
    }
    out.push(got);
  }
  return { ids, out };
}
// A history with every kind of record, open requests carried over several files, slips taken and
// taken again, on a log that rolls every 4 records. Every request asked here names a key and a
// machine, so the carry records hold keys and machines (7 Dec 2026).
const HISTORY: Step[] = ([['init', 4], ['ask', 'notes'], ['ask', 'wires'], ['ask', 'two'], ['slip', 'notes', 3], ['act', 0], ['approve', 2, 'person:bo'],
  ['slip', 'wires', 6], ['act', 3], ['approve', 1, 'person:ana'], ['approve', 2, 'person:bo'], ['ask', 'notes'], ['failact', 5], ['act', 0], ['slip', 'notes', 3],
  ['ask', 'notes'], ['die', 6], ['act', 6], ['deny', 4, 'person:ana'], ['act', 1], ['approve', 2, 'person:cy'], ['slip', 'wires', 6], ['resolve', 6],
  ['ask', 'nothing'], ['act', 2], ['ask', 'wires'], ['slip', 'notes', 25], ['act', 8], ['approve', 7, 'agent:a'], ['ask', 'notes'], ['resolve', 0]] as (string | number)[][])
  .map((step, n) => [n, step]);

const KILLED = 'SIGKILL';
function child(log: string, first: number, many: number, dieAt = -1, moment = -1, killAfter = -1): Promise<{ out: string; signal: string | null }> {
  return new Promise((done) => {
    const c = spawn(process.execPath, [...process.execArgv, __filename], { env: { ...process.env, KEEPER_ROLL_CHILD: JSON.stringify([log, first, many, dieAt, moment]) }, stdio: ['ignore', 'pipe', 'inherit'] });
    let out = '', armed = false;
    c.stdout!.on('data', (d: Buffer) => { out += d.toString(); if (killAfter >= 0 && !armed) { armed = true; setTimeout(() => c.kill('SIGKILL'), killAfter); } });
    c.on('close', (_code, signal) => done({ out, signal }));
  });
}
const numbers = (out: string, word: string): number[] => out.split('\n').filter((line) => line.startsWith(word + ' ')).map((line) => Number(line.split(' ')[1]));

export async function rolloverCases(): Promise<{ passed: number; failed: number }> {
  let passed = 0, failed = 0;
  const say = (name: string, ok: boolean, note_ = ''): void => {
    console.log(`${ok ? '✅' : '❌'} ${name}${note_ ? ' — ' + note_ : ''}`);
    if (ok) passed++; else failed++;
  };
  const test = (name: string, fn: () => boolean): void => {
    try { say(name, fn()); } catch (e) { say(name, false, (e as Error).message); }
  };
  /** The case, for logs whose carry records are of each of these forms. */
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

  const must = (ok: boolean, what: string): void => { if (!ok) throw new Error(what); };
  // ---- rolling over ----
  test('roll: a log that passes its limit goes on in a new file', () => {
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 6);
    const empty = bytes(log) === `{\n "log": [],\n "head": "${'0'.repeat(64)}",\n "limit": 6\n}\n`;
    const first = [note(log, 0), note(log, 1)]; // six records: the file is full
    const one = names(folder) === 'log.json' && stored(log).log!.length === 6;
    const full = bytes(log), was = stored(log).head;
    const third = request(log, RULES, 'agent:a', 'note-2', 'notes', null, when(2)); // the seventh record does not fit
    const fresh = stored(log), carry = fresh.goes_on![0].entry as { who: string; what: string; rule: string; when: string; detail: unknown };
    const second = names(folder) === 'log.json,log.json.1' && bytes(log + '.1') === full // the old file is the log as it stood, to the byte
      && Object.keys(fresh).join() === 'goes_on,head,limit' && fresh.limit === 6 && fresh.goes_on!.length === 2
      && [carry.who, carry.what, carry.rule, carry.when].join() === `keeper,carry,carry,${when(1)}`
      && JSON.stringify(carry.detail) === JSON.stringify({ kind: 'carry', file: 1, from: was, first: first[0], records: 6, open: [], ended: first.map((id) => ({ id, who: 'agent:a', rule: 'notes', how: 'done' })) })
      && fresh.goes_on![0].prev === GENESIS && fresh.goes_on![1].seal === third && third === fresh.head
      && JSON.stringify(audit(log, RULES)) === OK && whats(log, RULES) === 'note-0,note-1,note-2'
      && requests(log, RULES).map((q) => q.status).join() === 'done,done,allowed';
    for (let n = 3; n < 9; n++) note(log, n); // and on, through more files
    return empty && one && second && names(folder) === 'log.json,log.json.1,log.json.2,log.json.3,log.json.4'
      && audit(log, RULES).ok && parts(log).map((p) => p.length).join() === '6,6,6,6,5'
      && whats(log, RULES) === [...Array(9).keys()].map((n) => `note-${n}`).join() && count(load(log, true)) === 29;
  });

  inForms(FORMS, 'roll: a request in a rolled log reads one file however long the history', () => {
    // The cost of a call is the records it reads. With the log in several files a request reads
    // the newest file once, whether two files came before it or twenty.
    const fs = require('node:fs'), real = fs.readFileSync;
    const folder = dir(), seen: Record<string, string> = {};
    for (const [name, notes] of [['short', 7], ['long', 67]] as [string, number][]) {
      const log = join(folder, name + '.json');
      init(log, 10);
      for (let n = 0; n < notes; n++) note(log, n);
      const read: string[] = [], held = load(log, true).length;
      fs.readFileSync = (file: unknown, ...rest: unknown[]): unknown => {
        if (typeof file === 'string' && (file === log || /\.json\.[0-9]+$/.test(file))) read.push(file.slice(folder.length + 1));
        return real(file, ...rest);
      };
      try {
        request(log, RULES, 'agent:a', 'one more', 'notes', null, when(100));
      } finally {
        fs.readFileSync = real;
      }
      if (read.join() !== name + '.json' || held > 10) throw new Error(`${name}: read ${read.join()} with ${held} records in the newest file`);
      seen[name] = String(held);
    }
    return parts(join(folder, 'short.json')).length === 3 && parts(join(folder, 'long.json')).length === 23
      && seen.short === seen.long; // both newest files stood at the same place: the history made no difference
  });

  inForms(FORMS, 'roll: a request finished in the first file is not done twice in the third', (form) => {
    const folder = dir(), log = join(folder, 'log.json'), twin = join(folder, 'twin.json');
    init(log, 4);
    init(twin);
    const ran: string[] = [], ids: Record<string, string> = {}, told: Record<string, string> = {};
    for (const path of [log, twin]) {
      ids[path] = request(path, RULES, 'agent:a', 'pay once', 'notes', null, when(0));
      if (!act(path, RULES, ids[path], (q) => { ran.push(q.what); return 'paid'; }, when(1)).ok) return false;
      ids[path + 'failed'] = request(path, RULES, 'agent:a', 'fails', 'notes', null, when(2));
      if (act(path, RULES, ids[path + 'failed'], (): unknown => { throw new Error('no'); }, when(3)).ok) return false;
      for (let n = 4; n < 9; n++) note(path, n);
    }
    const newest = load(log, true);
    const gone = !newest.slice(1).some((link) => (link.entry as { detail: { ref?: string } }).detail.ref === ids[log] || link.seal === ids[log]);
    const calls: [string, (p: string) => unknown][] = [
      ['act', (p) => act(p, RULES, ids[p], () => ran.push('again'))],
      ['act failed', (p) => act(p, RULES, ids[p + 'failed'], () => ran.push('again'))],
      ['resolve', (p) => resolve(p, RULES, ids[p], 'person:ops', { done: 'seen' })],
      ['approve', (p) => answer(p, RULES, 'approve', ids[p], 'person:ana')],
      ['deny failed', (p) => answer(p, RULES, 'deny', ids[p + 'failed'], 'person:ana')]];
    for (const path of [log, twin]) for (const [name, call] of calls) told[path + name] = why(() => call(path));
    // the gate by itself, asked with the newest file and nothing else, refuses as well: it knows of what
    // ended in the file before, and since 26 Dec 2026 not of what ended before that
    const alone = why(() => update(log, (l) => gate.start(RULES, l, ids[log], when(99)), undefined, RULES));
    must(alone === (form === 'old' ? 'gate: not allowed' : 'gate: no such request'), alone);
    const one = find(log, RULES, ids[log].slice(0, 8)); // the request is still found, whole, from the older file
    return parts(log).length >= 3 && parts(twin).length === 1 && gone && ran.join() === 'pay once,pay once' // nothing ran again
      && calls.every(([name]) => told[log + name] === told[twin + name]) // and each refusal says what one file would say
      && told[log + 'act'] === 'keeper: that request is done, not allowed' && told[log + 'act failed'] === 'keeper: that request is failed, not allowed'
      && told[log + 'approve'] === 'gate: no approval needed'
      && [one.what, one.status, one.who, one.when].join() === `pay once,done,agent:a,${when(0)}`
      && same({ ...one, id: ids[twin] }, find(twin, RULES, ids[twin]));
  });

  inForms(FORMS, 'roll: an approval pending across a roll-over still works', () => {
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 5);
    const wire = request(log, RULES, 'agent:a', 'wire 100', 'wires', { amount: 100 }, when(0));
    const pair = request(log, RULES, 'agent:a', 'needs two', 'two', null, when(1));
    answer(log, RULES, 'approve', pair, 'person:bo', undefined, when(2)); // one of two, before the roll-over
    const stuck = request(log, RULES, 'agent:a', 'left started', 'notes', null, when(3));
    die(log, RULES, stuck, 4); // the process dies
    const five = load(log).length === 5;
    note(log, 5); // rolls over
    const carry = carryOf(log);
    const carried = names(folder) === 'log.json,log.json.1'
      && same(carry.open.map((row) => [row.id, row.status, row.approvals]), [[wire, 'waiting', []], [pair, 'waiting', ['person:bo']], [stuck, 'started', []]])
      && same(carry.open[0].data, { amount: 100 }) && same(carry.finished ?? carry.ended, carry.finished ? {} : [])
      && pending(log, RULES).map((q) => q.id).join() === [wire, pair, stuck].join();
    // the same person may not approve twice, across the files
    const refused = why(() => answer(log, RULES, 'approve', pair, 'person:bo', undefined, when(6))).includes('already approved by this person')
      && why(() => answer(log, RULES, 'approve', wire, 'agent:a', SK, when(6))).includes('self approval')
      && why(() => act(log, RULES, wire, () => 'sent', when(6))).includes('not allowed')
      && why(() => act(log, RULES, stuck, () => 'again', when(6))).includes('it will not be run again');
    const allowed = answer(log, RULES, 'approve', wire, 'person:ana', SK, when(7)).status === 'allowed';
    note(log, 8); // rolls over again: the wire is allowed, in a third file
    const third = parts(log).length === 3
      && same(act(log, RULES, wire, (q) => (q.data as { amount: number }).amount, when(9)), { ok: true, result: 100 })
      && answer(log, RULES, 'approve', pair, 'person:cy', undefined, when(10)).approvals.join() === 'person:bo,person:cy'
      && resolve(log, RULES, stuck, 'person:ops', { failed: 'nothing was sent' }, when(11)).status === 'failed'
      && JSON.stringify(audit(log, RULES)) === OK;
    const by = new Map(requests(log, RULES).map((q) => [q.id, q]));
    return five && carried && refused && allowed && third && by.get(wire)!.status === 'done' && by.get(wire)!.approvals.join() === 'person:ana'
      && by.get(pair)!.status === 'allowed' && by.get(stuck)!.status === 'failed';
  });

  inForms(FORMS, 'roll: a slip taken in an old file is not taken twice', () => {
    const folder = dir(), log = join(folder, 'log.json'), inbox = join(folder, 'inbox'), again = join(folder, 'copy');
    init(log, 4);
    const doneSlip = submit(inbox, 'agent:far', 'from afar', 'notes', { n: 1 }, when(0));
    const openSlip = submit(inbox, 'agent:far', 'wire from afar', 'wires', { n: 2 }, when(0));
    cpSync(inbox, again, { recursive: true }); // the same slips come round again later, as after a merge
    const bySlip = new Map(ingest(log, RULES, inbox, undefined, when(1)).taken.map((t) => [t.slip, t.id]));
    if ([...bySlip.keys()].sort().join() !== [doneSlip, openSlip].sort().join()) return false;
    if (!act(log, RULES, bySlip.get(doneSlip)!, () => 'ok', when(2)).ok) return false;
    for (let n = 3; n < 8; n++) note(log, n);
    const carry = carryOf(log), size = count(load(log, true));
    const told = ingest(log, RULES, again, undefined, when(9));
    return parts(log).length >= 3 && new Past(log).took(load(log, true), doneSlip) && carry.open.map((row) => (row.data as { slip: string }).slip).join() === openSlip
      && JSON.stringify(told) === '{"taken":[],"refused":[],"known":2}' && count(load(log, true)) === size && readdirSync(again).length === 0
      && audit(log, RULES).ok;
  });

  test('roll: an open request that names a slip does not stand for it in the next file', () => {
    // BUGS row 521, for the rows a carry record holds: agent:b files a request whose data names the
    // slip of agent:far, and it is still waiting when the log goes on in a new file
    const folder = dir(), log = join(folder, 'log.json'), inbox = join(folder, 'inbox');
    init(log, 4);
    const slip = submit(inbox, 'agent:far', 'wire from afar', 'wires', { n: 2 }, when(0));
    request(log, RULES, 'agent:b', 'wire from afar', 'wires', { slip, asked_at: when(0), payload: { n: 2 } }, when(1));
    for (let n = 2; n < 4; n++) note(log, n);
    const carried = carryOf(log).open.map((row) => (row.data as { slip: string }).slip).join() === slip;
    const told = ingest(log, RULES, inbox, undefined, when(5));
    return carried && told.taken.map((t) => t.slip).join() === slip && told.known === 0 && pending(log, RULES).map((q) => q.who).join() === 'agent:b,agent:far';
  });

  test('roll: a keeper that rolls answers every call as a keeper with one file', () => {
    // keeper_roll_changes_no_answer, on real files: the same calls at the same times on a log that
    // rolls every 3 records and on one that never rolls. Every answer, every refusal and every
    // list of requests must be the same, request for request (the ids differ: an id is a stamp).
    const folder = dir(), paths: Record<string, string> = { rolls: join(folder, 'rolls.json'), one: join(folder, 'one.json') };
    init(paths.rolls, 3);
    init(paths.one);
    const ids: Record<string, string[]> = { rolls: [], one: [] };
    const todo: (string | number)[][] = [['ask', 'notes'], ['ask', 'wires'], ['ask', 'two'], ['act', 0], ['approve', 1, 'person:ana'], ['approve', 2, 'person:bo'],
      ['act', 0], ['act', 2], ['ask', 'notes'], ['approve', 2, 'person:bo'], ['approve', 2, 'agent:a'], ['deny', 2, 'person:cy'],
      ['act', 1], ['approve', 2, 'person:ana'], ['ask', 'wires'], ['fail-act', 3], ['resolve', 3], ['deny', 4, 'person:ana'],
      ['act', 4], ['approve', 4, 'person:ana'], ['ask', 'notes'], ['die', 5], ['act', 5], ['ask', 'nothing'], ['resolve', 5],
      ['act', 1], ['approve', 1, 'person:ana'], ['ask', 'notes'], ['act', 6], ['resolve', 0], ['act', 9]];
    const one = (name: string, step: (string | number)[], n: number): unknown => {
      const path = paths[name], mine = ids[name];
      const id = step[0] !== 'ask' && (step[1] as number) < mine.length ? mine[step[1] as number] : 'f'.repeat(64);
      if (step[0] === 'ask') { mine.push(request(path, RULES, 'agent:a', `step ${n}`, step[1] as string, { n }, when(n))); return 'asked'; }
      if (step[0] === 'approve' || step[0] === 'deny') { const q = answer(path, RULES, step[0], id, step[2] as string, step[2] === 'person:ana' ? SK : undefined, when(n)); return [q.status, q.approvals]; }
      if (step[0] === 'act') return act(path, RULES, id, (q) => q.data, when(n));
      if (step[0] === 'fail-act') return act(path, RULES, id, () => { throw new Error('boom'); }, when(n));
      if (step[0] === 'die') { if (find(path, RULES, id).status !== 'allowed') throw new KeeperError('not allowed'); die(path, RULES, id, n); return 'died'; }
      return resolve(path, RULES, id, 'person:ops', { done: 'seen' }, when(n)).status;
    };
    const rows = (name: string): string => JSON.stringify(requests(paths[name], RULES).map((q) => ({ ...q, id: '' })));
    todo.forEach((step, n) => {
      const got: Record<string, string> = {};
      for (const name of ['rolls', 'one']) {
        try { got[name] = JSON.stringify(one(name, step, n)); } catch (e) { if (!(e instanceof KeeperError)) throw e; got[name] = 'refused: ' + e.message; }
      }
      if (got.rolls !== got.one) throw new Error(`step ${n} (${step.join(' ')}): ${got.rolls} with files, ${got.one} with one`);
      if (rows('rolls') !== rows('one')) throw new Error(`step ${n} (${step.join(' ')}): the requests differ`);
      if (pending(paths.rolls, RULES).map((q) => ids.rolls.indexOf(q.id)).join() !== pending(paths.one, RULES).map((q) => ids.one.indexOf(q.id)).join()) throw new Error(`step ${n}: what is pending differs`);
    });
    return parts(paths.rolls).length >= 5 && parts(paths.one).length === 1 && audit(paths.rolls, RULES).ok && audit(paths.one, RULES).ok
      && ids.rolls.every((a, i) => same({ ...find(paths.rolls, RULES, a), id: ids.one[i] }, find(paths.one, RULES, ids.one[i])));
  });

  test('roll: a call that is refused rolls nothing', () => {
    // keeper_roll_refused_call_changes_no_file: the stamp a user kept stays the last stamp.
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    const id = note(log, 0), full = bytes(log);
    return why(() => request(log, RULES, 'agent:a', 'no such rule', 'nothing', null, when(1))).includes('unknown rule')
      && why(() => act(log, RULES, id, () => 1, when(1))).includes('done, not allowed')
      && JSON.stringify(ingest(log, RULES, join(folder, 'inbox'))) === '{"taken":[],"refused":[],"known":0}'
      && bytes(log) === full && names(folder) === 'log.json';
  });

  // ---- the plain functions ----
  test('roll: load and update without the rules refuse a log in several files', () => {
    // A program that reads the whole history from the one file (the toolbox and the kept machine
    // do) must be refused, not handed the newest file as if it were everything.
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    note(log, 0);
    update(log, (links) => gate.request(RULES, links, 'agent:a', 'plain', 'notes', when(1))); // full, and not rolled
    const plain = names(folder) === 'log.json' && load(log).length === 4;
    request(log, RULES, 'agent:a', 'rolls', 'notes', null, when(2));
    const before = bytes(log);
    return plain && names(folder) === 'log.json,log.json.1' && why(() => load(log)).includes('goes on from an older file')
      && why(() => update(log, (links) => gate.request(RULES, links, 'agent:a', 'plain', 'notes', when(3)))).includes('goes on from an older file')
      && bytes(log) === before && !existsSync(log + '.lock')
      && load(log, true).length === 2 && gate.carried(load(log, true))!.file === 1
      && load(log + '.1').length === 4; // the old file is a whole log of its own
  });

  test('roll: the limit is kept in the file and only a good one is taken', () => {
    const folder = dir(), log = join(folder, 'log.json');
    for (const bad of [1, -3, 2.5, '5', true, 2 ** 53, NaN]) {
      if (!why(() => init(log, bad as number)).includes('a limit is a whole number')) return false;
    }
    if (names(folder) !== '') return false;
    const made = openLog(log, 4) === true && openLog(log, 9) === false && stored(log).limit === 4;
    request(log, RULES, 'agent:a', 'kept', 'notes', null, when(0));
    const kept = stored(log).limit === 4 && Object.keys(stored(log)).join() === 'log,head,limit';
    setLimit(log, 0); // never
    for (let n = 1; n < 4; n++) note(log, n);
    const never = names(folder) === 'log.json' && stored(log).limit === 0 && load(log).length === 10;
    setLimit(log, null);
    const taken = Object.keys(stored(log)).join() === 'log,head' && why(() => setLimit(log, 1)).includes('a limit is a whole number')
      && why(() => save(log, load(log), 1)).includes('a limit is a whole number');
    const was = stored(log);
    for (const bad of [1, '4', 2.5, true]) {
      writeFileSync(log, JSON.stringify({ ...was, limit: bad }));
      if (!why(() => requests(log, RULES)).includes('cannot read a log')) return false;
    }
    return made && kept && never && taken;
  });

  test('roll: setLimit is one writer among the others', () => {
    const log = join(dir(), 'log.json');
    init(log);
    request(log, RULES, 'agent:a', 'first', 'notes', null, when(0));
    // while another writer holds the lock it is refused, and what that writer adds is there after
    let held = '';
    update(log, (links) => {
      held = why(() => setLimit(log, 9, 0));
      return gate.request(RULES, links, 'agent:a', 'second', 'notes', when(1), null);
    }, undefined, RULES);
    const waited = held.includes('is locked by another writer') && whats(log, RULES) === 'first,second' && stored(log).limit === undefined;
    // another writer that saves just before setLimit has the lock loses nothing
    const fs = require('node:fs'), link = fs.linkSync;
    fs.linkSync = (from: string, to: string): void => {
      if (to.endsWith('.lock')) {
        fs.linkSync = link;
        request(log, RULES, 'agent:b', 'third', 'notes', null, when(2));
      }
      link(from, to);
    };
    try { setLimit(log, 9); } finally { fs.linkSync = link; }
    return waited && whats(log, RULES) === 'first,second,third' && stored(log).limit === 9;
  });

  test('roll: a log with no limit is written as it always was', () => {
    // A log from before this change names no limit. It never rolls over, and every byte the keeper
    // writes into it is what the keeper of before wrote: the two keys, in their order.
    const fixture = join(ROOT, 'specs', 'level-4', 'keeper'), rules: Rules = JSON.parse(readFileSync(join(fixture, 'fixture-rules.json'), 'utf8'));
    const folder = dir(), log = join(folder, 'log.json'), plain = join(folder, 'plain.json');
    copyFileSync(join(fixture, 'fixture-log.json'), log);
    const links = load(log);
    if (!audit(log, rules).ok) return false;
    update(log, (old) => old, undefined, rules); // a save that adds nothing
    const asBefore = bytes(log) === Buffer.from(JSON.stringify({ log: links, head: head(links) }, null, 1) + '\n', 'utf8').toString('latin1');
    init(plain);
    const empty = bytes(plain) === `{\n "log": [],\n "head": "${'0'.repeat(64)}"\n}\n`;
    for (let n = 0; n < 12; n++) note(plain, n);
    let rebuilt: Chain = [];
    for (const link of load(plain)) rebuilt = append(rebuilt, link.entry);
    return asBefore && empty && names(folder) === 'log.json,plain.json' && load(plain).length === 36 && Object.keys(stored(plain)).join() === 'log,head'
      && same(rebuilt, load(plain)); // every stamp is the stamp of a plain chain from the start
  });

  test('roll: the links of a rolled file under another name are not read', () => {
    // A file that goes on from another has no "log", and since 26 Dec 2026 no "rolled": a keeper from
    // before either change refuses it whole. The same links under another name are refused by this
    // keeper: the carry record is no record of a log in one file, and not one of the old form.
    const folder = dir(), log = join(folder, 'log.json'), other = join(folder, 'as-log.json');
    init(log, 3);
    note(log, 0); note(log, 1);
    const was = stored(log);
    const both = join(folder, 'both.json'), old = join(folder, 'as-rolled.json');
    writeFileSync(other, JSON.stringify({ log: was.goes_on, head: was.head }));
    writeFileSync(old, JSON.stringify({ rolled: was.goes_on, head: was.head }));
    for (const name of ['log', 'rolled']) {
      writeFileSync(both, JSON.stringify({ [name]: [], goes_on: was.goes_on, head: was.head }));
      must(why(() => load(both, true)).includes('cannot read a log from'), `with ${name}`);
    }
    return Object.keys(was).join() === 'goes_on,head,limit' && Object.keys(stored(log + '.1')).join() === 'log,head,limit'
      && why(() => load(other, true)).includes('does not hold a log') && why(() => load(old, true)).includes('does not hold a log')
      && audit(other, RULES).reason.includes('does not hold a log');
  });

  // ---- real kills at each moment of a roll-over ----
  for (let moment = 0; moment < 7; moment++) {
    await report(`roll: a writer killed at moment ${moment} of a roll-over leaves a log that is rolled or is not`, async () => {
      // The table of kill points in specs/level-neg2/STORAGE.md, "A log that goes on in a new
      // file". Up to the rename of the new file the log is not rolled; from it on it is rolled and
      // the old file is whole. In neither case is anything lost, and the next writer goes on.
      const folder = dir(), log = join(folder, 'log.json');
      init(log, 4);
      for (let n = 0; n < 4; n++) request(log, NOTES, 'agent:a', `save-${n}`, 'notes', null);
      const full = bytes(log);
      const { out, signal } = await child(log, 4, 1, 4, moment);
      if (signal !== KILLED || out.trim() !== 'TRY 4') throw new Error(`the child ended with ${signal} after ${out}`);
      const isRolled = moment >= 5;
      if (!isRolled && bytes(log) !== full) throw new Error('a byte of the log changed'); // not one byte of the log changed
      clearDeadLock(log); // the dead writer's lock, and the files of its own
      const left = names(folder);
      if (left !== (moment < 2 ? 'log.json' : 'log.json,log.json.1')) throw new Error(`left behind: ${left}`);
      if (moment >= 2 && bytes(log + '.1') !== full) throw new Error('the old file is not the log as it stood');
      if (moment >= 2 && moment < 5 && !(sameFile(log, log + '.1') && !('goes_on' in stored(log)))) throw new Error('the second name is not the log itself'); // a second name, which nothing reads
      const sound = JSON.stringify(audit(log, NOTES)) === OK
        && whats(log, NOTES) === [...Array(isRolled ? 5 : 4).keys()].map((n) => `save-${n}`).join() && parts(log).length === (isRolled ? 2 : 1);
      // the next writer goes on: it rolls the log over if the dead one had not
      request(log, NOTES, 'agent:a', 'save-next', 'notes', null);
      const all = requests(log, NOTES);
      return sound && names(folder) === 'log.json,log.json.1' && bytes(log + '.1') === full && !sameFile(log, log + '.1')
        && audit(log, NOTES).ok && parts(log).length === 2 && all[all.length - 1].what === 'save-next' && all.length === (isRolled ? 6 : 5);
    });
  }

  await report('roll: writers killed at moments nobody chose while the log rolls over again and again', async () => {
    // Every save is a roll-over or next to one (a limit of 2), and the kill comes from outside.
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 2);
    let held: number[] = [];
    for (let round = 0; round < 10; round++) {
      const { out, signal } = await child(log, held.length, 400, -1, -1, Math.floor(Math.random() * 150));
      if (signal !== KILLED) throw new Error(`the child ended with ${signal}`);
      const tried = numbers(out, 'TRY'), acked = numbers(out, 'ACK');
      clearDeadLock(log);
      if (JSON.stringify(audit(log, NOTES)) !== OK) throw new Error(`round ${round}: ${audit(log, NOTES).reason}`);
      const got = requests(log, NOTES).map((q) => Number(q.what.split('-')[1]));
      if (got.join() !== [...held, ...acked].join() && got.join() !== [...held, ...tried].join()) throw new Error(`round ${round}: neither the old content nor the new`);
      held = got;
      const files = parts(log).length, left = readdirSync(folder);
      const allowed = new Set(['log.json', ...[...Array(files).keys()].map((n) => `log.json.${n + 1}`)]); // one name ahead may be left
      if (!left.every((name) => allowed.has(name)) || ![...Array(files - 1).keys()].every((n) => left.includes(`log.json.${n + 1}`))) throw new Error(`round ${round}: left behind ${left.join()}`);
    }
    if (held.length <= 10) throw new Error(`only ${held.length} requests were saved between the kills: too few to say anything`);
    return true;
  });

  test('roll: a roll-over whose folder sync fails writes nothing', () => {
    // The old file's new name must be on disk before the new file takes the name of the log: or a
    // power cut could leave the new file with no file before it. So a failed sync there stops the call.
    const fs = require('node:fs'), real = fs.fsyncSync;
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    note(log, 0);
    const full = bytes(log);
    fs.fsyncSync = (fd: number): void => {
      if (fs.fstatSync(fd).isDirectory()) throw Object.assign(new Error('EIO: i/o error, fsync'), { code: 'EIO' });
      real(fd);
    };
    let said: string;
    try {
      said = why(() => request(log, RULES, 'agent:a', 'not written', 'notes', null, when(1)));
    } finally {
      fs.fsyncSync = real;
    }
    const stopped = /could not be put on disk .*nothing was written/.test(said) && !said.includes('is in place')
      && bytes(log) === full && names(folder) === 'log.json,log.json.1' && sameFile(log, log + '.1') && whats(log, RULES) === 'note-0';
    request(log, RULES, 'agent:a', 'written', 'notes', null, when(1));
    return stopped && audit(log, RULES).ok && parts(log).length === 2 && bytes(log + '.1') === full;
  });

  test('roll: a file in the way of the old file is replaced only when it is this log', () => {
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    note(log, 0);
    const full = bytes(log);
    writeFileSync(log + '.1', "somebody's notes\n");
    const stopped = why(() => request(log, RULES, 'agent:a', 'stopped', 'notes', null, when(1))).includes('is in the way')
      && bytes(log) === full && bytes(log + '.1') === "somebody's notes\n" && names(folder) === 'log.json,log.json.1';
    // an earlier length of this very log: what a killed roll-over leaves when a keeper that does not roll wrote since
    unlinkSync(log + '.1');
    save(log + '.1', load(log).slice(0, 2));
    request(log, RULES, 'agent:a', 'goes on', 'notes', null, when(1));
    return stopped && bytes(log + '.1') === full && audit(log, RULES).ok && parts(log).length === 2;
  });

  test('roll: another log in the way of the old file is not replaced', () => {
    // a whole log stands at the name, no longer than this one, and it is not an earlier length of it
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    note(log, 0);
    init(log + '.1');
    request(log + '.1', RULES, 'agent:b', "somebody's note", 'notes', null, when(0));
    const full = bytes(log), theirs = bytes(log + '.1');
    return why(() => request(log, RULES, 'agent:a', 'stopped', 'notes', null, when(1))).includes('is in the way')
      && bytes(log) === full && bytes(log + '.1') === theirs && names(folder) === 'log.json,log.json.1';
  });

  test('roll: a change that adds what no log may hold rolls nothing', () => {
    // the last guard, for a change made by hand, holds at the save that rolls the log over too
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    note(log, 0);
    const full = bytes(log);
    return why(() => update(log, (links) => append(links, { who: 'x', n: 2 ** 53 }), undefined, RULES)).includes('whole number beyond')
      && bytes(log) === full && names(folder) === 'log.json';
  });

  // ---- the checker: no carry record is believed ----
  inForms(FORMS, 'roll: the checker accepts a log in several files and reports its last stamp', () => {
    const { log, rules } = rolled();
    const { code, verdict } = checker(log, rules);
    const want = { checker: 'typescript', files: 3, head: stored(log).head, ok: true, reason: '', records: 12 };
    const old = checker(log + '.1', rules); // the old files are logs of their own, and check out alone
    const py = HAS_PYTHON ? checker(log, rules, true).verdict : null;
    return code === 0 && JSON.stringify(verdict) === JSON.stringify(want) && JSON.stringify(audit(log, RULES)) === OK
      && old.code === 0 && old.verdict.records === 5 && !('files' in old.verdict)
      && (py === null || JSON.stringify(Object.entries({ ...py, checker: 'typescript' }).sort()) === JSON.stringify(Object.entries(want).sort()));
  });

  const ended = (id: string, rule = 'notes'): gate.EndedRow => ({ id, who: 'agent:a', rule, how: 'done' });
  type Forgery = [string, (d: Detail, wire: string) => void, string];
  const FORGERIES: Forgery[] = [
    ['a finished request the old file does not hold', (d) => { d.ended.push(ended('f'.repeat(64))); }, 'claims a finished request the file before it does not show'],
    ['an open request moved to the finished: the wire called done', (d, wire) => { d.open.length = 0; d.ended.push(ended(wire, 'wires')); }, 'claims a finished request the file before it does not show'],
    ['a finished request left out', (d) => { d.ended.shift(); }, 'leaves out a finished request of the file before it'],
    ['another ending', (d) => { d.ended[0].how = 'failed'; }, 'claims a finished request the file before it does not show'],
    ['another asker', (d) => { d.ended[0].who = 'agent:z'; }, 'alters a finished request of the file before it'],
    ['a key', (d) => { d.ended[0].key = 'k1'; }, 'alters a finished request of the file before it'],
    ['a machine', (d) => { d.ended[0].machine = 'run'; }, 'alters a finished request of the file before it'],
    ['a slip', (d) => { d.ended[0].slip = 'a'.repeat(64); }, 'alters a finished request of the file before it'],
    ['an open request dropped', (d) => { d.open.length = 0; }, 'drops an open request of the file before it'],
    ['an open request altered: the amount', (d) => { (d.open[0].data as { amount: number }).amount = 9; }, 'alters an open request of the file before it'],
    ['an open request altered: waiting made allowed', (d) => { d.open[0].status = 'allowed'; }, 'alters an open request of the file before it'],
    ['an open request altered: an approval added', (d) => { d.open[0].approvals.push('person:ana'); }, 'alters an open request of the file before it'],
    ['an open request altered: true where the number 1 stood', (d) => { (d.open[0].data as { amount: unknown }).amount = true; }, 'alters an open request of the file before it'],
    ['an open request nobody asked for', (d) => { d.open.push({ ...d.open[0], id: 'e'.repeat(64), status: 'allowed' }); }, 'holds an open request the file before it does not'],
    ['open requests in another order', (d) => { d.open.reverse(); }, 'does not hold the open requests in their order'],
    ['the count of records changed', (d) => { d.records += 1; }, 'does not count the records before it rightly'],
    ['a field of its own added', (d) => { d.note = 'nothing to see'; }, 'the carry record is not the one the file before it gives'],
  ];
  const OLD_FORGERIES: Forgery[] = [
    ['a finished key the old file does not hold', (d) => { d.finished.notes.done.push('f'.repeat(64)); }, 'claims a finished request the file before it does not show'],
    ['an open request moved to finished: the wire called done', (d, wire) => { d.open.length = 0; d.finished.wires = { done: [wire] }; }, 'claims a finished request the file before it does not show'],
    ['a finished key left out', (d) => { d.finished.notes.done.shift(); }, 'leaves out a finished request of the file before it'],
    ['a finished request filed under another ending', (d) => { d.finished.notes.failed = [d.finished.notes.done.shift()!]; }, 'claims a finished request the file before it does not show'],
    ['a slip claimed as taken', (d) => { d.slips.push('a'.repeat(64)); }, 'does not hold the slips the file before it took'],
    ['a field of its own added', (d) => { d.note = 'nothing to see'; }, 'the carry record is not the one the file before it gives'],
  ];
  for (const [form, forgeries] of [['new', FORGERIES], ['old', OLD_FORGERIES]] as [Form, Forgery[]][]) {
    for (const [name, change, reason] of forgeries) {
      inForms([form], `roll: the checker refuses a carry record that is not what the old file gives: ${name}`, () => {
        const { log, rules, wire } = rolled();
        forge(log, (d) => change(d, wire));
        if (!gate.audit(RULES, load(log, true)).ok) throw new Error('the forged file is not a good log taken alone');
        const said = refusedByBoth(log, rules);
        if (!(said.includes(reason) && said.endsWith(`(in ${log})`))) throw new Error(said);
        return true;
      });
    }
  }

  const NOT_ENDED: [string, (d: Detail) => void][] = [
    ['the finished requests as an object', (d) => { (d as Record<string, unknown>).ended = {}; }],
    ['no finished requests', (d) => { delete (d as Record<string, unknown>).ended; }],
    ['the record of the old form added to it', (d) => { Object.assign(d, { finished: {}, slips: [], keys: {}, machines: {} }); }],
    ['slips', (d) => { d.slips = []; }],
    ['a row with one field more', (d) => { Object.assign(d.ended[0], { what: 'note-3' }); }],
    ['a row with one field less', (d) => { delete (d.ended[0] as Partial<gate.EndedRow>).who; }],
    ['an id that is no id', (d) => { d.ended[0].id = 'k1'; }],
    ['a request that did not end', (d) => { d.ended[0].how = 'allowed'; }],
    ['a key that is a number', (d) => { Object.assign(d.ended[0], { key: 7 }); }],
    ['a slip that is no id', (d) => { d.ended[0].slip = 'mine'; }],
    ['nobody asked', (d) => { d.ended[0].who = ''; }],
  ];
  for (const [name, change] of NOT_ENDED) {
    test(`roll: finished requests that are not well formed are not a log: ${name}`, () => {
      const { log, rules } = rolled();
      forge(log, change);
      const said = refusedByBoth(log, rules);
      return said === `keeper: ${log} does not hold a log` && why(() => load(log, true)) === said
        && (name === 'slips' || !gate.audit(RULES, linksIn(log)).ok); // those are the keeper's own business
    });
  }

  // Until 25 Dec 2026 act believed the carry record, and ran a request put there by hand.
  const FAKE = 'e'.repeat(64);
  const BY_HAND: [string, (d: Detail) => void, (wire: string) => string, string][] = [
    ['a request nobody asked for', (d) => { d.open.push({ ...d.open[0], id: FAKE, status: 'allowed' }); }, () => FAKE, 'holds an open request the file before it does not'],
    ['a waiting request made allowed', (d) => { d.open[0].status = 'allowed'; d.open[0].approvals.push('person:ana'); }, (wire) => wire, 'alters an open request of the file before it'],
  ];
  for (const [name, change, which, reason] of BY_HAND) {
    test(`roll: act runs nothing on a log that does not check out: ${name}`, () => {
      const { log, wire } = rolled(), id = which(wire);
      forge(log, change);
      const before = bytes(log), beside = names(dirname(log));
      let ran = 0;
      const status = find(log, RULES, id).status; // a look still tells what the file says
      const said = why(() => act(log, RULES, id, () => { ran++; }, when(50)));
      if (!said.startsWith(`keeper: the log does not check out, and nothing was run: the carry record ${reason}`)) throw new Error(said);
      return status === 'allowed' && ran === 0 && bytes(log) === before && names(dirname(log)) === beside;
    });
  }

  test('roll: act runs nothing while an older file is missing, and runs once it is back', () => {
    const { log } = rolled(), first = readFileSync(log + '.1');
    const id = pending(log, RULES).find((q) => q.what === 'last')!.id;
    unlinkSync(log + '.1');
    let ran = 0;
    const said = why(() => act(log, RULES, id, () => ++ran, when(50)));
    if (said !== `keeper: the log does not check out, and nothing was run: ${log}.1 is missing: the log goes on from it`) throw new Error(said);
    writeFileSync(log + '.1', first);
    return ran === 0 && same(act(log, RULES, id, () => ++ran, when(50)), { ok: true, result: 1 });
  });

  test('roll: an older file that was checked and then changed stops every action, whatever its times and its length', () => {
    const { log } = rolled(), files = parts(log).length;
    act(log, RULES, pending(log, RULES).find((q) => q.what === 'last')!.id, () => 0, when(10));
    for (let number = 1; number < files; number++) {
      const id = request(log, RULES, 'agent:a', 'again', 'notes', { number }, when(20 + number));
      const file = `${log}.${number}`, good = readFileSync(file), seen = statSync(file);
      const bad = Buffer.from(good.toString('latin1').replace(number === 1 ? 'note-1' : 'note-3', 'note-9'), 'latin1');
      must(bad.length === good.length && !bad.equals(good), 'the file was not changed');
      writeFileSync(file, bad);
      utimesSync(file, seen.atime, seen.mtime);
      let ran = 0;
      const said = why(() => act(log, RULES, id, () => ++ran, when(30)));
      if (ran || !said.startsWith('keeper: the log does not check out, and nothing was run: ')) throw new Error(`${ran} ${said}`);
      writeFileSync(file, good);
      must(same(act(log, RULES, id, () => ++ran, when(30)), { ok: true, result: 1 }), 'the good file is refused');
    }
    return JSON.stringify(audit(log, RULES)) === OK;
  });

  test('roll: what was checked before under one set of rules is not believed under another, nor by an audit', () => {
    // Every file is good under the first rules. Under the second nobody named may approve wires.
    const log = join(dir(), 'log.json'), two: Rules = { ...RULES, two: { approval: true, approvers: ['person:zoe'], needs: 1 } };
    init(log, 5);
    const paid = request(log, RULES, 'agent:a', 'pay', 'two', null, when(0));
    answer(log, RULES, 'approve', paid, 'person:ana', undefined, when(1));
    answer(log, RULES, 'approve', paid, 'person:bo', undefined, when(1));
    act(log, RULES, paid, () => 1, when(2));
    for (let n = 3; n < 8; n++) note(log, n);
    const id = request(log, RULES, 'agent:a', 'again', 'notes', null, when(20));
    must(parts(log).length > 3 && audit(log, RULES).ok && !audit(log, two).ok, 'the two sets of rules judge the log alike');
    let ran = 0;
    const said = why(() => act(log, two, id, () => ++ran, when(21)));
    return ran === 0 && said.startsWith('keeper: the log does not check out') && same(act(log, RULES, id, () => ++ran, when(21)), { ok: true, result: 1 }) && !audit(log, two).ok;
  });

  // The first form of the memory knew the rules by their level 0 hash, which these pairs share.
  const hidden = Object.defineProperty({ approvers: ['person:\ufffd'] }, 'approval', { value: true, enumerable: false });
  const ALIKE: [string, Record<string, unknown>, Record<string, unknown>][] = [
    ['half a character in the name of an approver', { approval: true, approvers: ['person:\ufffd'] }, { 'pay\ufffd': { approval: true, approvers: ['person:\ud800'] } }],
    ['half a character in the name of a rule', { approval: true, approvers: ['person:\ufffd'] }, { 'pay\ud800': { approval: true, approvers: ['person:\ufffd'] } }],
    ['two as a bigint', { approval: true, approvers: ['person:\ufffd', 'person:bo'], needs: 2n }, { 'pay\ufffd': { approval: true, approvers: ['person:\ufffd', 'person:bo'], needs: 2 } }],
    ['a field that does not show', hidden, { 'pay\ufffd': { approvers: ['person:\ufffd'] } }],
  ];
  for (const [name, pay, second] of ALIKE) {
    test(`roll: two tables of rules are never taken for one: ${name}`, () => {
      const log = join(dir(), 'log.json'), good = { notes: { approval: false }, 'pay\ufffd': pay } as unknown as Rules, other = { notes: { approval: false }, ...second } as unknown as Rules;
      init(log, 4);
      let id = request(log, good, 'agent:a', 'pay 9999', 'pay\ufffd', null, when(0)), ran = 0;
      answer(log, good, 'approve', id, 'person:\ufffd', undefined, when(1));
      for (let n = 2; n < 7; n++) {
        act(log, good, id, () => 1, when(n));
        id = request(log, good, 'agent:a', 'note', 'notes', { n }, when(n));
      }
      must(parts(log).length > 3 && audit(log, good).ok && !audit(log, other).ok, 'the two tables judge the log alike');
      const said = why(() => act(log, other, id, () => ++ran, when(9)));
      return ran === 0 && said.startsWith('keeper: the log does not check out, and nothing was run: ') && same(act(log, good, id, () => ++ran, when(9)), { ok: true, result: 1 });
    });
  }

  // The carry record a file starts with is compared with the one the file before gives, not looked
  // through again. The text of one is changed here by hand and no stamp is: what says the same passes,
  // and what no log may hold is refused though it compares equal. audit remembers nothing and act does.
  inForms(['new', 'old'], 'roll: a carry record that says the same in other words passes, and one that no log may hold does not', (form) => {
    const log = join(dir(), 'log.json'), file = `${log}.3`;
    init(log, 4);
    request(log, RULES, 'agent:a', 'pay', 'two', { n: 1, f: 0.5 }, when(0));
    for (let n = 0; n < 8; n++) act(log, RULES, request(log, RULES, 'agent:a', 'note', 'notes', { key: `k${n}`, machine: 'm' }, when(n)), () => n, when(n));
    setLimit(log, 0); // no roll-over from here on
    const good = readFileSync(file, 'utf8'), id = request(log, RULES, 'agent:a', 'last', 'notes', null, when(9)), newest = bytes(log);
    const judged = (name: string, text: string, want: boolean): void => {
      must((text === good) === (name === 'as it was'), `${name}: nothing was changed`);
      writeFileSync(file, text);
      must(audit(log, RULES).ok === want, `${name}: audit`);
      for (let turn = 0; turn < 2; turn++) {
        let ran = 0;
        const said = why(() => act(log, RULES, id, () => ++ran, when(9)));
        must(want ? said === 'accepted' && ran === 1 : said.startsWith('keeper: the log does not check out, and nothing was run: ') && ran === 0, `${name}, turn ${turn}: ${ran} ${said}`);
        writeFileSync(log, newest, 'latin1');
      }
    };
    const put = (want: boolean, pattern: RegExp, text: string): void => judged(text, good.replace(pattern, text), want);
    const records = /"records": (\d+)/, number = /(",\s+)(\d+)(\s+\])/; // number: the file a request with a key ended in
    judged('as it was', good, true);
    put(true, records, '"records":\n$1 ');
    put(true, records, '"r\\u0065cords": $1');
    put(true, records, '"records": 7, "records": $1');
    put(true, /"n": 1/, '"n": 1.0');
    put(true, /"n": 1/, '"n": 1e0');
    put(true, /"f": 0.5/, '"f": 5e-1');
    put(false, records, '"records": $1.0');
    put(false, records, '"records": $1e0');
    put(false, records, '"records": "$1"');
    put(false, records, '"records": $1, "records": 7');
    put(false, records, '"records": $1, "more": null');
    put(false, /"records": \d+,/, '');
    put(false, /"file": 2/, '"file": 2.0');
    if (form === 'old') {
      put(false, number, '$1$2.0$3');
      put(false, number, '$1$2, 1$3');
      put(false, /"steps": (\d+)/, '"steps": $1.0');
    } else {
      put(false, /"how": "done"/, '"how": "failed"');
      put(false, /"machine": "m"/, '"machine": "n"');
      put(false, /"machine": "m"/, '"machine": "m", "more": 1');
    }
    put(false, /"n": 1/, '"n": true');
    put(false, /"n": 1/, '"n": 2');
    put(false, /"n": 1/, '"n": 1, "\\ud800": 1');
    put(false, /"checked": null/, '"checked": false');
    for (const field of ['prev', 'seal']) put(false, new RegExp(`"${field}": "[0-9a-f]{64}"`), `"${field}": "${'a'.repeat(64)}"`);
    const turned = (v: unknown): unknown => (Array.isArray(v) ? v.map(turned) // the names of every object in the other order
      : v !== null && typeof v === 'object' ? Object.fromEntries(Object.entries(v).reverse().map(([name, x]) => [name, turned(x)])) : v);
    judged('turned', JSON.stringify(turned(JSON.parse(good))), true);
    judged('small', JSON.stringify(JSON.parse(good)), true);
    return true;
  });

  test('roll: a file in the middle that was changed and sealed again stops every act', () => {
    // Each file is good by itself, and the newest is the one that follows from the file before it.
    const log = join(dir(), 'log.json'), file = `${log}.3`;
    init(log, 4);
    note(log, 0);
    let id = '';
    for (let n = 0; n < 14; n++) id = request(log, RULES, 'agent:a', 'asked', 'notes', n, when(n)); // no record names another of its file: it can be sealed again
    const good = readFileSync(file);
    must(parts(log).length > 4 && audit(log, RULES).ok, 'the log is not good');
    for (const change of [(d) => { d.records += 1; }, (d) => { d.from = 'a'.repeat(64); }, (d) => { d.first = 'a'.repeat(64); }, (d) => { d.ended = [ended('a'.repeat(64))]; }] as ((d: Detail) => void)[]) {
      forge(file, change);
      let ran = 0;
      must(gate.audit(RULES, load(file, true)).ok, 'the changed file is not good by itself');
      must(!audit(log, RULES).ok, 'the audit accepts it');
      const said = why(() => act(log, RULES, id, () => ++ran, when(40)));
      must(ran === 0 && said.startsWith('keeper: the log does not check out, and nothing was run: '), `${ran} ${said}`);
      writeFileSync(file, good);
    }
    return audit(log, RULES).ok;
  });

  test('roll: a carry record that holds what no log may hold is refused, though it follows', () => {
    // What was asked lies one level deeper in a carry record than in its own. No keeper takes data as
    // deep as this; a forger can write it, and every stamp with it. The request ends in the second file:
    // the carry record of the third holds nothing of it.
    const carry = (links: Chain, file: number, records: number): Chain => append([], { who: 'keeper', what: 'carry', rule: 'carry', when: when(file),
      detail: { kind: 'carry', file, from: head(links), first: links[0].seal, records, open: gate.requests(RULES, links).filter((q) => q.status !== 'done'), ended: gate.requests(RULES, links).filter((q) => q.status === 'done').map((q) => ended(q.id)) } });
    return [105, 106, 107].every((deep) => {
      let data: unknown = 1;
      for (let n = 0; n < deep; n++) data = [data];
      const log = join(dir(), 'log.json'), write = (file: string, field: string, links: Chain): void => writeFileSync(file, JSON.stringify({ [field]: links, head: head(links) }));
      const first = append([], { who: 'agent:a', what: 'note', rule: 'notes', when: when(1), detail: { kind: 'request', data } }), id = first[0].seal;
      const second = gate.done(RULES, gate.start(RULES, carry(first, 1, 1), id, when(2)), id, when(2));
      write(`${log}.1`, 'log', first);
      write(`${log}.2`, 'goes_on', second);
      write(log, 'goes_on', carry(second, 2, 4));
      const told = audit(log, RULES);
      must(told.ok === (deep === 105), `${deep}: ${JSON.stringify(told)}`);
      return true;
    });
  });

  test('roll: act runs at every place in a file, its own roll-over among them', () => {
    const log = join(dir(), 'log.json');
    init(log, 4);
    for (let n = 0; n < 12; n++) {
      const id = request(log, RULES, 'agent:a', 'again', 'notes', { n }, when(n));
      if (!same(act(log, RULES, id, () => n, when(n)), { ok: true, result: n })) throw new Error(String(n));
    }
    return parts(log).length > 8 && JSON.stringify(audit(log, RULES)) === OK;
  });

  test('roll: act runs when another writer rolls the log over after it was checked', () => {
    const log = join(dir(), 'log.json');
    init(log, 4);
    for (let n = 0; n < 3; n++) note(log, n);
    const id = request(log, RULES, 'agent:a', 'mine', 'notes', null, when(9)), files = parts(log).length;
    // the other writer comes in at the first thing act does after the check: making the lock
    const fs = require('node:fs'), link = fs.linkSync;
    let others = 0, checkedBefore = false;
    const { read, stop } = countReads(log);
    fs.linkSync = (from: string, to: string): void => {
      if (others === 0) checkedBefore = read.some(([name]) => name === 'log.json.1'); // so that no writer waits for the check
      if (to.endsWith('.lock') && !others++) for (let n = 0; n < 5; n++) request(log, RULES, 'agent:b', 'other', 'notes', { n }, when(10));
      link(from, to);
    };
    let got: unknown;
    try { got = act(log, RULES, id, () => 'mine', when(11)); } finally { fs.linkSync = link; stop(); }
    return checkedBefore && others > 1 && same(got, { ok: true, result: 'mine' }) && parts(log).length > files + 1 && JSON.stringify(audit(log, RULES)) === OK;
  });

  test('roll: the checker refuses a missing file', () => {
    const { log, rules } = rolled();
    unlinkSync(log + '.1');
    return refusedByBoth(log, rules) === `keeper: ${log}.1 is missing: the log goes on from it`
      && why(() => requests(log, RULES)).includes('is missing')
      && pending(log, RULES).map((q) => q.what).join() === 'wire 100,pad,pad 2,last'; // the newest file still answers what is open
  });

  test('roll: the checker refuses a wrong link', () => {
    const { log, rules } = rolled();
    const good = readFileSync(log + '.2');
    // the file before, cut by one record and sealed again: a good log, with another last stamp
    const links = build(linksIn(log + '.2').slice(0, -1).map((link) => link.entry));
    writeFileSync(log + '.2', JSON.stringify({ goes_on: links, head: head(links) }));
    const cut = refusedByBoth(log, rules) === `keeper: ${log}.2 does not end at the stamp the file after it names: it was changed, cut or replaced`;
    writeFileSync(log + '.2', good);
    const back = checker(log, rules).code === 0;
    forge(log, (d) => { d.from = 'c'.repeat(64); }); // the carry record itself names another stamp
    return cut && back && refusedByBoth(log, rules).includes('does not end at the stamp the file after it names');
  });

  test('roll: the checker refuses files out of their order and a change inside an old file', () => {
    const first = rolled();
    forge(first.log, (d) => { d.file = 1; d.from = stored(first.log + '.1').head; }); // skips the second file
    const skipped = refusedByBoth(first.log, first.rules).includes('the carry record');
    const { log, rules } = rolled();
    const was = stored(log + '.1');
    (was.log![0].entry as { what: string }).what = 'wire 999'; // seals untouched
    writeFileSync(log + '.1', JSON.stringify(was));
    return skipped && refusedByBoth(log, rules) === `broken link (in ${log}.1)` && audit(log, RULES).at === 0;
  });

  test('roll: a carry record anywhere but first is not a gate record', () => {
    const { log } = rolled();
    const links = load(log, true);
    const twice = append(links, { ...(links[0].entry as object), when: (links[links.length - 1].entry as { when: string }).when });
    const second = same(gate.audit(RULES, twice), { ok: false, at: 2, reason: 'not a gate record' });
    setLimit(log, 2); // the newest file, with its two records, is now full
    const before = bytes(log);
    const onlyAdds = why(() => update(log, () => [], undefined, RULES)).includes('may only add records') && bytes(log) === before;
    const bad = JSON.parse(JSON.stringify(links[0].entry));
    bad.detail.open[0].status = 'done';
    return second && onlyAdds && same(gate.audit(RULES, build([bad])), { ok: false, at: 0, reason: 'carry record is not well formed' });
  });

  test('roll: a count written 2.0 is not a count, as in the Python and Go keepers', () => {
    // JavaScript reads 2 and 2.0 as one number and the stamps seal them alike. Python and Go take
    // the limit, the number of the file and the count of records only as whole numbers as written.
    const { log, rules } = rolled();
    const good = readFileSync(log, 'utf8'), as = (from: string, to: string): void => {
      if (!good.includes(from)) throw new Error('not in the file: ' + from);
      writeFileSync(log, good.replace(from, to));
    };
    for (const [from, to] of [['"records": 10', '"records": 10.0'], ['"records": 10', '"records":1e1'], ['"records": 10', '"records": 1.0E+1 '], ['"file": 2', '"file": 2.0'], ['"file": 2', '"file" : 20e-1\n']]) {
      as(from, to);
      const said = refusedByBoth(log, rules);
      if (said !== `keeper: ${log} does not hold a log`) throw new Error(`${to}: ${said}`);
    }
    as('"limit": 5', '"limit": 5.0');
    const limit = refusedByBoth(log, rules);
    if (limit !== `keeper: cannot read a log from ${log}`) throw new Error('limit 5.0: ' + limit);
    // a number written so anywhere else is the number it always was: in data, also under these names
    as('"amount": 100', '"amount": 1.0e2');
    const ts = checker(log, rules), py = HAS_PYTHON ? checker(log, rules, true) : ts;
    const other = join(dir(), 'log.json');
    init(other, 2);
    for (let n = 0; n < 3; n++) request(other, RULES, 'agent:a', `ask ${n}`, 'wires', { file: 7, records: 70, limit: 50 }, when(n));
    const text = readFileSync(other, 'utf8');
    if (!text.includes('"file": 7,') || !text.includes('"goes_on"')) throw new Error('the data is not in the newest file');
    writeFileSync(other, text.split('"file": 7,').join('"file": 7.0,').split('"records": 70,').join('"records": 7e1,').split('"limit": 50').join('"limit": 50.0'));
    const mine = checker(other, rules), theirs = HAS_PYTHON ? checker(other, rules, true) : mine;
    return ts.code === 0 && py.code === 0 && ts.verdict.records === 12 && py.verdict.records === 12 && ts.verdict.files === 3
      && mine.code === 0 && theirs.code === 0 && mine.verdict.records === 4 && theirs.verdict.records === 4 && audit(other, RULES).ok;
  });

  // ---- three gaps found by planting faults in Python (7 Dec 2026) ----
  test('roll: a change that adds nothing to a full file rolls nothing', () => {
    // Planted: "roll whenever the file is full", also when the change added no record. A change
    // that returns the log as it was given it must leave one file, and the stamp a user kept must
    // stay the last stamp.
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 3);
    note(log, 0);
    const was = stored(log).head, full = bytes(log);
    const got = update(log, (fresh) => fresh, undefined, RULES);
    const nothing = same(got, load(log)) && names(folder) === 'log.json' && stored(log).head === was && load(log).length === 3 && bytes(log) === full;
    request(log, RULES, 'agent:a', 'now it rolls', 'notes', null, when(1));
    return nothing && names(folder) === 'log.json,log.json.1' && parts(log).map((p) => p.length).join() === '3,2';
  });

  test('roll: a file that is not the one its number says is refused', () => {
    // Planted: the numbers of the files were not compared. audit still refused, by the carry
    // record; parts, which requests and find read with, did not.
    const { log, rules } = rolled();
    copyFileSync(log + '.2', log + '.3');
    forge(log, (d) => { d.file = 3; }); // the link is right: the copy ends at the same stamp
    return why(() => parts(log)).includes('log.json.3 is not file 3 of the log') && why(() => requests(log, RULES)).includes('is not file 3 of the log')
      && refusedByBoth(log, rules) === `keeper: ${log}.3 is not file 3 of the log`;
  });

  inForms(['new', 'old'], 'roll: a carry record that names a request twice is not well formed', (form) => {
    // Planted: the gate took an open request that stands twice in a carry record. Also here: one
    // that is open and finished at once, and the other shapes the gate refuses.
    const { log, wire } = rolled();
    const carry = load(log, true)[0].entry as { who: string; detail: Detail };
    const bad = (change: (c: { who: string; detail: Detail }) => void): boolean => {
      const copy = JSON.parse(JSON.stringify(carry));
      change(copy);
      return same(gate.audit(RULES, build([copy])), { ok: false, at: 0, reason: 'carry record is not well formed' });
    };
    const finished = form === 'new'
      ? bad((c) => { c.detail.ended.push(ended(wire, 'wires')); }) && bad((c) => { c.detail.ended.push(c.detail.ended[0]); })
      : bad((c) => { c.detail.finished.wires = { done: [wire] }; })
        && bad((c) => { c.detail.finished.notes.done.reverse(); })
        && bad((c) => { c.detail.finished.notes.done.push(c.detail.finished.notes.done[0]); })
        && bad((c) => { c.detail.finished.notes.lost = [wire.replace(/^./, wire[0] === '0' ? '1' : '0')]; })
        && bad((c) => { c.detail.finished.empty = {}; });
    return finished && bad((c) => { c.detail.open.push(JSON.parse(JSON.stringify(c.detail.open[0]))); })
      && bad((c) => { c.who = 'agent:a'; })
      && bad((c) => { (c.detail.open[0] as unknown as Record<string, unknown>).extra = 1; })
      && bad((c) => { c.detail.open[0].approvals = ['person:ana', 'person:ana']; })
      && bad((c) => { (c.detail.open[0] as unknown as Record<string, unknown>).checked = 1; })
      && bad((c) => { c.detail.open[0].when = 'yesterday'; })
      && gate.audit(RULES, build([carry])).ok;
  });

  // ---- the keys and the machines in the carry record ----
  // (7 Dec 2026) The carry record of the old form names every finished request that was asked with a
  // key, under who asked and the key, with the number of the file it ended in; and for each machine its
  // last step, the file that step was done in and how many steps there are. (26 Dec 2026) The new form
  // says of each request that ended in the one file before whose it was, its key and its machine. The
  // toolbox and the kept machine of level 5 look both up through Past. The cases of the Python keeper, here.
  /** One tool call asked with a key and carried out: request, start, done. */
  const call = (log: string, who: string, key: string, n: number): string => {
    const id = request(log, RULES, who, 'call', 'notes', { tool: 't', args: n, key }, when(n));
    if (!same(act(log, RULES, id, () => n, when(n)), { ok: true, result: n })) throw new Error(`call ${n} was not carried out`);
    return id;
  };
  const askStep = (log: string, who: string, machine: string, n: number, key: string | null = null): string =>
    request(log, RULES, who, 'event', 'notes', { machine, n, event: 'GO', payload: null, key }, when(n));
  /** One step of a machine as the kept machine records it: request, start, done with the state. */
  const step = (log: string, who: string, machine: string, n: number, key: string | null = null): string => {
    const id = askStep(log, who, machine, n, key);
    if (!act(log, RULES, id, () => ({ state: `s${n}`, context: {} }), when(n)).ok) throw new Error(`step ${n} was not carried out`);
    return id;
  };

  test('keys: what ended in the file before is named in its order, with key, machine and slip', () => {
    const folder = dir(), log = join(folder, 'log.json'), inbox = join(folder, 'inbox');
    init(log, 13);
    const early = request(log, RULES, 'agent:b', 'asked first, done last', 'notes', { key: 'e', n: 1 }, when(0));
    const a = call(log, 'agent:a', 'k1', 0), st = step(log, 'agent:a', 'run', 1, 'k1');
    const slip = submit(inbox, 'agent:far', 'from afar', 'notes', { key: 'inside', n: 1 }, when(1));
    const far = ingest(log, RULES, inbox, undefined, when(2)).taken[0].id;
    const odd = request(log, RULES, 'agent:a', 'odd', 'notes', { key: 7, machine: null, slip: 'x' }, when(3));
    const wire = request(log, RULES, 'agent:a', 'wire', 'wires', null, when(3));
    answer(log, RULES, 'deny', wire, 'person:ana', SK, when(4));
    act(log, RULES, odd, () => 1, when(4));
    must(load(log).length === 13, 'the first file is not full');
    die(log, RULES, early, 5); // rolls over
    const d = carryOf(log);
    must(JSON.stringify(d.ended) === JSON.stringify([{ id: a, who: 'agent:a', rule: 'notes', how: 'done', key: 'k1' }, { id: st, who: 'agent:a', rule: 'notes', how: 'done', key: 'k1', machine: 'run' },
      { id: odd, who: 'agent:a', rule: 'notes', how: 'done' }, { id: wire, who: 'agent:a', rule: 'wires', how: 'denied' }]), JSON.stringify(d.ended));
    must(d.open.map((row) => row.id).join() === [early, far].join() && (d.open[1].data as { slip: string }).slip === slip, 'the open requests');
    act(log, RULES, far, () => 1, when(6));
    update(log, (links) => gate.done(RULES, links, early, when(7)), undefined, RULES);
    for (let n = 8; n < 12; n++) note(log, n);
    const then = carryOf(log); // the two that were carried open ended in the second file: first, in the order they were asked
    return then.file === 2 && JSON.stringify(then.ended.slice(0, 2)) === JSON.stringify([{ id: early, who: 'agent:b', rule: 'notes', how: 'done', key: 'e' },
      { id: far, who: 'agent:far', rule: 'notes', how: 'done', slip }]) && audit(log, RULES).ok;
  });

  inForms(FORMS, 'keys: the keys and the machines are found with their files', (form) => {
    const log = join(dir(), 'log.json');
    const at = (who: string, name: string): unknown => { const past = new Past(log), newest = load(log, true); return [past.lastStep(newest, who, name), past.steps(newest, who, name)]; };
    const under = (who: string, key: string): unknown => new Past(log).keyed(load(log, true), who, key);
    init(log, 6);
    const a1 = call(log, 'agent:a', 'k1', 0), s1 = step(log, 'agent:a', 'run', 1, 'k1'); // six records: full
    const b1 = call(log, 'agent:b', 'k1', 2); // the second file: the carry record and three
    must(same(under('agent:a', 'k1'), [[a1, 1], [s1, 1]]) && same(at('agent:a', 'run'), [{ last: s1, file: 1 }, 1]), 'the first file');
    const wire = request(log, RULES, 'agent:a', 'pay', 'two', { tool: 'pay', args: 1, key: 'k2' }, when(3));
    const s2 = askStep(log, 'agent:a', 'run', 4); // six records: full, and the step is asked and not done
    must(act(log, RULES, s2, () => ({ state: 's4', context: {} }), when(4)).ok, 'the step asked in the second file'); // done in the third file
    must(carryOf(log).open.map((row) => row.id).join() === [wire, s2].join() && same(under('agent:a', 'k2'), []) && same(under('agent:b', 'k1'), [[b1, 2]]), 'an open request is in `open`');
    must(same(at('agent:a', 'run'), [{ last: s1, file: 1 }, 1]), 'a step that is not done is no step yet');
    answer(log, RULES, 'deny', wire, 'person:ana', undefined, when(5));
    const failed = request(log, RULES, 'agent:a', 'call', 'notes', { tool: 't', args: 6, key: 'k2' }, when(6));
    must(act(log, RULES, failed, (): unknown => { throw new Error('no'); }, when(6)).ok === false, 'the call that fails'); // its start fills the third file, its failure is in the fourth
    const o1 = step(log, 'agent:b', 'other', 7);
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(8)); // six
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(9)); // the fifth file
    must(same(under('agent:a', 'k1'), [[a1, 1], [s1, 1]]) && same(under('agent:a', 'k2'), [[wire, 3], [failed, 4]]) && same(under('agent:b', 'k1'), [[b1, 2]])
      && same(under('agent:b', 'k2'), []) && same(under('__proto__', 'k1'), []) && same(under('agent:a', '__proto__'), []), 'the keys at the end');
    must(same(at('agent:a', 'run'), [{ last: s2, file: 3 }, 2]) && same(at('agent:b', 'other'), [{ last: o1, file: 4 }, 1]) && same(at('agent:a', 'other'), [null, 0]), 'the machines at the end');
    const past = new Past(log), newest = load(log, true), all = new Map(past.startsWith(newest, '').map((x) => [x.id, x.how]));
    return past.where(newest, failed) === (form === 'old' ? null : 4) && past.where(newest, a1) === (form === 'new' ? 1 : null)
      && ([[wire, 'denied'], [failed, 'failed'], [a1, 'done'], [s2, 'done']] as const).every(([id, how]) => all.get(id) === how)
      && JSON.stringify(audit(log, RULES)) === OK && parts(log).length === 5;
  });

  inForms(['old'], 'keys: the carry record names the keys and the machines with their files', () => {
    const log = join(dir(), 'log.json');
    init(log, 6);
    const a1 = call(log, 'agent:a', 'k1', 0);
    const s1 = step(log, 'agent:a', 'run', 1, 'k1'); // six records: full
    const b1 = call(log, 'agent:b', 'k1', 2); // the second file: the carry record and three
    let d = carryOf(log);
    must(d.file === 1 && same(d.keys, { 'agent:a': { k1: [[a1, 1], [s1, 1]] } }) && alike(d.machines, { 'agent:a': { run: { last: s1, file: 1, steps: 1 } } }), 'the first carry record');
    const wire = request(log, RULES, 'agent:a', 'pay', 'two', { tool: 'pay', args: 1, key: 'k2' }, when(3));
    const s2 = askStep(log, 'agent:a', 'run', 4); // six records: full, and the step is asked and not done
    must(act(log, RULES, s2, () => ({ state: 's4', context: {} }), when(4)).ok, 'the step asked in the second file'); // done in the third file
    d = carryOf(log);
    must(d.file === 2 && d.open.map((row) => row.id).join() === [wire, s2].join(), 'the open requests of the second carry record');
    must(same(d.keys, { 'agent:a': { k1: [[a1, 1], [s1, 1]] }, 'agent:b': { k1: [[b1, 2]] } }), 'an open request is in `open`, not under its key');
    must(alike(d.machines, { 'agent:a': { run: { last: s1, file: 1, steps: 1 } } }), 'a step that is not done is no step yet');
    answer(log, RULES, 'deny', wire, 'person:ana', undefined, when(5));
    const failed = request(log, RULES, 'agent:a', 'call', 'notes', { tool: 't', args: 6, key: 'k2' }, when(6));
    must(act(log, RULES, failed, (): unknown => { throw new Error('no'); }, when(6)).ok === false, 'the call that fails'); // its start fills the third file, its failure is in the fourth
    d = carryOf(log);
    must(d.file === 3 && d.open[0].id === failed, 'the third carry record');
    must(same(d.keys, { 'agent:a': { k1: [[a1, 1], [s1, 1]], k2: [[wire, 3]] }, 'agent:b': { k1: [[b1, 2]] } }), 'a denied request is under its key');
    must(alike(d.machines, { 'agent:a': { run: { last: s2, file: 3, steps: 2 } } }), 'asked in the second file, done in the third');
    const o1 = step(log, 'agent:b', 'other', 7);
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(8)); // six
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(9)); // the fifth file
    d = carryOf(log);
    return d.file === 4 && same(d.keys, { 'agent:a': { k1: [[a1, 1], [s1, 1]], k2: [[wire, 3], [failed, 4]] }, 'agent:b': { k1: [[b1, 2]] } })
      && alike(d.machines, { 'agent:a': { run: { last: s2, file: 3, steps: 2 } }, 'agent:b': { other: { last: o1, file: 4, steps: 1 } } })
      && JSON.stringify(audit(log, RULES)) === OK && parts(log).length === 5;
  });

  /** A log in three files whose newest holds the carry record and one request that nothing refers
   *  to. The two files before it hold two keys and a machine of two steps. */
  const rolledWithKeys = (): { log: string; rules: string; ids: Record<string, string> } => {
    const folder = dir(), log = join(folder, 'log.json'), rules = join(folder, 'rules.json');
    init(log, 7);
    const a1 = call(log, 'agent:a', 'k1', 0);
    const s1 = step(log, 'agent:a', 'run', 1);
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(2)); // seven records: full
    const a2 = call(log, 'agent:a', 'k2', 3);
    const s2 = step(log, 'agent:a', 'run', 4); // the carry record and six: full
    request(log, RULES, 'agent:a', 'last', 'notes', null, when(5));
    const past = new Past(log), newest = load(log, true);
    must(parts(log).map((part) => part.length).join() === '7,7,2' && audit(log, RULES).ok, 'the log of the key forgeries is not in three files');
    must(same(past.keyed(newest, 'agent:a', 'k1'), [[a1, 1]]) && same(past.keyed(newest, 'agent:a', 'k2'), [[a2, 2]])
      && same(past.lastStep(newest, 'agent:a', 'run'), { last: s2, file: 2 }) && past.steps(newest, 'agent:a', 'run') === 2, 'the carry record of the key forgeries');
    writeFileSync(rules, JSON.stringify(RULES));
    return { log, rules, ids: { a1, s1, a2, s2 } };
  };

  const ENDED_FORGERIES: [string, (rows: gate.EndedRow[]) => void, string][] = [
    ['a key dropped', (rows) => { delete rows[0].key; }, 'alters a finished request'],
    ['another key', (rows) => { rows[0].key = 'k9'; }, 'alters a finished request'],
    ['a key given to a step', (rows) => { rows[1].key = 'k1'; }, 'alters a finished request'],
    ['a machine dropped', (rows) => { delete rows[1].machine; }, 'alters a finished request'],
    ['another machine', (rows) => { rows[1].machine = 'ghost'; }, 'alters a finished request'],
    ['the steps given to another asker', (rows) => { rows[1].who = 'agent:z'; }, 'alters a finished request'],
    ['another order', (rows) => { rows.reverse(); }, 'does not hold the finished requests in their order'],
  ];
  for (const [name, change, reason] of ENDED_FORGERIES) {
    test(`keys: the checker refuses a finished request with another key or machine: ${name}`, () => {
      const { log, rules, ids } = rolledWithKeys();
      must(carryOf(log).ended.map((row) => row.id).join() === [ids.a2, ids.s2].join(), 'what ended in the second file');
      forge(log, (d) => change(d.ended));
      const said = refusedByBoth(log, rules);
      if (!(said.includes(reason) && said.endsWith(`(in ${log})`))) throw new Error(said);
      return true;
    });
  }

  const KEY_FORGERIES: [string, (d: Detail, ids: Record<string, string>) => void, string][] = [
    ['a request under a key moved to another file', (d) => { d.keys['agent:a'].k1[0][1] = 2; }, 'names another file than the one a request ended in'],
    ['a key dropped', (d) => { delete d.keys['agent:a'].k2; }, 'leaves out a request asked with a key'],
    ['every key dropped', (d) => { d.keys = {}; }, 'leaves out a request asked with a key'],
    ['a key added', (d) => { d.keys['agent:a'].k9 = [['f'.repeat(64), 1]]; }, 'names under a key a request the files before it do not show'],
    ['a step named as a keyed request', (d, ids) => { d.keys['agent:a'].k1.push([ids.s1, 1]); }, 'names under a key a request the files before it do not show'],
    ['a request moved under another key', (d) => { d.keys['agent:a'].k9 = d.keys['agent:a'].k2; delete d.keys['agent:a'].k2; }, 'does not hold the keys of the files before it'],
    ['the keys given to another asker', (d) => { d.keys = { 'agent:z': d.keys['agent:a'] }; }, 'does not hold the keys of the files before it'],
    ['a wrong count of steps', (d) => { d.machines['agent:a'].run.steps = 3; }, 'does not count the steps of a machine rightly'],
    ['a wrong last step', (d, ids) => { d.machines['agent:a'].run.last = ids.s1; }, 'names a last step of a machine that is not its last'],
    ['the last step in another file', (d) => { d.machines['agent:a'].run.file = 1; }, 'names another file than the one the last step of a machine is in'],
    ['a machine dropped', (d) => { d.machines = {}; }, 'leaves out a machine of the files before it'],
    ['a machine added', (d, ids) => { d.machines['agent:a'].ghost = { last: ids.s1, file: 1, steps: 1 }; }, 'holds a machine the files before it do not'],
  ];
  for (const [name, change, reason] of KEY_FORGERIES) {
    inForms(['old'], `keys: the checker refuses forged keys and machines: ${name}`, () => {
      const { log, rules, ids } = rolledWithKeys();
      forge(log, (d) => change(d, ids));
      if (!gate.audit(RULES, load(log, true)).ok) throw new Error('the forged file is not a good log taken alone');
      const said = refusedByBoth(log, rules);
      if (!(said.includes(reason) && said.endsWith(`(in ${log})`))) throw new Error(said);
      return true;
    });
  }

  inForms(['old'], 'keys: the words of a forged carry record are the words of the Python checker, id and numbers too', () => {
    // refusedByBoth above holds the two checkers to the same words when python3 is here. These are
    // the words themselves, so that they are held without it.
    const said = (change: (d: Detail, ids: Record<string, string>) => void): [string, Record<string, string>] => {
      const { log, ids } = rolledWithKeys();
      forge(log, (d) => change(d, ids));
      const verdict = audit(log, RULES);
      return [verdict.reason.replace(` (in ${log})`, ''), Object.fromEntries(Object.entries(ids).map(([name, id]) => [name, id.slice(0, 12)]))];
    };
    const [moved, i] = said((d) => { d.keys['agent:a'].k1[0][1] = 2; });
    const [twice] = said((d) => { d.keys['agent:a'].k2.push([d.keys['agent:a'].k1[0][0], 2]); }); // named twice: it counts with its smallest file
    const [added] = said((d) => { d.keys['agent:a'].k9 = [['f'.repeat(64), 1]]; d.keys['agent:a'].k8 = [['e'.repeat(64), 1]]; });
    const [left] = said((d) => { d.keys = {}; });
    const [gone] = said((d) => { d.machines = {}; });
    const [last] = said((d, ids) => { d.machines['agent:a'].run.last = ids.s1; });
    const [file] = said((d) => { d.machines['agent:a'].run.file = 1; });
    const [count] = said((d) => { d.machines['agent:a'].run.steps = 3; });
    const [ghost] = said((d, ids) => { d.machines['agent:a'].ghost = { last: ids.a1, file: 1, steps: 1 }; });
    const [both] = said((d) => { d.keys['agent:a'].k1[0][1] = 2; d.machines = {}; d.records += 1; }); // the count of records is told first
    const [keysFirst] = said((d) => { d.keys['agent:a'].k1[0][1] = 2; d.machines = {}; });
    const firstLeft = [i.a1, i.a2].sort()[0];
    const want = [`the carry record names another file than the one a request ended in (${i.a1}: 2 for 1)`,
      'the carry record does not hold the keys of the files before it',
      'the carry record names under a key a request the files before it do not show (eeeeeeeeeeee)',
      `the carry record leaves out a request asked with a key (${firstLeft})`,
      `the carry record leaves out a machine of the files before it (last step ${i.s2})`,
      `the carry record names a last step of a machine that is not its last (${i.s1} for ${i.s2})`,
      `the carry record names another file than the one the last step of a machine is in (${i.s2}: 1 for 2)`,
      `the carry record does not count the steps of a machine rightly (${i.s2}: 3 for 2)`,
      `the carry record holds a machine the files before it do not (last step ${i.a1})`,
      'the carry record does not count the records before it rightly',
      `the carry record names another file than the one a request ended in (${i.a1}: 2 for 1)`];
    const got = [moved, twice, added, left, gone, last, file, count, ghost, both, keysFirst];
    const at = got.findIndex((text, n) => text !== want[n]);
    if (at >= 0) throw new Error(`${got[at]} for ${want[at]}`);
    return true;
  });

  const BAD_SHAPES: [string, (d: Detail) => void][] = [
    ['a file the log does not have yet', (d) => { d.keys['agent:a'].k1[0][1] = 3; }],
    ['the files of one key going down', (d) => { d.keys['agent:a'].k1 = [['f'.repeat(64), 2], ['e'.repeat(64), 1]]; }],
    ['a key with no request', (d) => { d.keys['agent:a'].k9 = []; }],
    ['an asker with no key', (d) => { d.keys['agent:z'] = {}; }],
    ['an asker with no name', (d) => { d.keys[''] = d.keys['agent:a']; }],
    ['a pair that is not an id and a file', (d) => { (d.keys['agent:a'] as Record<string, unknown>).k1 = [['k1', 1]]; }],
    ['a pair of three', (d) => { (d.keys['agent:a'].k1[0] as unknown[]).push(1); }],
    ['true for the file', (d) => { (d.keys['agent:a'].k1[0] as unknown[])[1] = true; }],
    ['the file 0', (d) => { d.keys['agent:a'].k1[0][1] = 0; }],
    ['a machine of no steps', (d) => { d.machines['agent:a'].run.steps = 0; }],
    ['a machine in a file the log does not have yet', (d) => { d.machines['agent:a'].run.file = 3; }],
    ['a machine with one field more', (d) => { (d.machines['agent:a'].run as unknown as Record<string, unknown>).state = 's9'; }],
    ['a machine whose last step is not an id', (d) => { d.machines['agent:a'].run.last = 'run'; }],
    ['a machine of an asker with no name', (d) => { d.machines[''] = d.machines['agent:a']; }],
    ['an asker with no machine', (d) => { d.machines['agent:z'] = {}; }],
    ['the keys as a list', (d) => { (d as Record<string, unknown>).keys = []; }],
    ['the machines as nothing', (d) => { (d as Record<string, unknown>).machines = null; }],
    ['no machines', (d) => { delete (d as Record<string, unknown>).machines; }],
    ['no keys', (d) => { delete (d as Record<string, unknown>).keys; }],
  ];
  for (const [name, change] of BAD_SHAPES) {
    inForms(['old'], `keys: keys or machines that are not well formed are not a log: ${name}`, () => {
      const { log, rules } = rolledWithKeys();
      forge(log, change);
      const said = refusedByBoth(log, rules);
      if (said !== `keeper: ${log} does not hold a log`) throw new Error(said);
      return why(() => load(log, true)) === said && why(() => request(log, RULES, 'agent:a', 'more', 'notes', null, when(9))) === said;
    });
  }

  inForms(['old'], 'keys: a file of a key or the steps of a machine written 1.0 are not counts, as in the Python keeper', () => {
    // The stamps seal 1 and 1.0 alike and JavaScript reads them as one number: the text is asked.
    const { log, rules } = rolledWithKeys();
    const good = readFileSync(log, 'utf8');
    const spellings: [RegExp, string][] = [[/("[0-9a-f]{64}",\s+)1(\s+\])/, '$11.0$2'], [/("[0-9a-f]{64}",\s+)2(\s+\])/, '$120e-1$2'], [/"steps": 2/, '"steps": 2.0'], [/"steps": 2/, '"steps":2E0'],
      [/("last": "[0-9a-f]{64}",\s+"file": 2)/, '$1.0']];
    for (const [from, to] of spellings) {
      if (!from.test(good)) throw new Error('not in the file: ' + from);
      writeFileSync(log, good.replace(from, to));
      const said = refusedByBoth(log, rules);
      if (said !== `keeper: ${log} does not hold a log`) throw new Error(`${to}: ${said}`);
    }
    // the same spellings in the data of a request are the numbers they always were
    writeFileSync(log, good);
    request(log, RULES, 'agent:a', 'numbers', 'notes', { steps: 2, list: [1, 2] }, when(6));
    const text = readFileSync(log, 'utf8');
    if (!/"steps": 2,\s+"list": \[\s+1,\s+2\s+\]/.test(text)) throw new Error('the data is not in the newest file');
    writeFileSync(log, text.replace(/"steps": 2,(\s+"list": \[\s+)1,(\s+)2(\s+\])/, '"steps": 2.0,$11.0,$22e0$3'));
    const ts = checker(log, rules), py = HAS_PYTHON ? checker(log, rules, true) : ts;
    return ts.code === 0 && py.code === 0 && audit(log, RULES).ok;
  });

  inForms(['old'], 'keys: a log rolled over in the first form of the carry record is refused by name', () => {
    // The carry record gained its keys and machines the day it was made. A log rolled over by the
    // keeper of that morning (never in a release) has a carry record without them. It is not read.
    const { log, rules } = rolledWithKeys();
    forge(log, (d) => { delete (d as Record<string, unknown>).keys; delete (d as Record<string, unknown>).machines; });
    must(gate.audit(RULES, load(log + '.1')).ok, 'the first file is a log of its own, as before');
    const words = `keeper: ${log} starts with a carry record of the first form, without "keys" and "machines": no released keeper wrote that form, and this keeper does not read it`;
    const before = bytes(log);
    const calls: (() => unknown)[] = [() => load(log, true), () => parts(log), () => pending(log, RULES), () => request(log, RULES, 'agent:a', 'more', 'notes', null, when(9)),
      () => update(log, (links) => links, undefined, RULES)];
    for (const one of calls) {
      const said = why(one);
      if (said !== words) throw new Error(said);
    }
    const said = refusedByBoth(log, rules);
    return bytes(log) === before && said === words;
  });

  for (let moment = 0; moment < 7; moment++) {
    await report(`keys: a writer killed at moment ${moment} of a roll-over leaves the keys and machines right`, async () => {
      const log = join(dir(), 'log.json');
      init(log, 6);
      const a1 = call(log, 'agent:a', 'k1', 0);
      const s1 = step(log, 'agent:a', 'run', 1, 'k1');
      const full = bytes(log);
      const { out, signal } = await child(log, 6, 1, 6, moment);
      if (signal !== KILLED || out.trim() !== 'TRY 6') throw new Error(`the child ended with ${signal} after ${out}`);
      clearDeadLock(log);
      const isRolled = moment >= 5;
      must(JSON.stringify(audit(log, RULES)) === OK && parts(log).length === (isRolled ? 2 : 1), 'the log after the kill');
      must(isRolled || bytes(log) === full, 'a byte of the log changed');
      request(log, RULES, 'agent:a', 'next', 'notes', null, when(9)); // rolls the log over if the dead writer had not
      return carryOf(log).file === 1 && same(carryOf(log).ended, [{ ...ended(a1), key: 'k1' }, { ...ended(s1), key: 'k1', machine: 'run' }])
        && audit(log, RULES).ok && bytes(log + '.1') === full;
    });
  }

  inForms(['new', 'old'], 'keys: a step that failed is under its key and is not counted as a step', () => {
    // Found by a planted fault, 7 Dec 2026: the Go keeper counting every finished request of a
    // machine went through the Go tests, and only the comparison with the Lean definition saw it.
    const log = join(dir(), 'log.json');
    init(log, 6);
    const failed = askStep(log, 'agent:a', 'other', 0, 'kf');
    must(act(log, RULES, failed, (): unknown => { throw new Error('it did not work'); }, when(0)).ok === false, 'the step that fails');
    const done = step(log, 'agent:a', 'run', 1); // six records: full
    request(log, RULES, 'agent:a', 'last', 'notes', null, when(2));
    const past = new Past(log), newest = load(log, true);
    return same(past.keyed(newest, 'agent:a', 'kf'), [[failed, 1]]) && past.lastStep(newest, 'agent:a', 'other') === null && past.steps(newest, 'agent:a', 'other') === 0
      && same(past.lastStep(newest, 'agent:a', 'run'), { last: done, file: 1 }) && past.steps(newest, 'agent:a', 'run') === 1 && audit(log, RULES).ok;
  });

  inForms(['new', 'old'], 'keys: a key, a machine or an asker named like a part of every object is a name like any other', (form) => {
    // "__proto__", "constructor", "toString": in JavaScript a plain assignment under such a name
    // is lost or meets what every object has. The Python keeper has no such names; the files must
    // be the same. Also: data that is no object, a key that is no text, a machine that is no text.
    const folder = dir(), log = join(folder, 'log.json'), rules = join(folder, 'rules.json');
    writeFileSync(rules, JSON.stringify(RULES));
    init(log, 6);
    const data = JSON.parse('{"__proto__": {"key": "stolen", "machine": "stolen"}, "n": 1}') as unknown; // no key of its own
    const plain = request(log, RULES, 'agent:a', 'plain', 'notes', data, when(0));
    must(act(log, RULES, plain, () => 1, when(0)).ok, 'the plain request');
    const odd = request(log, RULES, '__proto__', 'odd', 'notes', { key: '__proto__', machine: 'constructor' }, when(1));
    must(act(log, RULES, odd, () => 1, when(1)).ok, 'the odd request'); // six records: full
    const text = request(log, RULES, 'toString', 'text', 'notes', 'key', when(2));
    must(act(log, RULES, text, () => 1, when(2)).ok, 'the request whose data is a text');
    const numbers = request(log, RULES, 'toString', 'numbers', 'notes', { key: 7, machine: ['run'] }, when(3));
    must(act(log, RULES, numbers, () => 1, when(3)).ok, 'the request whose key is a number'); // the carry record and six: full
    const again = request(log, RULES, '__proto__', 'again', 'notes', { key: '__proto__', machine: 'constructor' }, when(4));
    must(act(log, RULES, again, () => 1, when(4)).ok, 'the odd request again');
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(5));
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(6));
    request(log, RULES, 'agent:a', 'pad', 'notes', null, when(7)); // the fourth file
    const d = carryOf(log), own = (x: object): string => Object.getOwnPropertyNames(x).join();
    const ts = checker(log, rules), py = HAS_PYTHON ? checker(log, rules, true) : ts, past = new Past(log), newest = load(log, true);
    must(same(past.keyed(newest, '__proto__', '__proto__'), [[odd, 1], [again, 3]]) && same(past.lastStep(newest, '__proto__', 'constructor'), { last: again, file: 3 })
      && past.steps(newest, '__proto__', 'constructor') === 2 && same(past.keyed(newest, 'toString', 'key'), []) && past.lastStep(newest, 'toString', 'run') === null
      && same(past.keyed(newest, 'agent:a', 'stolen'), []), 'what the files before hold');
    must(audit(log, RULES).ok && ts.code === 0 && py.code === 0 && ts.verdict.head === py.verdict.head && ts.verdict.records === py.verdict.records, 'the checkers');
    if (form === 'new') return d.file === 3 && same(d.ended, [{ ...ended(numbers), who: 'toString' }, { ...ended(again), who: '__proto__', key: '__proto__', machine: 'constructor' }]);
    must(d.file === 3 && own(d.keys) === '__proto__' && own(d.keys.__proto__) === '__proto__' && own(d.machines) === '__proto__' && own(d.machines.__proto__) === 'constructor', `the names: ${JSON.stringify(d)}`);
    const keys = Object.getOwnPropertyDescriptor(Object.getOwnPropertyDescriptor(d.keys, '__proto__')!.value, '__proto__')!.value;
    const machine = Object.getOwnPropertyDescriptor(d.machines, '__proto__')!.value.constructor;
    return same(keys, [[odd, 1], [again, 3]]) && alike(machine, { last: again, file: 3, steps: 2 });
  });

  // ---- back through the carry records (26 Dec 2026) ----
  /** A log in more than ten files, all of them of the new form; the first call has a key. */
  const farBack = (): { log: string; first: string } => {
    const log = join(dir(), 'log.json');
    init(log, 5);
    const first = call(log, 'agent:a', 'first', 0);
    for (let n = 1; n < 16; n++) note(log, n);
    request(log, RULES, 'agent:a', 'last', 'notes', null, when(20));
    must(parts(log).length > 10, 'the log is not in many files');
    return { log, first };
  };

  test('back: the carry record does not grow with the log', () => {
    // The old form named every finished request of every file before: on 20 000 calls the carry records
    // were 122 of the 158 MB of the log, and the first action of a program read them all.
    const files = parts(farBack().log).slice(1);
    const sizes = files.map((part) => JSON.stringify(part[0]).length).slice(2), rows = files.map((part) => (part[0].entry as { detail: Detail }).detail.ended.length);
    return Math.max(...rows) <= 3 && rows.reduce((sum, n) => sum + n, 0) >= 15 && Math.max(...sizes) - Math.min(...sizes) < 1200;
  });

  test('back: a log of the old form goes on in the new one and never back', () => {
    const folder = dir(), log = join(folder, 'log.json'), rules = join(folder, 'rules.json');
    writeFileSync(rules, JSON.stringify(RULES));
    init(log, 5);
    writeForm('old');
    let first = '';
    try { first = call(log, 'agent:a', 'first', 0); for (let n = 1; n < 6; n++) note(log, n); } finally { writeForm('new'); }
    const was = [...Array(parts(log).length - 1).keys()].map((n) => bytes(`${log}.${n + 1}`)), under = [nameOf(stored(log))];
    for (let n = 6; n < 12; n++) { note(log, n); under.push(nameOf(stored(log))); }
    must(under.join() === [...under].sort().reverse().join() && under[0] === 'rolled' && under[under.length - 1] === 'goes_on', under.join());
    must(was.every((text, n) => bytes(`${log}.${n + 1}`) === text), 'a file that was there was written again');
    must(audit(log, RULES).ok && same(new Past(log).keyed(load(log, true), 'agent:a', 'first'), [[first, 1]]), 'the first call is not found');
    must(why(() => act(log, RULES, first, () => 1, when(30))) === 'keeper: that request is done, not allowed', 'the first call again');
    // a record of the old form after one of the new says it names everything, and nobody could hold it to that
    const claims = JSON.parse(JSON.stringify(load(log, true)[0].entry)) as { detail: Record<string, unknown> };
    claims.detail.finished = { notes: { done: (claims.detail.ended as gate.EndedRow[]).map((row) => row.id).sort() } };
    delete claims.detail.ended;
    delete claims.detail.first;
    Object.assign(claims.detail, { slips: [], keys: {}, machines: {} });
    const links = build([claims]);
    writeFileSync(log, JSON.stringify({ rolled: links, head: head(links) }));
    return refusedByBoth(log, rules).includes('the one of the file before it does not');
  });

  test('back: looking back reads the start of each older file and not the file', () => {
    const { log, first } = farBack(), newest = load(log, true), older = parts(log).length - 1;
    const fs = require('node:fs'), open = fs.openSync, starts: string[] = [];
    const { read, stop } = countReads(log);
    fs.openSync = (file: string, ...rest: unknown[]): number => { starts.push(file); return open(file, ...rest); };
    try {
      const past = new Past(log);
      must(same(past.keyed(newest, 'agent:a', 'first'), [[first, 1]]) && past.where(newest, first) === 1 && !past.took(newest, 'a'.repeat(64)), 'what is looked for');
      must(read.length === 0 && starts.join() === [...Array(older - 1).keys()].map((n) => `${log}.${older - n}`).join(), `${read.join()} ${starts.join()}`); // each once; the first file starts with no carry record
      must(past.lastStep(newest, 'agent:a', 'none') === null && past.steps(newest, 'agent:a', 'none') === 0, 'a machine there is none of');
      starts.length = 0;
      const last = carryOf(log).ended[0].id;
      starts.length = 0;
      return past.where(newest, last) === older && new Past(log).where(newest, last) === older && starts.length === 0; // no further back than it must
    } finally { fs.openSync = open; stop(); }
  });

  test('back: looking back finds the same in a file that was laid out by another hand', () => {
    const { log, first } = farBack(), file = `${log}.5`, good = JSON.parse(readFileSync(file, 'utf8')) as object;
    const look = (): unknown => new Past(log).keyed(load(log, true), 'agent:a', 'first');
    for (const text of [JSON.stringify(good), JSON.stringify(Object.fromEntries(Object.entries(good).reverse()), null, 2), JSON.stringify(good, null, 1) + '\n\n']) {
      writeFileSync(file, text);
      must(same(look(), [[first, 1]]), text.slice(0, 40));
    }
    // a first record that is longer than one read, with a character of three bytes at every cut
    const long = join(dir(), 'log.json');
    init(long, 4);
    const id = call(long, 'agent:a', 'first', 0);
    request(long, RULES, 'agent:a', 'long', 'wires', '\u20ac'.repeat(190001), when(1));
    for (let n = 2; n < 6; n++) note(long, n);
    const { read, stop } = countReads(long);
    try { must(same(new Past(long).keyed(load(long, true), 'agent:a', 'first'), [[id, 1]]) && read.length === 1, `read ${JSON.stringify(read)}`); } finally { stop(); }
    return parts(long).length > 3;
  });

  test('back: looking back is stopped by an older file that is missing, changed or not the one', () => {
    const { log, first } = farBack(), file = `${log}.5`, newest = load(log, true), good = bytes(file);
    const look = (): unknown => new Past(log).keyed(newest, 'agent:a', 'first');
    for (const [data, words] of [[null, 'log.json.5 is missing: the log goes on from it'], [good.replace('"who": "agent:a"', '"who": "agent:z"'), 'log.json.5: broken link at its first record'],
      [good.replace('"file": 4', '"file": 3'), 'is not file 5 of the log'], [good.replace('"how": "done"', '"how": "over"'), 'does not end at the stamp the file after it names'],
      [bytes(`${log}.6`), 'does not end at the stamp the file after it names'],
      // (26 Dec 2026, a second reader) sealed again, it is a good record by itself: but it is not the one file 6 names
      [resealed(good, (d) => { d.ended = []; }), 'log.json.5 does not start with the record the file after it names'], ['', 'log.json.5'], [good.slice(0, good.length / 2), 'log.json.5']] as [string | null, string][]) {
      if (data === null) unlinkSync(file); else writeFileSync(file, Buffer.from(data, 'latin1'));
      const said = why(look);
      must(said.includes(words), `${said} for ${words}`);
      writeFileSync(file, Buffer.from(good, 'latin1'));
      must(same(look(), [[first, 1]]), 'the good file is refused');
    }
    return true;
  });

  inForms(FORMS, 'back: find tells nothing of a request whose file was cut', () => {
    // (26 Dec 2026) It read the file and did not ask whether it is the one the log goes on from: one cut before the
    // end of the request told that the request, done long ago, was still waiting to be carried out.
    const log = join(dir(), 'log.json');
    init(log, 4);
    const first = note(log, 0);
    for (let n = 1; n < 9; n++) note(log, n);
    must(find(log, RULES, first).status === 'done', 'it is not done');
    save(`${log}.1`, load(`${log}.1`).slice(0, 1));
    return [first, first.slice(0, 8)].every((prefix) => why(() => find(log, RULES, prefix)).includes('log.json.1 does not end at the stamp the file after it names'));
  });

  test('back: a slip an older file no longer names is not taken a second time', () => {
    // The file that says the slip was taken is changed and sealed again, the slip handed in once more, and the file put back.
    const folder = dir(), log = join(folder, 'log.json'), inbox = join(folder, 'in');
    init(log, 4);
    submit(inbox, 'agent:a', 'handed in', 'notes', { n: 1 }, when(0));
    const name = readdirSync(inbox)[0], slip = readFileSync(join(inbox, name));
    act(log, RULES, ingest(log, RULES, inbox, undefined, when(0)).taken[0].id, () => 1, when(0));
    for (let n = 1; n < 9; n++) note(log, n);
    const number = [...Array(parts(log).length - 1).keys()].map((n) => n + 1).find((n) => bytes(`${log}.${n}`).includes('"slip"') && n > 1 && (load(`${log}.${n}`, true)[0].entry as { detail: { ended: gate.EndedRow[] } }).detail.ended.some((row) => 'slip' in row))!;
    const file = `${log}.${number}`, good = bytes(file), was = bytes(log);
    writeFileSync(file, Buffer.from(resealed(good, (d) => { d.ended = (d.ended as gate.EndedRow[]).filter((row) => !('slip' in row)); }), 'latin1'));
    writeFileSync(join(inbox, name), slip);
    const said = why(() => ingest(log, RULES, inbox, undefined, when(20)));
    must(said.includes('does not start with the record the file after it names') && bytes(log) === was && readdirSync(inbox).includes(name), said);
    writeFileSync(file, Buffer.from(good, 'latin1'));
    return ingest(log, RULES, inbox, undefined, when(20)).known === 1 && bytes(log) === was;
  });

  for (const seen of [true, false]) test(`back: a writer whose lock was deleted leaves the files of a log another rolled over${seen ? '' : ', also when it does not see that'}`, () => {
    // Until 26 Dec 2026 it put the other's new file in the place of the full one, said that nothing was written, and
    // the records of the full file were gone. Not seen: its lock stands there again when it looks.
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 6);
    note(log, 0); note(log, 1);
    const full = bytes(log);
    const said = why(() => update(log, (links) => {
      const lock = readFileSync(`${log}.lock`);
      unlinkSync(`${log}.lock`);
      request(log, RULES, 'agent:b', 'other', 'notes', null, when(2));
      if (!seen) writeFileSync(`${log}.lock`, lock);
      return gate.request(RULES, links, 'agent:a', 'late', 'notes', when(3));
    }, undefined, RULES));
    must(said.includes(seen ? 'was taken from this writer before it saved' : 'was written by another writer while this one was at work; nothing was written'), said);
    return bytes(`${log}.1`) === full && names(folder) === 'log.json,log.json.1' && audit(log, RULES).ok && whats(log, RULES) === 'note-0,note-1,other';
  });

  test('back: a record of the second form in an older file is refused in words when its finished requests are not well formed', () => {
    const log = join(dir(), 'log.json'), a = 'a'.repeat(64), b = 'b'.repeat(64);
    const look = (finished: unknown): unknown => {
      const of = (detail: object) => ({ who: 'keeper', what: 'carry', rule: 'carry', when: when(0), detail: { kind: 'carry', open: [], ...detail } });
      const old = build([of({ file: 1, from: '0'.repeat(64), records: 3, finished, slips: [], keys: {}, machines: {} })]);
      writeFileSync(`${log}.2`, `${JSON.stringify({ rolled: old, head: head(old) }, null, 1)}\n`);
      return new Past(log).startsWith(build([of({ file: 2, from: head(old), first: old[0].seal, records: 6, ended: [] })]), a).map((hit) => [hit.id, hit.rule, hit.how]);
    };
    must(same(look({ notes: { done: [a, b] } }), [[a, 'notes', 'done']]), 'the good one is refused');
    for (const bad of [1.5, [], { notes: 1.5 }, { notes: {} }, { '': { done: [a] } }, { notes: { over: [a] } }, { notes: { done: a } }, { notes: { done: [] } },
      { notes: { done: [1] } }, { notes: { done: ['x'] } }, { notes: { done: [b, a] } }, { notes: { done: [a, a] } }]) {
      const said = why(() => look(bad));
      const words = typeof bad === 'object' && !Array.isArray(bad) ? 'does not hold a log' : 'does not end at the stamp';
      must(said.startsWith(`keeper: ${log}.2 ${words}`), `${said} for ${JSON.stringify(bad)}`);
    }
    return true;
  });

  inForms(FORMS, 'back: a refusal of a request that ended long ago is told by the start of its id too', () => {
    const folder = dir(), log = join(folder, 'log.json'), plain = join(folder, 'plain.json');
    init(log, 4);
    const first = note(log, 0);
    for (let n = 1; n < 9; n++) note(log, n);
    init(plain);
    note(plain, 0);
    for (const prefix of [first, first.slice(0, 12), first.slice(0, 6)]) {
      must(why(() => act(log, RULES, prefix, () => 1, when(20))) === 'keeper: that request is done, not allowed'
        && why(() => answer(log, RULES, 'approve', prefix, 'person:ana', undefined, when(20))) === 'gate: no approval needed' && find(log, RULES, prefix).what === 'note-0', prefix);
    }
    return [first.slice(0, 5), '0'.repeat(64), ''].every((prefix) => {
      const said = why(() => act(log, RULES, prefix, () => 1, when(20)));
      return said.includes('(give at least 6 characters)') && said === why(() => act(plain, RULES, prefix, () => 1, when(20)));
    });
  });

  // ---- the same files in Python and in TypeScript ----
  if (!HAS_PYTHON) console.log('   (the cases with the Python keeper are skipped: no python3 here)');
  else {
    const everyFile = (folder: string): string => readdirSync(folder).filter((name) => name.startsWith('log.json')).sort().map((name) => `${name}:${bytes(join(folder, name))}`).join('\n');
    const kept = [dir(), dir()], a = kept[0];
    let fromPython: { ids: string[]; out: unknown[] } | null = null;
    inForms(FORMS, 'cross: the same calls give the same files in Python and in TypeScript, byte for byte', (form) => {
      const a = form === 'new' ? kept[0] : dir(), b = form === 'new' ? kept[1] : dir();
      const told = pySteps(join(a, 'log.json'), join(a, 'inbox'), HISTORY, [], form);
      if (form === 'new') fromPython = told;
      const mine = steps(join(b, 'log.json'), join(b, 'inbox'), HISTORY, []);
      if (JSON.stringify(mine.out) !== JSON.stringify(told.out)) {
        const at = mine.out.findIndex((got, i) => JSON.stringify(got) !== JSON.stringify(told.out[i]));
        throw new Error(`step ${at} (${HISTORY[at][1].join(' ')}): typescript ${JSON.stringify(mine.out[at])}, python ${JSON.stringify(told.out[at])}`);
      }
      const files = readdirSync(a).filter((name) => name.startsWith('log.json')).length;
      const at = join(b, 'log.json'), newest = load(at, true), keys = [0, 1, 2].map((n) => new Past(at).keyed(newest, 'agent:a', `k${n}`).length), made = [0, 1].map((n) => new Past(at).steps(newest, 'agent:a', `m${n}`));
      if (!keys.every((n) => n > 0) || !made.every((n) => n > 0) || keys[0] + keys[1] + keys[2] < 4 || made[0] + made[1] < 3) throw new Error(`the history names too few keys and machines: ${JSON.stringify([keys, made])}`);
      for (const name of readdirSync(a).filter((one) => one.startsWith('log.json')).sort()) { // where the first file that differs does
        const py = bytes(join(a, name)), ts = existsSync(join(b, name)) ? bytes(join(b, name)) : '';
        let at = 0;
        while (at < py.length && py[at] === ts[at]) at++;
        if (py !== ts) throw new Error(`${name} differs at ${at}: python ${JSON.stringify(py.slice(at - 60, at + 60))}, typescript ${JSON.stringify(ts.slice(at - 60, at + 60))}`);
      }
      return mine.ids.join() === told.ids.join() && files >= 5 && names(a) === names(b) && everyFile(a) === everyFile(b)
        && audit(join(a, 'log.json'), RULES).ok && audit(join(b, 'log.json'), RULES).ok
        && same(requests(join(a, 'log.json'), RULES), requests(join(b, 'log.json'), RULES));
    });
    test('cross: a log rolled by Python is continued by TypeScript, and the other way round, call by call', () => {
      // The two keepers take turns on one log, three calls each. The files must be the files that
      // one keeper alone writes, and both checkers must accept them.
      for (const starts of [0, 1]) {
        const c = dir(), log = join(c, 'log.json'), inbox = join(c, 'inbox'), rules = join(c, 'rules.json');
        writeFileSync(rules, JSON.stringify(RULES));
        let ids: string[] = [];
        const out: unknown[] = [];
        for (let at = 0, turn = starts; at < HISTORY.length; at += 3, turn++) {
          const got = (turn % 2 === 0 ? pySteps : steps)(log, inbox, HISTORY.slice(at, at + 3), ids);
          ids = got.ids;
          out.push(...got.out);
        }
        if (JSON.stringify(out) !== JSON.stringify(fromPython!.out)) throw new Error(`taking turns (${starts ? 'TypeScript' : 'Python'} first) answered otherwise`);
        if (everyFile(c) !== everyFile(a)) throw new Error(`taking turns (${starts ? 'TypeScript' : 'Python'} first) left other files`);
        const ts = checker(log, rules), py = checker(log, rules, true);
        if (ts.code !== 0 || py.code !== 0 || ts.verdict.records !== py.verdict.records || ts.verdict.head !== py.verdict.head || ts.verdict.files !== py.verdict.files) {
          throw new Error(`the checkers: ${JSON.stringify(ts.verdict)} ${JSON.stringify(py.verdict)}`);
        }
      }
      return true;
    });
    inForms(['old'], 'cross: a key that looks like a whole number stands first in a file TypeScript writes, and nothing else differs', () => {
      // A JavaScript object gives names that look like whole numbers first (SPEC, "TypeScript",
      // the two things that differ). Of the keys "b" and "7", asked in that order, Python writes
      // b first and TypeScript 7. The stamps are the same, and each checker accepts both files.
      const c = dir(), mine = join(c, 'ts.json'), theirs = join(c, 'py.json'), rules = join(c, 'rules.json');
      writeFileSync(rules, JSON.stringify(RULES));
      init(mine, 6);
      ['b', '7'].forEach((key, n) => {
        const id = request(mine, RULES, 'agent:a', 'call', 'notes', { tool: 't', args: n, key, machine: key }, when(n));
        act(mine, RULES, id, () => n, when(n));
      });
      request(mine, RULES, 'agent:a', 'last', 'notes', null, when(2));
      const py = String.raw`
import importlib.util, sys
spec = importlib.util.spec_from_file_location("keeper_cross", sys.argv[1]); k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
log, rules, real = sys.argv[2], {"notes": {"approval": False}}, k._carry
k._carry = lambda rules, old, second=False: real(rules, old, True)
when = lambda n: "2026-12-07T10:00:%02dZ" % n
k.init(log, limit=6)
for n, key in enumerate(["b", "7"]):
    rid = k.request(log, rules, "agent:a", "call", "notes", {"tool": "t", "args": n, "key": key, "machine": key}, at=when(n))
    k.act(log, rules, rid, lambda q: n, at=when(n))
k.request(log, rules, "agent:a", "last", "notes", at=when(2))
`;
      const run = spawnSync('python3', ['-B', '-c', py, PY_KEEPER, theirs], { encoding: 'utf8' });
      if (run.status !== 0) throw new Error('the Python keeper stopped: ' + run.stderr.slice(-400));
      const a = carryOf(mine), b = carryOf(theirs);
      const order = Object.keys(a.keys['agent:a']).join() === '7,b' && Object.keys(b.keys['agent:a']).join() === '7,b' // as JavaScript reads both
        && /"keys": \{\s+"agent:a": \{\s+"7"/.test(readFileSync(mine, 'utf8')) && /"keys": \{\s+"agent:a": \{\s+"b"/.test(readFileSync(theirs, 'utf8'))
        && /"machines": \{\s+"agent:a": \{\s+"7"/.test(readFileSync(mine, 'utf8')) && /"machines": \{\s+"agent:a": \{\s+"b"/.test(readFileSync(theirs, 'utf8'));
      const verdicts = [checker(mine, rules), checker(mine, rules, true), checker(theirs, rules), checker(theirs, rules, true)];
      const say = (ok: boolean, what: string): void => { if (!ok) throw new Error(what); };
      say(order, 'the order of the names: ' + Object.keys(a.keys['agent:a']).join() + ' / ' + readFileSync(mine, 'utf8').slice(0, 600));
      say(bytes(mine) !== bytes(theirs), 'the newest files are the same');
      say(bytes(mine + '.1') === bytes(theirs + '.1'), 'the older files differ');
      say(stored(mine).head === stored(theirs).head, 'the stamps differ');
      say(alike(stored(mine), stored(theirs)), 'the newest files hold different things');
      verdicts.forEach((v) => say(v.code === 0 && v.verdict.files === 2 && v.verdict.head === stored(mine).head, 'a checker: ' + JSON.stringify(v).slice(0, 300)));
      return verdicts.every((v) => v.verdict.records === verdicts[0].verdict.records);
    });
    test('cross: an old log in one file, written by Python, is continued without a roll-over and is still one file', () => {
      const c = dir(), log = join(c, 'log.json'), inbox = join(c, 'inbox'), rules = join(c, 'rules.json');
      writeFileSync(rules, JSON.stringify(RULES));
      const plain: Step[] = HISTORY.slice(1, 12).map(([n, step]) => [n, step]);
      const run = spawnSync('python3', ['-B', '-c', 'import importlib.util,sys\ns=importlib.util.spec_from_file_location("k",sys.argv[1]);k=importlib.util.module_from_spec(s);s.loader.exec_module(k);k.init(sys.argv[2])', PY_KEEPER, log]);
      if (run.status !== 0) return false;
      const first = pySteps(log, inbox, plain.slice(0, 6), []);
      const before = bytes(log);
      const then = steps(log, inbox, plain.slice(6), first.ids);
      const kept = bytes(log).startsWith(before.slice(0, before.lastIndexOf('\n ],'))) && names(c) === 'inbox,log.json,rules.json' && Object.keys(stored(log)).join() === 'log,head';
      const again = pySteps(log, inbox, [[40, ['ask', 'notes']]], then.ids); // and Python goes on from it
      return kept && again.out[0] === 'asked' && checker(log, rules).code === 0 && checker(log, rules, true).code === 0 && load(log).length === stored(log).log!.length;
    });
  }
  return { passed, failed };
}
