/**
 * keeper — Level 4 Primitive
 *
 * Keeps a gate's log in a file, so that programs and people can share one gate across runs:
 * load and save with the head checked, one writer at a time, the clock, and the pattern for
 * acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
 * The file is the same in every language: {"log": [...], "head": "..."}.
 */
import { closeSync, existsSync, fsyncSync, linkSync, lstatSync, mkdirSync, openSync, readdirSync, readFileSync, renameSync, statSync, unlinkSync, writeFileSync, writeSync } from 'node:fs';
import { randomBytes } from 'node:crypto';

/** Write text to target without following what stands at its name: to a new file of its own, then
 *  renamed into place, which replaces a link instead of writing through it (29 Nov 2026). */
function writeNew(target: string, text: string): void {
  const tmp = `${target}.${process.pid}.${randomBytes(4).toString('hex')}.tmp`;
  writeFileSync(tmp, text, { flag: 'wx' });
  renameSync(tmp, target);
}
import { hostname } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { hash } from '../../level-0/hash/index';
import { Chain, head } from '../../level-1/chain/index';
import { sign } from '../../level-1/signature/index';
import * as gate from '../../level-3/gate/index';

export class KeeperError extends Error {}
export type Rules = gate.Rules;
export type RequestInfo = gate.RequestInfo;

const wrap = <T>(call: () => T): T => {
  try {
    return call();
  } catch (e) {
    if (e instanceof KeeperError) throw e;
    throw new KeeperError((e as Error).message);
  }
};

function writeTo(file: string, log: Chain): void {
  const fd = openSync(file, 'wx'); // a new file, never through a link
  writeSync(fd, JSON.stringify({ log, head: head(log) }, null, 1) + '\n');
  fsyncSync(fd);
  closeSync(fd);
}

function write(path: string, log: Chain): void {
  // Until 29 Nov 2026 the save went through a fixed <log>.tmp, opened for writing, so a link put at that name by someone who could write to the log's folder had a file of the keeper's owner overwritten. Now a new file of this writer's own, created exclusively; one left by a writer that died is swept.
  const tmp = `${path}.tmp.${process.pid}.${randomBytes(4).toString('hex')}`;
  try {
    writeTo(tmp, log);
  } catch (e) {
    try { unlinkSync(tmp); } catch { /* not made */ }
    throw e;
  }
  renameSync(tmp, path); // the file is the old log or the new one, never half of each
}

/** Put an empty log at path only if nothing is there; true when this call made it. The log
 *  appears whole or not at all, and a log that exists is never replaced, however many programs
 *  start at the same moment. Until 25 Nov 2026 init checked and then wrote, through the file the
 *  writers use: programs starting together could crash, or replace a log that held records. */
function create(path: string): boolean {
  const mine = `${path}.new.${process.pid}.${Math.random().toString(16).slice(2, 10)}`;
  try {
    writeTo(mine, []);
  } catch (e) {
    throw new KeeperError(`keeper: cannot create a log at ${path}: ${(e as Error).message}`);
  }
  try {
    linkSync(mine, path); // fails when path exists; never replaces it
    return true;
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'EEXIST') return false;
    throw new KeeperError(`keeper: cannot create a log at ${path}: ${(e as Error).message}`);
  } finally {
    unlinkSync(mine);
  }
}

/** Create an empty log. Refused when the file exists: a log is never started over. */
export function init(path: string): void {
  if (!create(path)) throw new KeeperError(`keeper: ${path} exists; a log is never started over`);
}

/** Make sure there is a log at path: create an empty one if nothing is there, otherwise check that
 *  what is there is a log. Safe from any number of programs at once. True when this call created it. */
export function openLog(path: string): boolean {
  const made = create(path);
  load(path);
  return made;
}

/** Read the log and check it against its recorded head. */
export function load(path: string): Chain {
  let stored: { log: Chain; head: string };
  try {
    stored = JSON.parse(readFileSync(path, 'utf8'));
    if (!Array.isArray(stored.log) || typeof stored.head !== 'string') throw new Error('shape');
  } catch {
    throw new KeeperError(`keeper: cannot read a log from ${path}`);
  }
  let actual: string;
  try {
    actual = head(stored.log);
  } catch {
    throw new KeeperError(`keeper: ${path} does not hold a log`);
  }
  if (actual !== stored.head) throw new KeeperError(`keeper: ${path}: the log was cut or its head changed`);
  return stored.log;
}

