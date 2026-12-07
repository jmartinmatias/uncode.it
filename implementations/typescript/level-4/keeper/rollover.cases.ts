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
import { copyFileSync, cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Chain, GENESIS, append, build, head } from '../../level-1/chain/index';
import * as gate from '../../level-3/gate/index';
import { KeeperError, RequestInfo, Rules, act, answer, audit, clearDeadLock, count, find, ingest, init, load, openLog, parts, pending, request, requests, resolve, save, setLimit, submit, update } from './index';

// The child of the kill tests: this file started again, with what to do in KEEPER_ROLL_CHILD. It
// files requests named save-<n>, says TRY <n> before each and ACK <n> after. While it files number
// `die`, which is the one that rolls the log over, it kills itself at `moment`:
//   0 before the old file gets its second name      4 after the new file's temporary file is synced
//   1 after that name is made, under a name of its own   5 after the new file is renamed over the log
//   2 after it is renamed to <log>.<n>               6 after the folder is synced the second time
//   3 after the folder is synced
if (process.env.KEEPER_ROLL_CHILD) {
  const [log, first, many, die, moment] = JSON.parse(process.env.KEEPER_ROLL_CHILD) as [string, number, number, number, number];
  const fs = require('node:fs'), link = fs.linkSync, rename = fs.renameSync, fsync = fs.fsyncSync;
  let n = first, syncs = 0;
  const stop = (at: number): void => {
    if (n !== die || moment !== at) return;
    process.kill(process.pid, 'SIGKILL');
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 60000); // nothing more is done while the signal is on its way
  };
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
    if (n === die) {
      syncs++;
      stop(({ 1: 3, 2: 4, 3: 6 } as Record<number, number>)[syncs] ?? -1);
    }
  };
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

