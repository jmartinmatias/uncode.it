/**
 * keeper — Level 4 Primitive
 *
 * Keeps a gate's log in a file, so that programs and people can share one gate across runs:
 * load and save with the head checked, one writer at a time, the clock, and the pattern for
 * acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
 * The file is the same in every language: {"log": [...], "head": "..."}.
 */
import { closeSync, existsSync, fsyncSync, openSync, readFileSync, renameSync, unlinkSync, writeSync } from 'node:fs';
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

function write(path: string, log: Chain): void {
  const tmp = path + '.tmp';
  const fd = openSync(tmp, 'w');
  writeSync(fd, JSON.stringify({ log, head: head(log) }, null, 1) + '\n');
  fsyncSync(fd);
  closeSync(fd);
  renameSync(tmp, path); // the file is the old log or the new one, never half of each
}

/** Create an empty log. Refused when the file exists: a log is never started over. */
export function init(path: string): void {
  if (existsSync(path)) throw new KeeperError(`keeper: ${path} exists; a log is never started over`);
  write(path, []);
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

const pause = (ms: number): void => { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); };

/** Load, change, save, with one writer at a time. Nothing is saved when change throws. */
export function update(path: string, change: (log: Chain) => Chain, waitMs = 5000): Chain {
  const lock = path + '.lock', deadline = Date.now() + waitMs;
  for (;;) {
    try {
      closeSync(openSync(lock, 'wx', 0o600));
      break;
    } catch {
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

export type Outcome = { ok: true; result: unknown } | { ok: false; reason: string };

/** Carry out an allowed request, at most once. "start" is saved to the file before effect runs;
 *  effect gets the request and returns the result, or throws to report a failure. A request found
 *  started, with no outcome, is not run: a person has to find out what happened and call resolve. */
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => unknown, at?: string): Outcome {
  const started = update(path, (log) => {
    const q = findIn(rules, log, prefix);
    if (q.status === 'started') throw new KeeperError('keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it');
    if (q.status !== 'allowed') throw new KeeperError(`keeper: that request is ${q.status}, not allowed`);
    return gate.start(rules, log, q.id, now(log, at));
  });
  const q = findIn(rules, started, prefix);
  let result: unknown;
  try {
    result = effect(q);
  } catch (e) {
    const reason = (String((e as Error)?.message ?? e) || 'failed').slice(0, 300);
    update(path, (log) => gate.fail(rules, log, q.id, now(log, at), reason));
    return { ok: false, reason };
  }
  update(path, (log) => gate.done(rules, log, q.id, now(log, at), [result ?? null]));
  return { ok: true, result: result ?? null };
}

/** A person records how a started request ended, after checking the outside world. */
export function resolve(path: string, rules: Rules, prefix: string, who: string, how: { done: unknown } | { failed: string }, at?: string): RequestInfo {
  const log = update(path, (log) => {
    const q = findIn(rules, log, prefix);
    if (q.status !== 'started') throw new KeeperError(`keeper: that request is ${q.status}; only a started one with no outcome is resolved`);
    return 'done' in how ? gate.done(rules, log, q.id, now(log, at), [{ resolved_by: who, found: how.done }])
      : gate.fail(rules, log, q.id, now(log, at), `resolved by ${who}: ${how.failed}`);
  });
  return findIn(rules, log, prefix);
}

export default { init, load, save, update, now, requests, pending, find, audit, request, answer, check, act, resolve };