export const save = (path: string, log: Chain): void => write(path, log);

/** A process that has ended but whose parent has not collected it yet: it answers a signal, but runs
 *  nothing and holds nothing. Until 29 Nov 2026 its lock counted as held by a live writer, and every
 *  other writer waited for ever. Read from Linux /proc; elsewhere not known: false. */
function zombie(pid: number): boolean {
  try {
    return readFileSync(`/proc/${pid}/stat`, 'latin1').split(')').pop()!.trim().split(' ')[0] === 'Z';
  } catch {
    return false;
  }
}

export interface LockOwner { pid: number; host: string; at: string | null; alive: boolean | null }

/** Who holds the lock of the log at path, or null when there is no lock or it does not say.
 *  alive is true or false for a process on this machine, null for a lock taken on another machine. */
export function lockOwner(path: string): LockOwner | null {
  return ownerOf(path + '.lock');
}

function pidAlive(pid: number): boolean {
  try {
    process.kill(pid, 0);
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'ESRCH') return false; // otherwise it exists; we may not signal it
  }
  return !zombie(pid);
}

function ownerOf(file: string): LockOwner | null {
  let o: { pid?: unknown; host?: unknown; at?: unknown };
  try {
    o = JSON.parse(readFileSync(file, 'utf8'));
  } catch {
    return null;
  }
  if (!o || typeof o.pid !== 'number' || !Number.isInteger(o.pid) || o.pid <= 0 || typeof o.host !== 'string') return null;
  const alive = o.host === hostname() ? pidAlive(o.pid) : null;
  return { pid: o.pid, host: o.host, at: typeof o.at === 'string' ? o.at : null, alive };
}

/** Create file holding who takes it, only if it is not there; true when this call made it. The owner
 *  is written to a file of this writer's own and linked into place, so the file appears with its
 *  owner in it or not at all (the same words the Python and Go keepers write and read). Until 29 Nov
 *  2026 the lock was made empty and the owner written after: a writer killed in between left a lock
 *  that said nobody. A writer killed between the link and the unlink leaves `<file>.<pid>.<hex>`. */
function take(file: string): boolean {
  const mine = `${file}.${process.pid}.${Math.random().toString(16).slice(2, 10).padEnd(8, '0')}`;
  const fd = openSync(mine, 'wx', 0o600);
  try {
    writeSync(fd, JSON.stringify({ pid: process.pid, host: hostname(), at: new Date().toISOString().slice(0, 19) + 'Z' }));
  } finally {
    closeSync(fd);
  }
  try {
    linkSync(mine, file); // fails when file is there; never replaces it
    return true;
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'EEXIST') return false;
    throw e;
  } finally {
    unlinkSync(mine);
  }
}

const runningFile = (path: string, id: string): string => `${path}.running.${id.slice(0, 16)}`;

/** Whether the request is being carried out right now by a live process: true when a process on this
 *  machine that is still running started it, false when none is (it died, or nothing runs it), null
 *  when it was started on another machine. Added 29 Nov 2026: until then a call another live program
 *  was running looked exactly like one left by a dead program. */
export function running(path: string, id: string): boolean | null {
  const marker = runningFile(path, id);
  const owner = ownerOf(marker);
  if (!owner) return false;
  if (owner.alive === false) {
    try { unlinkSync(marker); } catch { /* gone already */ }
    return false;
  }
  return owner.alive;
}