const two = (n: number): string => String(n).padStart(2, '0');
const when = (n: number): string => `2026-12-07T${two(10 + Math.floor(n / 3600))}:${two(Math.floor(n / 60) % 60)}:${two(n % 60)}Z`;
const dir = (): string => mkdtempSync(join(tmpdir(), 'keeper-roll-'));
const bytes = (file: string): string => readFileSync(file).toString('latin1');
const stored = (file: string): { log?: Chain; rolled?: Chain; head: string; limit?: number } => JSON.parse(readFileSync(file, 'utf8'));
const names = (folder: string): string => readdirSync(folder).sort().join();
const same = (a: unknown, b: unknown): boolean => JSON.stringify(a) === JSON.stringify(b);
const sameFile = (a: string, b: string): boolean => statSync(a).ino === statSync(b).ino && statSync(a).dev === statSync(b).dev;
const why = (fn: () => unknown): string => { try { fn(); return 'accepted'; } catch (e) { return e instanceof KeeperError ? e.message : 'not a KeeperError: ' + (e as Error).message; } };
const whats = (log: string, rules: Rules): string => requests(log, rules).map((q) => q.what).join();
const carryOf = (log: string): { file: number; from: string; records: number; open: RequestInfo[]; finished: Record<string, Record<string, string[]>>; slips: string[] } =>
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
  const was = stored(log);
  const entries = JSON.parse(JSON.stringify(was.rolled!.map((link) => link.entry))) as { detail: Detail }[];
  change(entries[0].detail);
  const links = build(entries);
  writeFileSync(log, JSON.stringify({ rolled: links, head: head(links), limit: was.limit }));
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
            ids.append(k.request(log, rules, "agent:a", "step %d é" % n, step[1], {"n": n, "text": "ü \U0001f600"}, at=when(n))); got = "asked"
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
function pySteps(log: string, inbox: string, todo: Step[], ids: string[]): { ids: string[]; out: unknown[] } {
  const run = spawnSync('python3', ['-B', '-c', PY_STEPS, PY_KEEPER, log, inbox, JSON.stringify(RULES), SK, JSON.stringify(todo), JSON.stringify(ids)], { encoding: 'utf8' });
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
      else if (kind === 'ask') { ids.push(request(log, RULES, 'agent:a', `step ${n} é`, step[1] as string, { n, text: 'ü \u{1f600}' }, when(n))); got = 'asked'; }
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
// taken again, on a log that rolls every 4 records.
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
  const report = async (name: string, fn: () => Promise<boolean>): Promise<void> => {
    try { say(name, await fn()); } catch (e) { say(name, false, (e as Error).message); }
  };

  // ---- rolling over ----
  test('roll: a log that passes its limit goes on in a new file', () => {
    const folder = dir(), log = join(folder, 'log.json');
    init(log, 6);
    const empty = bytes(log) === `{\n "log": [],\n "head": "${'0'.repeat(64)}",\n "limit": 6\n}\n`;
    const first = [note(log, 0), note(log, 1)]; // six records: the file is full
    const one = names(folder) === 'log.json' && stored(log).log!.length === 6;
    const full = bytes(log), was = stored(log).head;
    const third = request(log, RULES, 'agent:a', 'note-2', 'notes', null, when(2)); // the seventh record does not fit
    const fresh = stored(log), carry = fresh.rolled![0].entry as { who: string; what: string; rule: string; when: string; detail: unknown };
    const second = names(folder) === 'log.json,log.json.1' && bytes(log + '.1') === full // the old file is the log as it stood, to the byte
      && Object.keys(fresh).join() === 'rolled,head,limit' && fresh.limit === 6 && fresh.rolled!.length === 2
      && [carry.who, carry.what, carry.rule, carry.when].join() === `keeper,carry,carry,${when(1)}`
      && JSON.stringify(carry.detail) === JSON.stringify({ kind: 'carry', file: 1, from: was, records: 6, open: [], finished: { notes: { done: [...first].sort() } }, slips: [] })
      && fresh.rolled![0].prev === GENESIS && fresh.rolled![1].seal === third && third === fresh.head
      && JSON.stringify(audit(log, RULES)) === OK && whats(log, RULES) === 'note-0,note-1,note-2'
      && requests(log, RULES).map((q) => q.status).join() === 'done,done,allowed';
    for (let n = 3; n < 9; n++) note(log, n); // and on, through more files
    return empty && one && second && names(folder) === 'log.json,log.json.1,log.json.2,log.json.3,log.json.4'
      && audit(log, RULES).ok && parts(log).map((p) => p.length).join() === '6,6,6,6,5'
      && whats(log, RULES) === [...Array(9).keys()].map((n) => `note-${n}`).join() && count(load(log, true)) === 29;
  });

  test('roll: a request in a rolled log reads one file however long the history', () => {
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

  test('roll: a request finished in the first file is not done twice in the third', () => {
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
      ['start', (p) => update(p, (l) => gate.start(RULES, l, ids[p], when(99)), undefined, RULES)],
      ['done', (p) => update(p, (l) => gate.done(RULES, l, ids[p], when(99)), undefined, RULES)],
      ['fail', (p) => update(p, (l) => gate.fail(RULES, l, ids[p], when(99), 'x'), undefined, RULES)]];
    for (const path of [log, twin]) for (const [name, call] of calls) told[path + name] = why(() => call(path));
    const one = find(log, RULES, ids[log].slice(0, 8)); // the request is still found, whole, from the older file
    return parts(log).length >= 3 && parts(twin).length === 1 && gone && ran.join() === 'pay once,pay once' // nothing ran again
      && calls.every(([name]) => told[log + name] === told[twin + name]) // and each refusal says what one file would say
      && told[log + 'act'] === 'keeper: that request is done, not allowed' && told[log + 'act failed'] === 'keeper: that request is failed, not allowed'
      && told[log + 'approve'] === 'gate: no approval needed' && told[log + 'fail'] === 'gate: not started'
      && told[log + 'start'] === 'gate: not allowed' && told[log + 'done'] === 'gate: not allowed'
      && [one.what, one.status, one.who, one.when].join() === `pay once,done,agent:a,${when(0)}`
      && same({ ...one, id: ids[twin] }, find(twin, RULES, ids[twin]));
  });

  test('roll: an approval pending across a roll-over still works', () => {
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
      && same(carry.open[0].data, { amount: 100 }) && same(carry.finished, {})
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

  test('roll: a slip taken in an old file is not taken twice', () => {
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
    return parts(log).length >= 3 && carry.slips.join() === doneSlip && carry.open.map((row) => (row.data as { slip: string }).slip).join() === openSlip
      && JSON.stringify(told) === '{"taken":[],"refused":[],"known":2}' && count(load(log, true)) === size && readdirSync(again).length === 0
      && audit(log, RULES).ok;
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

  test('roll: the links of a rolled file under the old name are not read as a log', () => {
    // A file that goes on from another has no "log": a keeper from before this change refuses it
    // whole. The same links under the old key are refused by this keeper: the carry record is no
    // record of a log in one file.
    const folder = dir(), log = join(folder, 'log.json'), other = join(folder, 'as-log.json');
    init(log, 3);
    note(log, 0); note(log, 1);
    const was = stored(log);
    writeFileSync(other, JSON.stringify({ log: was.rolled, head: was.head }));
    const both = join(folder, 'both.json');
    writeFileSync(both, JSON.stringify({ log: [], rolled: was.rolled, head: was.head }));
    return !('log' in was) && Array.isArray(was.rolled) && !('rolled' in stored(log + '.1'))
      && why(() => load(other, true)).includes('does not hold a log') && why(() => load(both, true)).includes('cannot read a log from')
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
      if (moment >= 2 && moment < 5 && !(sameFile(log, log + '.1') && !('rolled' in stored(log)))) throw new Error('the second name is not the log itself'); // a second name, which nothing reads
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

  // ---- the checker: no carry record is believed ----
  test('roll: the checker accepts a log in several files and reports its last stamp', () => {
    const { log, rules } = rolled();
    const { code, verdict } = checker(log, rules);
    const want = { checker: 'typescript', files: 3, head: stored(log).head, ok: true, reason: '', records: 12 };
    const old = checker(log + '.1', rules); // the old files are logs of their own, and check out alone
    const py = HAS_PYTHON ? checker(log, rules, true).verdict : null;
    return code === 0 && JSON.stringify(verdict) === JSON.stringify(want) && JSON.stringify(audit(log, RULES)) === OK
      && old.code === 0 && old.verdict.records === 5 && !('files' in old.verdict)
      && (py === null || JSON.stringify(Object.entries({ ...py, checker: 'typescript' }).sort()) === JSON.stringify(Object.entries(want).sort()));
  });

  const FORGERIES: [string, (d: Detail, wire: string) => void, string][] = [
    ['a finished key the old file does not hold', (d) => { d.finished.notes.done.push('f'.repeat(64)); }, 'claims a finished request the file before it does not show'],
    ['an open request moved to finished: the wire called done', (d, wire) => { d.open.length = 0; d.finished.wires = { done: [wire] }; }, 'claims a finished request the file before it does not show'],
    ['a finished key left out', (d) => { d.finished.notes.done.shift(); }, 'leaves out a finished request of the file before it'],
    ['a finished request filed under another ending', (d) => { d.finished.notes.failed = [d.finished.notes.done.shift()!]; }, 'claims a finished request the file before it does not show'],
    ['an open request dropped', (d) => { d.open.length = 0; }, 'drops an open request of the file before it'],
    ['an open request altered: the amount', (d) => { (d.open[0].data as { amount: number }).amount = 9; }, 'alters an open request of the file before it'],
    ['an open request altered: waiting made allowed', (d) => { d.open[0].status = 'allowed'; }, 'alters an open request of the file before it'],
    ['an open request altered: an approval added', (d) => { d.open[0].approvals.push('person:ana'); }, 'alters an open request of the file before it'],
    ['an open request altered: true where the number 1 stood', (d) => { (d.open[0].data as { amount: unknown }).amount = true; }, 'alters an open request of the file before it'],
    ['an open request nobody asked for', (d) => { d.open.push({ ...d.open[0], id: 'e'.repeat(64), status: 'allowed' }); }, 'holds an open request the file before it does not'],
    ['open requests in another order', (d) => { d.open.reverse(); }, 'does not hold the open requests in their order'],
    ['a slip claimed as taken', (d) => { d.slips.push('a'.repeat(64)); }, 'does not hold the slips the file before it took'],
    ['the count of records changed', (d) => { d.records += 1; }, 'does not count the records before it rightly'],
    ['a field of its own added', (d) => { d.note = 'nothing to see'; }, 'the carry record is not the one the file before it gives'],
  ];
  for (const [name, change, reason] of FORGERIES) {
    test(`roll: the checker refuses a carry record that is not what the old file gives: ${name}`, () => {
      const { log, rules, wire } = rolled();
      forge(log, (d) => change(d, wire));
      if (!gate.audit(RULES, load(log, true)).ok) throw new Error('the forged file is not a good log taken alone');
      const said = refusedByBoth(log, rules);
      if (!(said.includes(reason) && said.endsWith(`(in ${log})`))) throw new Error(said);
      return true;
    });
  }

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
    const links = build(stored(log + '.2').rolled!.slice(0, -1).map((link) => link.entry));
    writeFileSync(log + '.2', JSON.stringify({ rolled: links, head: head(links) }));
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
    if (!text.includes('"file": 7,') || !text.includes('"rolled"')) throw new Error('the data is not in the newest file');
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

  test('roll: a carry record that names a request twice is not well formed', () => {
    // Planted: the gate took an open request that stands twice in a carry record. Also here: one
    // that is open and finished at once, and the other shapes the gate refuses.
    const { log, wire } = rolled();
    const carry = load(log, true)[0].entry as { who: string; detail: Detail };
    const bad = (change: (c: { who: string; detail: Detail }) => void): boolean => {
      const copy = JSON.parse(JSON.stringify(carry));
      change(copy);
      return same(gate.audit(RULES, build([copy])), { ok: false, at: 0, reason: 'carry record is not well formed' });
    };
    return bad((c) => { c.detail.open.push(JSON.parse(JSON.stringify(c.detail.open[0]))); })
      && bad((c) => { c.detail.finished.wires = { done: [wire] }; })
      && bad((c) => { c.who = 'agent:a'; })
      && bad((c) => { c.detail.finished.notes.done.reverse(); })
      && bad((c) => { c.detail.finished.notes.done.push(c.detail.finished.notes.done[0]); })
      && bad((c) => { c.detail.finished.notes.lost = [wire.replace(/^./, wire[0] === '0' ? '1' : '0')]; })
      && bad((c) => { c.detail.finished.empty = {}; })
      && bad((c) => { (c.detail.open[0] as unknown as Record<string, unknown>).extra = 1; })
      && bad((c) => { c.detail.open[0].approvals = ['person:ana', 'person:ana']; })
      && bad((c) => { (c.detail.open[0] as unknown as Record<string, unknown>).checked = 1; })
      && bad((c) => { c.detail.open[0].when = 'yesterday'; })
      && gate.audit(RULES, build([carry])).ok;
  });

  // ---- the same files in Python and in TypeScript ----
  if (!HAS_PYTHON) console.log('   (the cases with the Python keeper are skipped: no python3 here)');
  else {
    const everyFile = (folder: string): string => readdirSync(folder).filter((name) => name.startsWith('log.json')).sort().map((name) => `${name}:${bytes(join(folder, name))}`).join('\n');
    const a = dir(), b = dir();
    let fromPython: { ids: string[]; out: unknown[] } | null = null;
    test('cross: the same calls give the same files in Python and in TypeScript, byte for byte', () => {
      fromPython = pySteps(join(a, 'log.json'), join(a, 'inbox'), HISTORY, []);
      const mine = steps(join(b, 'log.json'), join(b, 'inbox'), HISTORY, []);
      if (JSON.stringify(mine.out) !== JSON.stringify(fromPython.out)) {
        const at = mine.out.findIndex((got, i) => JSON.stringify(got) !== JSON.stringify(fromPython!.out[i]));
        throw new Error(`step ${at} (${HISTORY[at][1].join(' ')}): typescript ${JSON.stringify(mine.out[at])}, python ${JSON.stringify(fromPython.out[at])}`);
      }
      const files = readdirSync(a).filter((name) => name.startsWith('log.json')).length;
      return mine.ids.join() === fromPython.ids.join() && files >= 5 && names(a) === names(b) && everyFile(a) === everyFile(b)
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