/** Remove what killed writers left of their own files, when that process is gone. */
function sweep(path: string): void {
  const dir = dirname(path), base = basename(path);
  let names: string[];
  try {
    names = readdirSync(dir);
  } catch {
    return;
  }
  for (const name of names) {
    for (const prefix of [base + '.lock.', base + '.lock.clearing.', base + '.running.', base + '.tmp.']) {
      if (!name.startsWith(prefix)) continue;
      let rest = name.slice(prefix.length).split('.');
      if (prefix.endsWith('.running.')) {
        if (rest.length === 1 && rest[0].length === 16) { // a marker itself, left by a process that died after its outcome
          if (ownerOf(join(dir, name))?.alive === false) { try { unlinkSync(join(dir, name)); } catch { /* gone already */ } }
          continue;
        }
        rest = rest.slice(1); // <log>.running.<id>.<pid>.<hex>: a marker's own file
      }
      if (rest.length === 2 && /^\d+$/.test(rest[0]) && rest[1].length === 8 && !pidAlive(Number(rest[0]))) {
        try { unlinkSync(join(dir, name)); } catch { /* gone already */ }
      }
    }
  }
}

/** Remove the lock of the log at path, only when it says it was taken by a process on this machine
 *  that is no longer running. True when a lock was removed. Any other lock is left alone. */
export function clearDeadLock(path: string): boolean {
  const lock = path + '.lock', clearing = path + '.lock.clearing';
  sweep(path);
  try {
    if (!take(clearing)) { // one clearer at a time; a clearer that was killed left its file
      const mate = ownerOf(clearing);
      if (!mate || mate.alive !== false) return false;
      try { unlinkSync(clearing); } catch { /* gone already */ }
      if (!take(clearing)) return false;
    }
  } catch {
    return false;
  }
  try {
    const owner = lockOwner(path);
    if (!owner || owner.alive !== false) return false;
    unlinkSync(lock);
    return true;
  } catch {
    return false;
  } finally {
    try { unlinkSync(clearing); } catch { /* gone already */ }
  }
}

const pause = (ms: number): void => { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); };

/** Load, change, save, with one writer at a time. Nothing is saved when change throws. */
export function update(path: string, change: (log: Chain) => Chain, waitMs = 5000): Chain {
  const lock = path + '.lock', deadline = Date.now() + waitMs;
  for (;;) {
    try {
      if (take(lock)) break;
      throw Object.assign(new Error('exists'), { code: 'EEXIST' });
    } catch (e) {
      // Only a lock that exists is worth waiting for. A missing folder, or one that may not be
      // written, will not get better by waiting.
      if ((e as NodeJS.ErrnoException).code !== 'EEXIST') throw new KeeperError(`keeper: cannot take the lock for ${path}: ${(e as Error).message}`);
      const owner = lockOwner(path);
      if (owner && owner.alive === false) throw new KeeperError(`keeper: ${path} is locked by another writer, process ${owner.pid} on this machine, which is no longer running; call clearDeadLock or delete ${lock}`);
      if (Date.now() >= deadline) throw new KeeperError(`keeper: ${path} is locked by another writer; if none is running, delete ${lock}`);
      pause(50);
    }
  }
  try {
    const log = wrap(() => change(load(path)));
    write(path, log);
    return log;
  } finally {
    unlinkSync(lock);
  }
}

/** The time for the next record: the clock in UTC, never earlier than the last record. */
export function now(log: Chain, at?: string): string {
  const t = at ?? new Date().toISOString().slice(0, 19) + 'Z';
  const last = log.length ? (log[log.length - 1].entry as { when: string }).when : '';
  return t > last ? t : last;
}

export const requests = (path: string, rules: Rules): RequestInfo[] => wrap(() => gate.requests(rules, load(path)));

/** The requests that still need something: an approval, to be run, or a person to resolve them. */
export const pending = (path: string, rules: Rules): RequestInfo[] =>
  requests(path, rules).filter((q) => q.status === 'waiting' || q.status === 'allowed' || q.status === 'started');

function findIn(rules: Rules, log: Chain, prefix: string): RequestInfo {
  const hits = wrap(() => gate.requests(rules, log)).filter((q) => typeof prefix === 'string' && prefix.length >= 6 && q.id.startsWith(prefix));
  if (hits.length !== 1) throw new KeeperError(`keeper: ${hits.length ? 'more than one' : 'no'} request starts with ${JSON.stringify(prefix)} (give at least 6 characters)`);
  return hits[0];
}

/** The one request whose id starts with prefix (at least 6 characters). */
export const find = (path: string, rules: Rules, prefix: string): RequestInfo => findIn(rules, load(path), prefix);

/** The head, every link, every rule and every signature, checked again. */
export function audit(path: string, rules: Rules): gate.Audit {
  try {
    return gate.audit(rules, load(path));
  } catch (e) {
    return { ok: false, at: 0, reason: (e as Error).message };
  }
}

/** Record a request and return its id. */
export const request = (path: string, rules: Rules, who: string, what: string, rule: string, data: unknown = null, at?: string): string =>
  head(update(path, (log) => gate.request(rules, log, who, what, rule, now(log, at), data)));

/** Approve or deny. With a secret key the answer is signed. */
export function answer(path: string, rules: Rules, kind: 'approve' | 'deny', prefix: string, who: string, secret?: string, at?: string): RequestInfo {
  const log = update(path, (log) => {
    const q = findIn(rules, log, prefix), when = now(log, at);
    let sig: string | undefined;
    if (secret !== undefined) {
      try {
        sig = sign(gate.approvalMessage(kind === 'approve' ? 'approval' : 'denial', q.id, who, when), secret);
      } catch {
        throw new KeeperError('keeper: that is not a signing key');
      }
    }
    return (kind === 'approve' ? gate.approve : gate.deny)(rules, log, who, q.id, when, sig);
  });
  return findIn(rules, log, prefix);
}

/** Run a request's check and record what was seen: run gets the request and returns [passed, evidence].
 *  With a secret key the record is signed. The check runs outside the lock. */
export function check(path: string, rules: Rules, prefix: string, who: string, run: (q: RequestInfo) => [boolean, unknown], secret?: string, at?: string): RequestInfo {
  const q = find(path, rules, prefix);
  const [seen, evidence] = run(q);
  const passed = seen === true;
  const log = update(path, (log) => {
    const when = now(log, at);
    let sig: string | undefined;
    if (secret !== undefined) {
      try {
        sig = sign(gate.checkMessage(q.id, who, when, passed, evidence ?? null), secret);
      } catch {
        throw new KeeperError('keeper: that is not a signing key');
      }
    }
    return gate.checked(rules, log, who, q.id, when, passed, evidence ?? null, sig);
  });
  return findIn(rules, log, prefix);
}

export type Outcome = { ok: true; result: unknown; attempts?: number } | { ok: false; reason: string; attempts?: number };
/** Tries for `act`: up to `attempts` in all (1 when left out), `waitMs` between them. Ask for more
 *  than one only when a failed attempt leaves the outside world as it was: the keeper cannot check it. */
export interface Tries { attempts?: number; waitMs?: number }

/** Carry out an allowed request, at most once. "start" is saved to the file before effect runs;
 *  effect gets the request and returns the result, or throws to report a failure. A request found
 *  started, with no outcome, is not run: a person has to find out what happened and call resolve. */
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => Promise<unknown>, at?: string, tries?: Tries): Promise<Outcome>;
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => unknown, at?: string, tries?: Tries): Outcome;
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => unknown, at?: string, tries?: Tries): Outcome | Promise<Outcome> {
  // The marker says, while the effect runs, which process is carrying it out (see running). It is
  // made inside the update, before "start" is saved, so nobody can see the request started with no
  // marker. Until 29 Nov 2026 it was made after: in between, another program saw a started request
  // that no live process was running, and stuck() called a person.
  let marker = '';
  let marked = false;
  let started: Chain;
  try {
    started = update(path, (log) => {
      const q = findIn(rules, log, prefix);
      if (q.status === 'started') throw new KeeperError('keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it');
      if (q.status !== 'allowed') throw new KeeperError(`keeper: that request is ${q.status}, not allowed`);
      if (!marked) {
        marker = runningFile(path, q.id);
        try { marked = take(marker); } catch { /* the request still runs; running() then says false */ }
      }
      return gate.start(rules, log, q.id, now(log, at));
    });
  } catch (e) {
    if (marked) { try { unlinkSync(marker); } catch { /* gone already */ } }
    throw e;
  }
  const q = findIn(rules, started, prefix);
  const unmark = (): void => { if (marked) { marked = false; try { unlinkSync(marker); } catch { /* gone already */ } } };
  // How many tries: a whole number, at least 1. Anything else is one try.
  const asked = tries?.attempts;
  const limit = typeof asked === 'number' && Number.isFinite(asked) && asked >= 1 ? Math.floor(asked) : 1;
  const waitMs = typeof tries?.waitMs === 'number' && tries.waitMs > 0 ? tries.waitMs : 0;
  let made = 0;
  const failed = (e: unknown): Outcome => {
    let reason = (String((e as Error)?.message ?? e) || 'failed').slice(0, 300);
    if (made > 1) reason = `${reason.slice(0, 270)} (after ${made} attempts)`;
    update(path, (log) => gate.fail(rules, log, q.id, now(log, at), reason));
    unmark();
    return limit === 1 ? { ok: false, reason } : { ok: false, reason, attempts: made };
  };
  const done = (result: unknown): Outcome => {
    // The effect ran. If what it gave cannot be written to the log, the log still says done, with
    // a note in place of the result: "started" is kept for a process that died.
    let recorded: unknown = result ?? null;
    try {
      hash([recorded]);
    } catch {
      recorded = { result_not_recorded: `a ${typeof result} is not plain data` };
    }
    update(path, (log) => gate.done(rules, log, q.id, now(log, at), [recorded]));
    unmark();
    return limit === 1 ? { ok: true, result: result ?? null } : { ok: true, result: result ?? null, attempts: made };
  };
  const isPromise = (v: unknown): v is Promise<unknown> => v !== null && typeof v === 'object' && typeof (v as { then?: unknown }).then === 'function';
  // An effect that hands back a promise is still running: its outcome is recorded when it ends,
  // and a failed one is tried again in the same way.
  const later = async (first: Promise<unknown>): Promise<Outcome> => {
    let current = first;
    for (;;) {
      try {
        return done(await current);
      } catch (e) {
        if (made >= limit) return failed(e);
        if (waitMs > 0) await new Promise((r) => setTimeout(r, waitMs));
        made++;
        try {
          current = Promise.resolve(effect(q));
        } catch (thrown) {
          current = Promise.reject(thrown);
        }
      }
    }
  };
  for (;;) {
    made++;
    let result: unknown;
    try {
      result = effect(q);
    } catch (e) {
      if (made >= limit) return failed(e);
      if (waitMs > 0) pause(waitMs);
      continue;
    }
    return isPromise(result) ? later(result) : done(result);
  }
}

/** A person records how a started request ended, after checking the outside world. */
export function resolve(path: string, rules: Rules, prefix: string, who: string, how: { done: unknown } | { failed: string }, at?: string): RequestInfo {
  const log = update(path, (log) => {
    const q = findIn(rules, log, prefix);
    if (q.status !== 'started') throw new KeeperError(`keeper: that request is ${q.status}; only a started one with no outcome is resolved`);
    if (q.who === who) throw new KeeperError('keeper: self resolve: whoever asked cannot say how it ended; someone else checks the outside world');
    return 'done' in how ? gate.done(rules, log, q.id, now(log, at), [{ resolved_by: who, found: how.done }])
      : gate.fail(rules, log, q.id, now(log, at), `resolved by ${who}: ${how.failed}`);
  });
  return findIn(rules, log, prefix);
}

// ---- slips: asking from a machine that does not hold the log ----
export interface Slip { who: string; what: string; rule: string; data: unknown; asked_at: string }
export type SlipFile = { id: string; file: string; slip: Slip } | { file: string; problem: string };
export interface IngestReport { taken: { slip: string; id: string }[]; refused: { file: string; reason: string }[]; known: number }

/** Write a request slip into the inbox folder and return its id. A slip is one small file named
 *  after its own content, so two parties writing slips never touch the same file. The keeper of
 *  the log takes slips in with ingest. */
export function submit(inbox: string, who: string, what: string, rule: string, data: unknown = null, at?: string): string {
  const slip: Slip = { who, what, rule, data: data ?? null, asked_at: at ?? new Date().toISOString().slice(0, 19) + 'Z' };
  for (const key of ['who', 'what', 'rule'] as const) {
    if (typeof slip[key] !== 'string' || !slip[key]) throw new KeeperError(`keeper: a slip needs ${key}`);
  }
  let id: string;
  try {
    id = hash(slip);
  } catch {
    throw new KeeperError('keeper: the data of a slip must be plain data');
  }
  mkdirSync(inbox, { recursive: true });
  const target = join(inbox, id.slice(0, 16) + '.json');
  writeNew(target, JSON.stringify(slip, null, 1) + '\n'); // not through a link (29 Nov 2026)
  return id;
}

/** The slips waiting in the inbox, in name order. */
export function slips(inbox: string): SlipFile[] {
  if (!existsSync(inbox)) return [];
  const out: SlipFile[] = [];
  for (const name of readdirSync(inbox).sort()) {
    const file = join(inbox, name);
    if (!name.endsWith('.json') || name.endsWith('.refused.json') || !lstatSync(file).isFile()) continue; // a link is not read
    let slip: Slip | undefined, id = '';
    try {
      const v = JSON.parse(readFileSync(file, 'utf8'));
      if (typeof v === 'object' && v !== null && !Array.isArray(v) && Object.keys(v).sort().join() === 'asked_at,data,rule,what,who') { slip = v; id = hash(v); }
    } catch { /* not a slip */ }
    if (!slip) out.push({ file, problem: 'not a slip' });
    else if (id.slice(0, 16) + '.json' !== name) out.push({ file, problem: 'the name does not match the content: the slip was edited' });
    else out.push({ id, file, slip });
  }
  return out;
}

/** Remove a slip's file. Another keeper working on the same inbox may have removed it already. */
const remove = (file: string): void => {
  try {
    unlinkSync(file);
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code !== 'ENOENT') throw e;
  }
};

const hasSlip = (log: Chain, id: string): boolean =>
  log.some((l) => { const d = (l.entry as { detail: { kind?: string; data?: { slip?: string } | null } }).detail; return d.kind === 'request' && d.data?.slip === id; });

/** Take every slip in the inbox into the log, one request each, and remove its file. Only the
 *  keeper of the log calls this, so the log has one writer however many parties ask. The request's
 *  data is {slip, asked_at, payload}. A slip already in the log is not taken twice. accept(slip)
 *  may return a reason to refuse one; a refused slip is renamed <name>.refused.json. */
export function ingest(path: string, rules: Rules, inbox: string, accept?: (slip: Slip) => string | null | undefined, at?: string): IngestReport {
  const report: IngestReport = { taken: [], refused: [], known: 0 };
  for (const item of slips(inbox)) {
    if ('slip' in item && hasSlip(load(path), item.id)) { // it came round again: drop it quietly, before judging it
      report.known++;
      remove(item.file);
      continue;
    }
    let reason: string | null | undefined = 'problem' in item ? item.problem : accept ? accept(item.slip) : null;
    if (!reason && 'slip' in item) {
      const { slip, id } = item;
      try {
        let took = false;
        const log = update(path, (log) => {
          // Asked again inside the lock: another keeper may have taken it in the meantime.
          if (hasSlip(log, id)) return log;
          took = true;
          return gate.request(rules, log, slip.who, slip.what, slip.rule, now(log, at), { slip: id, asked_at: slip.asked_at, payload: slip.data });
        });
        if (!took) report.known++;
        else report.taken.push({ slip: id, id: head(log) });
        remove(item.file);
        continue;
      } catch (e) {
        const msg = (e as Error).message;
        if (msg.includes('locked by another writer') || msg.includes('cannot read a log') || msg.includes('was cut')) throw e;
        reason = msg;
      }
    }
    const refused = item.file.slice(0, -'.json'.length) + '.refused.json';
    // Until 29 Nov 2026 the refused note was written through whatever stood at its name: an inbox writer (an agent) who put a link there, to a file of the keeper's owner, had that file overwritten. Now it is written to a new file of its own and renamed into place, which replaces a link instead of following it; and a link in the inbox is not read as a slip.
    writeNew(refused, JSON.stringify({ reason, slip: 'slip' in item ? item.slip : null }, null, 1) + '\n');
    remove(item.file);
    report.refused.push({ file: refused, reason: reason as string });
  }
  return report;
}

export default { init, load, save, update, now, requests, pending, find, audit, request, answer, check, act, resolve, submit, slips, ingest };
