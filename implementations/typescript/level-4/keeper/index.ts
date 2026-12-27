/**
 * keeper — Level 4 Primitive
 *
 * Keeps a gate's log in a file, so that programs and people can share one gate across runs:
 * load and save with the head checked, one writer at a time, the clock, and the pattern for
 * acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
 * The file is the same in every language: {"log": [...], "head": "..."}. It may name a "limit",
 * and a file that goes on from an older one has "goes_on" where this has "log" (26 Dec 2026; until
 * then "rolled").
 */
import { closeSync, existsSync, fchmodSync, fstatSync, fsyncSync, linkSync, lstatSync, mkdirSync, openSync, readdirSync, readFileSync, readlinkSync, readSync, realpathSync, renameSync, statSync, unlinkSync, writeSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import { hostname } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { hash } from '../../level-0/hash/index';
import { repaired, validValue } from '../../level-0/valid-text/index';
import { Chain, GENESIS, Link, append, firstBroken, head } from '../../level-1/chain/index';
import { sign } from '../../level-1/signature/index';
import { isWhen, make } from '../../level-2/record/index';
import * as gate from '../../level-3/gate/index';

export class KeeperError extends Error {}
export type Rules = gate.Rules;
export type RequestInfo = gate.RequestInfo;

const OPEN = ['waiting', 'allowed', 'started'];

/** How many records a file of a log may hold before the keeper goes on in a new file, for a log
 *  whose own file names no limit. null: such a log never rolls over. (7 Dec 2026: the owner's
 *  default is 1000. It is not switched on here: level 5 reads a log in several files since that
 *  day, and switching the default on is left to the owner's word. See "A log in several files"
 *  in specs/level-4/keeper/SPEC.md.) */
export const DEFAULT_LIMIT: number | null = null;

const wrap = <T>(call: () => T): T => {
  try {
    return call();
  } catch (e) {
    if (e instanceof KeeperError) throw e;
    throw new KeeperError((e as Error).message);
  }
};

// ---- what a log may hold ----
// (6 Dec 2026: until this day Python wrote NaN, Infinity and whole numbers beyond 2^53 - 1 into the
// log, which TypeScript and Go then could not read, and TypeScript and Go wrote data nested deeper
// than Python can read. One such request made the log unreadable for the other keepers. Now the
// three refuse the same values, with the same words, before anything is written.)
const MAX_WHOLE = Number.MAX_SAFE_INTEGER; // 2^53 - 1: the largest whole number every language reads back as it was written
const MAX_DEPTH = 100; // how deep lists and objects may be nested in what a caller hands over
const MAX_SLIP_BYTES = 1024 * 1024;
const NOT_FINITE = 'a number that is NaN or infinite cannot be kept in a log';
const TOO_BIG = 'a whole number beyond 9007199254740991 (2^53 - 1) cannot be kept in a log: write it as text';
const TOO_DEEP = 'data nested more than 100 levels deep cannot be kept in a log';
const TOO_LARGE = 'a slip larger than 1 MB is not taken';
const NOT_TEXT = 'text that is not valid Unicode cannot be kept in a log';
const LINK_DEPTH = MAX_DEPTH + 10; // a stored record wraps the caller's data in a few levels of its own

/** Why value cannot be kept in a log, or null when it can. Only numbers and nesting are judged
 *  here; what is not plain data at all is refused by the bricks below, as before. */
function unkept(value: unknown, room = MAX_DEPTH): string | null {
  if (typeof value === 'number') {
    if (!Number.isFinite(value)) return NOT_FINITE;
    return Math.abs(value) > MAX_WHOLE ? TOO_BIG : null; // a number that large has no fraction
  }
  if (typeof value === 'bigint') return value > BigInt(MAX_WHOLE) || value < -BigInt(MAX_WHOLE) ? TOO_BIG : null;
  if (value !== null && typeof value === 'object') {
    if (room <= 0) return TOO_DEEP;
    for (const item of Array.isArray(value) ? value : Object.values(value)) {
      const reason = unkept(item, room - 1);
      if (reason) return reason;
    }
  }
  return null;
}

const keep = (value: unknown): void => {
  const reason = unkept(value);
  if (reason) throw new KeeperError('keeper: ' + reason);
};

/** Whether value is or holds `undefined`. JSON does not write it: a field that holds it is left
 *  out and a list item becomes null, so what is read back has another seal. */
const holdsUndefined = (value: unknown): boolean =>
  value === undefined || (value !== null && typeof value === 'object' && (Array.isArray(value) ? value : Object.values(value)).some(holdsUndefined));
const NOT_READ_BACK = 'undefined cannot be kept in a log: leave the field out, or give null';

/** Plain data as a reader of the file will find it: what JSON writes of it. A field that holds
 *  `undefined` is left out, and `undefined` in a list is null. A value no log may hold, or that is
 *  not plain data, is refused. Everything that is sealed goes through here first.
 *  (24 Dec 2026: the seal was made over the value as handed in and the file held what JSON wrote.
 *  A tool that gave back { ok: true, error: undefined } was answered as done, and the log never
 *  checked out again: every later call on it was refused.) */
export const plain = (value: unknown): unknown => {
  keep(value);
  return wrap(() => {
    hash(value); // a function, a class instance: refused here, where JSON would drop or change it
    return JSON.parse(JSON.stringify(value));
  });
};

const keepLinks = (links: readonly unknown[]): void => {
  for (const link of links) {
    const reason = unkept(link, LINK_DEPTH) ?? (holdsUndefined(link) ? NOT_READ_BACK : null);
    if (reason) throw new KeeperError('keeper: ' + reason);
  }
};

/** The errors that say the lock was the trouble, not the log and not what was asked: the caller
 *  may try again (see act). */
const lockTrouble = new WeakSet<object>();
const locked = (message: string): KeeperError => {
  const e = new KeeperError(message);
  lockTrouble.add(e);
  return e;
};

/** The errors that say a save was made and is not known to be on disk: the file is in place, a
 *  reader sees it, and a power cut may still take it back. */
const inPlaceTrouble = new WeakSet<object>();
const inPlace = (message: string): KeeperError => {
  const e = new KeeperError(message);
  inPlaceTrouble.add(e);
  return e;
};

// ---- the file ----
/** Write all of text to an open file. (6 Dec 2026: one call to writeSync, whose count was not
 *  read. On a full disk, or at a file size limit, the system takes only part of the bytes: the
 *  cut-off file was then synced and renamed over the good log, and the write was acknowledged.) */
function writeAll(fd: number, text: string): void {
  const data = Buffer.from(text, 'utf8');
  let done = 0;
  while (done < data.length) {
    const n = writeSync(fd, data, done, data.length - done);
    if (!(n > 0)) throw new Error('the system took no more of the file');
    done += n;
  }
}

/** The file a log path stands for. (6 Dec 2026: a log path that was a symbolic link was replaced
 *  by a regular file at the first save, and the file it pointed to was left behind with the old
 *  log. Now the link is followed once, here, and the real file is the one locked and written.) */
export function real(path: string): string {
  try {
    return lstatSync(path).isSymbolicLink() ? realpathSync(path) : path;
  } catch {
    return path;
  }
}

/** The pid namespace of this process, where the system says it (Linux), else ''. Two containers
 *  that share a folder can have the same host name and the same pids; this tells them apart. */
function ns(): string {
  try {
    return readlinkSync('/proc/self/ns/pid');
  } catch {
    return '';
  }
}

/** Eight characters that stand for this host and pid namespace in the name of a writer's own file,
 *  the same in the three languages: the first 8 hex of SHA-256 of host, a newline, namespace. */
const tag = (): string => createHash('sha256').update(hostname() + '\n' + ns(), 'utf8').digest('hex').slice(0, 8);

/** The name of a file of this writer's own: <prefix><pid>.<8 hex>.<tag of host and namespace>.
 *  (6 Dec 2026: the name was <prefix><pid>.<8 hex>, and the sweep judged it by the pid alone, so it
 *  deleted the temporary file of a live writer on another machine whose pid was not in use here.
 *  With the tag, a file is swept only by a keeper on the host and namespace that made it.) */
const own = (prefix: string): string => `${prefix}${process.pid}.${randomBytes(4).toString('hex')}.${tag()}`;

/** Ask the system to put a rename on disk. (6 Dec 2026: only the file was synced, so after a power
 *  cut the new name could be missing.)
 *  (8 Dec 2026: every failure was dropped, so a save whose folder could not be put on disk
 *  returned as done. Now a failure is thrown, as the system's error, and nothing is done only
 *  where the system cannot sync a folder at all, which is exactly: on Windows, the folder cannot
 *  be opened for reading (EPERM, EACCES or EISDIR), or its sync answers EPERM; on any system, the
 *  sync itself answers EINVAL, EBADF, ENOTSUP or EOPNOTSUPP. See specs/level-neg2/STORAGE.md.) */
function syncDir(dir: string): void {
  const windows = process.platform === 'win32';
  const code = (e: unknown): string => String((e as NodeJS.ErrnoException)?.code);
  let fd: number;
  try {
    fd = openSync(dir || '.', 'r');
  } catch (e) {
    if (windows && ['EPERM', 'EACCES', 'EISDIR'].includes(code(e))) return;
    throw e;
  }
  try {
    fsyncSync(fd);
  } catch (e) {
    if (!(['EINVAL', 'EBADF', 'ENOTSUP', 'EOPNOTSUPP'].includes(code(e)) || (windows && code(e) === 'EPERM'))) throw e;
  } finally {
    closeSync(fd);
  }
}

/** Sync the folder after `what` was put into it; when that fails, say that `what` is in place and
 *  not known to survive. */
function settle(what: string, dir: string): void {
  try {
    syncDir(dir);
  } catch (e) {
    throw inPlace(`keeper: ${what} is in place, but its folder could not be synced (${(e as Error).message}): it is not known to survive a power cut`);
  }
}

/** Write text to target without following what stands at its name: to a new file of its own, then
 *  renamed into place, which replaces a link instead of writing through it (29 Nov 2026).
 *  (6 Dec 2026: when the rename failed, because a folder stood at the name, the new file was left
 *  behind on every run; and neither the file nor the folder was synced.) */
function writeNew(target: string, text: string): void {
  const tmp = `${target}.${process.pid}.${randomBytes(4).toString('hex')}.tmp`;
  try {
    const fd = openSync(tmp, 'wx');
    try {
      writeAll(fd, text);
      fsyncSync(fd);
    } finally {
      closeSync(fd);
    }
    renameSync(tmp, target);
  } catch (e) {
    try { unlinkSync(tmp); } catch { /* not made */ }
    throw e;
  }
  settle(`the file ${target}`, dirname(target));
}

/** Make dir, and the folders above it that are missing. (8 Dec 2026: a new inbox was not put on
 *  disk: the folder above it was not synced, so a power cut could take a first slip together with
 *  its inbox. Now the folder above each folder made here is synced, under the rule of syncDir,
 *  before anything is written into the new one.) */
function makeDirs(dir: string): void {
  const made: string[] = [];
  for (let at = dir; at; ) {
    try { lstatSync(at); break; } catch { made.push(at); }
    const above = dirname(at);
    if (above === at) break;
    at = above;
  }
  mkdirSync(dir, { recursive: true });
  for (const fresh of made.reverse()) settle(`the new folder ${fresh}`, dirname(fresh));
}

const BAD_LIMIT = 'keeper: a limit is a whole number of records, at least 2, or 0 for a log that never rolls over';

/** A limit is a whole number of records, at least 2, or 0 for a log that never rolls over. */
const limitOk = (limit: unknown): limit is number =>
  typeof limit === 'number' && Number.isInteger(limit) && (limit === 0 || (limit >= 2 && limit <= MAX_WHOLE));

function writeTo(file: string, log: Chain, mode?: number, limit?: number | null): void {
  // A file that goes on from an older one keeps its records under "rolled", not "log": a keeper
  // from before 7 Dec 2026 finds no "log" in it and refuses the file ("cannot read a log from
  // ..."), where it would otherwise have taken the carry record for a bad record and refused good
  // slips for it. For the same reason a file whose carry record is of the third form keeps them under
  // "goes_on" (26 Dec 2026): a keeper from before would have taken a key that was used three files ago
  // for a new one.
  const stored: Record<string, unknown> = { [nameFor(carriedBy(log))]: log, head: head(log) };
  if (limit !== undefined && limit !== null) stored.limit = limit;
  const fd = openSync(file, 'wx'); // a new file, never through a link
  try {
    writeAll(fd, JSON.stringify(stored, null, 1) + '\n');
    if (mode !== undefined) fchmodSync(fd, mode);
    fsyncSync(fd);
  } finally {
    closeSync(fd); // (6 Dec 2026: left open when the write failed)
  }
}

function stillLocked(path: string, lock?: string, token?: string | null): void {
  if (lock !== undefined && tokenOf(lock) !== token) {
    throw locked(`keeper: the lock of ${path} was taken from this writer before it saved (it was cleared or deleted while the writer was alive); nothing was written`);
  }
}

function write(path: string, log: Chain, lock?: string, token?: string | null, limit?: number | null): void {
  // Until 29 Nov 2026 the save went through a fixed <log>.tmp, opened for writing, so a link put at that name by someone who could write to the log's folder had a file of the keeper's owner overwritten. Now a new file of this writer's own, created exclusively; one left by a writer that died is swept.
  // (6 Dec 2026: four things were wrong here. A disk error came out as a bare Error. The new file
  // had the mode the system gives a new file, so a log its owner had made 0600 became 0644 at the
  // next save. The folder was not synced after the rename. And a writer whose lock had been
  // cleared or deleted while it was alive still renamed its file over the log, over what the
  // writer after it had saved: now it reads the lock again first, and gives up when the lock is
  // not its own.)
  const tmp = own(`${path}.tmp.`);
  try {
    let mode: number | undefined;
    try { mode = statSync(path).mode & 0o7777; } catch { mode = undefined; }
    writeTo(tmp, log, mode, limit);
    stillLocked(path, lock, token);
    renameSync(tmp, path); // the file is the old log or the new one, never half of each
  } catch (e) {
    try { unlinkSync(tmp); } catch { /* not made, or renamed already */ }
    if (e instanceof KeeperError) throw e;
    throw new KeeperError(`keeper: cannot save ${path}: ${(e as Error).message}`);
  }
  // (8 Dec 2026) From here the new log is at the name. A folder sync that fails is an error: the
  // caller is told the save is in place and not known to survive.
  settle(`the save of ${path}`, dirname(path));
}

/** Put an empty log at path only if nothing is there; true when this call made it. The log
 *  appears whole or not at all, and a log that exists is never replaced, however many programs
 *  start at the same moment. Until 25 Nov 2026 init checked and then wrote, through the file the
 *  writers use: programs starting together could crash, or replace a log that held records. */
function create(path: string, limit?: number | null): boolean {
  if (limit !== undefined && limit !== null && !limitOk(limit)) throw new KeeperError(BAD_LIMIT);
  const mine = own(`${path}.new.`);
  try {
    writeTo(mine, [], undefined, limit);
  } catch (e) {
    try { unlinkSync(mine); } catch { /* not made */ }
    throw new KeeperError(`keeper: cannot create a log at ${path}: ${(e as Error).message}`);
  }
  try {
    linkSync(mine, path); // fails when path exists; never replaces it
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'EEXIST') return false;
    throw new KeeperError(`keeper: cannot create a log at ${path}: ${(e as Error).message}`);
  } finally {
    unlinkSync(mine);
  }
  settle(`the new log ${path}`, dirname(path));
  return true;
}

/** Create an empty log. Refused when the file exists: a log is never started over.
 *  With a limit, the log goes on in a new file once a file holds that many records. */
export function init(path: string, limit?: number | null): void {
  if (!create(path, limit)) throw new KeeperError(`keeper: ${path} exists; a log is never started over (openLog goes on with it)`);
}

/** Make sure there is a log at path: create an empty one if nothing is there, otherwise check that
 *  what is there is a log. Safe from any number of programs at once. True when this call created it.
 *  The limit is given to a log this call creates and to no other. */
export function openLog(path: string, limit?: number | null): boolean {
  const made = create(path, limit);
  readFile(path);
  return made;
}

/** Read the log and check it against its recorded head. A log that holds a value no keeper writes
 *  (see MAX_WHOLE, MAX_DEPTH) is refused with the reason. (6 Dec 2026: such a log, written by
 *  Python, was called cut, "the log was cut or its head changed", which it was not.)
 *
 *  (7 Dec 2026) A log may be in several files. load gives a log that is whole in one file, as it
 *  always did, and refuses a file that goes on from an older one: a program that takes what it is
 *  handed for the whole history would misread it. With rolled = true it gives that one file, its
 *  carry record first; parts gives every file. */
export function load(path: string, rolled = false): Chain {
  const { log } = readFile(path);
  if (!rolled && gate.carried(log) !== null) {
    throw new KeeperError(`keeper: ${path} goes on from an older file (it starts with a carry record), and load reads a log that is whole in one file: read every file with parts, or this one with load(path, true)`);
  }
  return log;
}

const isObject = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);

// A count as it is written. The limit of a file, and the number of the file and the count of
// records in a carry record, are whole numbers as written: 2, not 2.0 and not 2e0. The Python and
// Go keepers refuse the other spellings, the stamps do not tell them apart, and JavaScript reads
// both as the same number: so the text of the file is asked. Which names were written with a
// fraction or an exponent is kept here, by the object that holds them. (7 Dec 2026, the second
// form of the carry record) The same for the `steps` of a machine, and for a number in a list,
// kept by the list under its place: the file of a pair [id, file] under a key.
const COUNTS = ['limit', 'file', 'records', 'steps'];
const notWhole = new WeakMap<object, Set<string>>();
// No number with a fraction or an exponent anywhere in the text: the usual file, read the fast way.
const HAS_FRACTION = /[0-9]\.[0-9]|[0-9][eE][+-]?[0-9]+(?:[\s,}\]]|$)/;
type Reviver = (this: unknown, key: string, value: unknown, context?: { source?: string }) => unknown;

/** JSON.parse, which also remembers the counts that were not written as whole numbers. */
export function parse(text: string): unknown {
  if (!HAS_FRACTION.test(text)) return JSON.parse(text);
  return (JSON.parse as (text: string, reviver: Reviver) => unknown)(text, function (key, value, context) {
    if (typeof value === 'number' && (COUNTS.includes(key) || Array.isArray(this)) && typeof context?.source === 'string' && !/^-?[0-9]+$/.test(context.source) && typeof this === 'object' && this !== null) {
      if (!notWhole.has(this)) notWhole.set(this, new Set());
      notWhole.get(this)!.add(key);
    }
    return value;
  });
}

/** The first name that an object in this text, which JSON.parse has read, gives twice, or null. JSON.parse keeps
 *  the last of the two and says nothing, so the names are read from the text, sign by sign: a pattern for a
 *  whole text runs out of stack on one of some ten million characters. */
export function namesTwice(text: string): string | null {
  const open: Set<string>[] = [];
  for (let at = 0; at < text.length; at++) {
    if (text[at] === '{') open.push(new Set());
    else if (text[at] === '}') open.pop();
    else if (text[at] === '"') {
      const from = at;
      for (at++; text[at] !== '"'; at++) if (text[at] === '\\') at++;
      let next = at + 1;
      while (/\s/.test(text[next] ?? '')) next++;
      if (text[next] !== ':') continue;
      const names = open[open.length - 1], field = JSON.parse(text.slice(from, at + 1)) as string;
      if (names.has(field)) return field;
      names.add(field);
    }
  }
  return null;
}

/** The rules in a JSON file. A name given twice in one object is refused: JSON.parse takes the last one without a
 *  word, so of two rules "pay" the first could ask for two people and nobody was asked. */
export function readRules(path: string): Rules {
  let text = '', rules: unknown = null;
  try { text = readFileSync(path, 'utf8'); rules = JSON.parse(text); } catch { /* said below */ }
  if (typeof rules !== 'object' || rules === null || Array.isArray(rules)) throw new KeeperError(`keeper: cannot read rules from ${path}`);
  const twice = namesTwice(text);
  if (twice !== null) throw new KeeperError(`keeper: cannot read rules from ${path}: it gives a name twice in one object, ${JSON.stringify(twice)}, so two readers can read two rules in it`);
  return rules as Rules;
}

/** Whether holder[key] is a whole number, and was written as one in the file parse read it from. */
export const whole = (holder: Record<string, unknown> | unknown[], key: string): boolean => {
  const n = (holder as Record<string, unknown>)[key];
  return typeof n === 'number' && Number.isInteger(n) && !notWhole.get(holder)?.has(key);
};

/** A carry record: of the third form, or of the second (OldCarry), which no keeper writes since 26 Dec 2026. */
interface CarryBase { kind: 'carry'; file: number; from: string; records: number; open: RequestInfo[] }
interface NewCarry extends CarryBase { first: string; ended: gate.EndedRow[] }
interface OldCarry extends CarryBase, gate.CarryState {
  slips: string[];
  keys: Record<string, Record<string, [string, number][]>>;
  machines: Record<string, Record<string, Machine>>;
}
type Carry = NewCarry | OldCarry;
const isOld = (d: Carry): d is OldCarry => gate.namesAll(d as unknown as Record<string, unknown>);
/** A machine in a carry record: the id of its last step, the number of the file it is in, how many steps. */
interface Machine { last: string; file: number; steps: number }

/** The names the records of a file may stand under, and the one they stand under by the carry record it starts with. */
const NAMES = ['log', 'rolled', 'goes_on'];
const nameFor = (carry: Carry | null): string => (carry === null ? 'log' : isOld(carry) ? 'rolled' : 'goes_on');

/** Whether the detail of a carry record has the keeper's own fields; the gate judges the rest. */
function carryOk(d: Record<string, unknown>): boolean {
  if (!(whole(d, 'file') && (d.file as number) >= 1 && gate.isId(d.from) && whole(d, 'records') && (d.records as number) >= (d.file as number)
    && Array.isArray(d.open) && d.open.every(isObject))) return false;
  const has = (name: string): boolean => Object.prototype.hasOwnProperty.call(d, name);
  if (!gate.namesAll(d)) return gate.isId(d.first) && gate.endedOk(d.ended) && !has('slips') && !has('keys') && !has('machines');
  const taken = d.slips;
  return isObject(d.finished) && !has('ended') && !has('first')
    && Array.isArray(taken) && taken.every(gate.isId) && taken.every((x, i) => i === 0 || taken[i - 1] < x)
    && keysOk(d.keys, d.file as number) && machinesOk(d.machines, d.file as number);
}

/** Whether holder[key] is the number of a file before the one a carry record with `file` = top starts. */
const fileOk = (holder: Record<string, unknown> | unknown[], key: string, top: number): boolean =>
  whole(holder, key) && ((holder as Record<string, number>)[key]) >= 1 && ((holder as Record<string, number>)[key]) <= top;

/** {rule: {how: [ids in text order]}}: no empty part. The gate asks this of the file it is given; of the
 *  carry record of an older file, which the gate is not given, the walk back asks it (carryOf). */
const finishedOk = (finished: unknown): boolean => isObject(finished) && Object.entries(finished).every(([rule, by]) => rule !== ''
  && isObject(by) && Object.keys(by).length > 0 && Object.entries(by).every(([how, ids]) => ['done', 'failed', 'denied'].includes(how)
    && Array.isArray(ids) && ids.length > 0 && ids.every(gate.isId) && ids.every((x, i) => i === 0 || ids[i - 1] < x)));

/** {who: {key: [[id, file], ...]}}: no empty part, and the files of one key never go down. */
function keysOk(keys: unknown, top: number): boolean {
  if (!isObject(keys)) return false;
  for (const [who, by] of Object.entries(keys)) {
    if (!who || !isObject(by) || Object.keys(by).length === 0) return false;
    for (const ended of Object.values(by)) {
      if (!Array.isArray(ended) || ended.length === 0) return false;
      if (!ended.every((pair) => Array.isArray(pair) && pair.length === 2 && gate.isId(pair[0]) && fileOk(pair, '1', top))) return false;
      if (ended.some((pair, i) => i > 0 && ended[i - 1][1] > pair[1])) return false;
    }
  }
  return true;
}

/** {who: {machine: {last, file, steps}}}: the id of the last step, its file, how many steps. */
function machinesOk(machines: unknown, top: number): boolean {
  if (!isObject(machines)) return false;
  for (const [who, by] of Object.entries(machines)) {
    if (!who || !isObject(by) || Object.keys(by).length === 0) return false;
    for (const m of Object.values(by)) {
      if (!isObject(m) || Object.keys(m).sort().join() !== 'file,last,steps' || !gate.isId(m.last)
        || !fileOk(m, 'file', top) || !whole(m, 'steps') || (m.steps as number) < 1) return false;
    }
  }
  return true;
}

export const FIRST_FORM = 'starts with a carry record of the first form, without "keys" and "machines": no released keeper wrote '
  + 'that form, and this keeper does not read it';

/** The detail of the carry record a file read by readFile starts with, or null. */
const carriedBy = (log: Chain): Carry | null => gate.carried(log) as Carry | null;

/** One file of a log, checked against its recorded head: the links, and the limit it names or null.
 *  The first file of a log is {"log": [...], "head"}; a file that goes on from an older one is
 *  {"goes_on": [...], "head"} and starts with a carry record; {"rolled": [...], "head"} is what
 *  keepers wrote until 26 Dec 2026. Each may name a "limit". */
function readFile(path: string): { log: Chain; limit: number | null } {
  return linksOf(path, bytesOf(path));
}

function bytesOf(path: string): Buffer {
  try {
    return readFileSync(path);
  } catch {
    throw new KeeperError(`keeper: cannot read a log from ${path}`);
  }
}

/** readFile, of the bytes that were read from path. gives: the carry record the file before this one
 *  gives, worked out by the caller, in the second form (true) or the third (false), or null. A file
 *  that starts with that very record has it as its first link, the one worked out, and it is not
 *  looked through again. */
function linksOf(path: string, data: Buffer, gives: ((old: boolean) => Link | null) | null = null): { log: Chain; limit: number | null } {
  let log: Chain, stored: string, name: string, limit: number | null;
  try {
    // (24 Dec 2026) bytes that are not text are refused, not read as U+FFFD: the other keepers refuse them
    const got: unknown = parse(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(data));
    if (!isObject(got)) throw new Error('shape');
    const under = NAMES.filter((one) => Object.prototype.hasOwnProperty.call(got, one));
    if (under.length !== 1) throw new Error('shape');
    [name] = under;
    const links = got[name];
    if (!Array.isArray(links) || typeof got.head !== 'string') throw new Error('shape');
    if (got.limit !== undefined && got.limit !== null && !(limitOk(got.limit) && whole(got, 'limit'))) throw new Error('limit');
    log = links;
    stored = got.head;
    limit = (got.limit as number | null | undefined) ?? null;
  } catch {
    throw new KeeperError(`keeper: cannot read a log from ${path}`);
  }
  const given = gives !== null && name !== 'log' ? gives(name === 'rolled') : null;
  const known = given !== null && log.length > 0 && isGiven(log[0], given);
  if (known) log = [given, ...log.slice(1)];
  for (let at = known ? 1 : 0; at < log.length; at++) {
    const reason = unkept(log[at], LINK_DEPTH);
    if (reason) throw new KeeperError(`keeper: ${path}: record ${at}: ${reason}`);
  }
  let actual: string;
  try {
    actual = head(log);
  } catch {
    throw new KeeperError(`keeper: ${path} does not hold a log`);
  }
  if (actual !== stored) throw new KeeperError(`keeper: ${path}: the log was cut or its head changed`);
  const before = gate.carried(log);
  const has = (field: string): boolean => Object.prototype.hasOwnProperty.call(before, field);
  // (7 Dec 2026) The carry record gained two fields the day it was made. A log rolled over by
  // the form of that morning was never in a release: it is refused, by name.
  if (name === 'rolled' && before !== null && gate.namesAll(before) && !has('keys') && !has('machines')) throw new KeeperError(`keeper: ${path} ${FIRST_FORM}`);
  if (name !== nameFor(carriedBy(log)) || (before !== null && !known && !carryOk(before))) throw new KeeperError(`keeper: ${path} does not hold a log`);
  return { log, limit };
}

/** Whether a link read from a file is this carry record, and one the file may hold: the numbers of the
 *  keeper's own fields must be whole numbers as written (`carryOk`). */
function isGiven(link: unknown, given: Link): boolean {
  if (!alike(link, given)) return false;
  const d = (link as { entry: { detail: Carry } }).entry.detail;
  return whole(d as unknown as Record<string, unknown>, 'file') && whole(d as unknown as Record<string, unknown>, 'records')
    && (!isOld(d) || (Object.values(d.keys).every((by) => Object.values(by).every((ended) => ended.every((pair) => whole(pair, '1'))))
      && Object.values(d.machines).every((by) => Object.values(by).every((m) => whole(m as unknown as Record<string, unknown>, 'file') && whole(m as unknown as Record<string, unknown>, 'steps')))))
    && unkept({ entry: { detail: { open: d.open } } }, LINK_DEPTH) === null;
}

/** Whether two values of JSON hold the same: the same names with the same values, the same items in the
 *  same order. It goes no deeper than b does. */
function alike(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a !== 'object' || typeof b !== 'object' || a === null || b === null || Array.isArray(a) !== Array.isArray(b)) return false;
  if (Array.isArray(a)) return a.length === (b as unknown[]).length && a.every((item, i) => alike(item, (b as unknown[])[i]));
  const names = Object.keys(a);
  return names.length === Object.keys(b).length
    && names.every((name) => Object.prototype.hasOwnProperty.call(b, name) && alike((a as Record<string, unknown>)[name], (b as Record<string, unknown>)[name]));
}

/** Write a whole log to path, as one file. The file names a limit only when one is given. */
export const save = (path: string, log: Chain, limit?: number | null): void => {
  keepLinks(log);
  if (limit !== undefined && limit !== null && !limitOk(limit)) throw new KeeperError(BAD_LIMIT);
  write(real(path), log, undefined, undefined, limit);
};

// ---- a log in several files (7 Dec 2026; SPEC.md, "A log in several files") ----
/** The id of the slip that ingest made this request of, or null when it made it of none: the data
 *  is exactly {slip, asked_at, payload} and, put back together as a slip, has that very id. */
function slipMade(who: unknown, what: unknown, rule: unknown, data: unknown): string | null {
  if (!isObject(data) || Object.keys(data).sort().join() !== 'asked_at,payload,slip') return null;
  try {
    const id = hash({ who, what, rule, data: data.payload, asked_at: data.asked_at });
    return id === data.slip ? id : null;
  } catch {
    return null;
  }
}

/** The file that goes on from `old`, before anything is added to it: one carry record.
 *  second: in the second form, to compare one that a log has. */
function carry(rules: Rules, old: Chain, second = false): Chain {
  const e = handedOn(rules, old, false, second);
  return append([], wrap(() => make(e.who, e.what, e.rule, e.when, e.detail)));
}

/** For the tests, and for nothing else: whether the file that goes on from `old` is written as it was
 *  before 26 Dec 2026, in the second form. */
export const forTests = { second: (_old: Chain): boolean => false };

/** What the carry record after `old` says. It holds what a call reads from the history and would no
 *  longer find: the number of the file before, its last stamp and the stamp of its first record; how many
 *  records all the files before hold; every open request in full; and `ended`, one row for each request that ended in `old`, in the
 *  order gate.requests gives them: {id, who, rule, how}, and `key`, `machine` and `slip` for one whose
 *  data is an object with a text `key`, with a text `machine`, or made of a slip. Its time is the time
 *  of the last record before it. It is a function of the rules and of `old` alone, so a checker computes
 *  it again and compares. What ended in the files before `old` stands in the carry record `old` starts
 *  with, and so on back to the first: see Past.
 *  The names stand in the order the Python keeper writes them: the files are the same.
 *
 *  (26 Dec 2026) That is the third form. The second named every finished request of all the files
 *  before, so on a log of 20 000 calls the carry records were 122 of its 158 MB, each file's as long as
 *  the history. second: the record in that form, for a log that has it:
 *    finished  {rule: {how: [ids in text order]}};
 *    slips     the ids of the slips whose requests are finished, in text order;
 *    keys      {who: {key: [[id, file], ...]}}: the finished requests whose data is an object
 *              with a text `key`, under who asked and that key, each with the number of the file
 *              it ended in, in the order they ended;
 *    machines  {who: {machine: {last, file, steps}}}: for the requests that are done and whose
 *              data is an object with a text `machine`: the id of the last of them, the number
 *              of the file it was done in, and how many there are.
 *  Both are what the carry record of `old` held, and what the requests that ended in `old` add,
 *  taken in the order gate.requests gives them: those carried into `old` first, then those
 *  asked in it. They are built in maps, so that an asker or a key named like a part of every
 *  object ("__proto__") is a name like any other.
 *
 *  known: the carry record `old` starts with is one this function gave, not one read from a file. */
function handedOn(rules: Rules, old: Chain, known = false, second = false): { who: string; what: string; rule: string; when: string; detail: Carry } {
  const last = carriedBy(old);
  const rows = wrap(() => gate.requests(rules, old, known ? 1 : 0));
  const number = (last ? last.file : 0) + 1;
  const base = <T extends object>(first: T): CarryBase & T => ({ kind: 'carry', file: number, from: head(old), ...first, records: (last ? last.records : 0) + old.length, open: rows.filter((row) => OPEN.includes(row.status)) });
  const entry = (detail: Carry): { who: string; what: string; rule: string; when: string; detail: Carry } =>
    ({ who: 'keeper', what: 'carry', rule: 'carry', when: (old[old.length - 1].entry as { when: string }).when, detail });
  if (!second) return entry({ ...base({ first: old[0].seal }), ended: rows.filter((row) => !OPEN.includes(row.status)).map(endedRow) });
  if (last !== null && !isOld(last)) throw new KeeperError('the carry record names every finished request, and the one of the file before it does not');
  const before = last;
  const state = wrap(() => gate.carryState(rules, old, rows));
  const taken = new Set<string>(before ? before.slips : []);
  const under = <T>(by: Record<string, Record<string, T>> | undefined, copy: (x: T) => T): Map<string, Map<string, T>> =>
    new Map(Object.entries(by ?? {}).map(([who, names]) => [who, new Map(Object.entries(names).map(([name, x]) => [name, copy(x)]))]));
  const keys = under(before?.keys, (ended) => ended), added = new Set<[string, number][]>();
  const machines = under(before?.machines, (m) => ({ ...m }));
  const at = <T>(all: Map<string, Map<string, T>>, who: string, name: string, fresh: () => T): T => {
    if (!all.has(who)) all.set(who, new Map());
    const by = all.get(who)!;
    if (!by.has(name)) by.set(name, fresh());
    return by.get(name)!;
  };
  for (const row of rows) {
    if (OPEN.includes(row.status)) continue;
    const id = slipMade(row.who, row.what, row.rule, row.data);
    if (id) taken.add(id);
    const data = row.data;
    if (!isObject(data)) continue;
    const own = (name: string): unknown => Object.prototype.hasOwnProperty.call(data, name) ? data[name] : undefined;
    const key = own('key'), machine = own('machine'), who = row.who as string;
    if (typeof key === 'string') {
      let ended = at(keys, who, key, () => []);
      if (!added.has(ended)) { // the first of this file: a list of its own, for nothing of old is written to
        keys.get(who)!.set(key, ended = [...ended]);
        added.add(ended);
      }
      ended.push([row.id, number]);
    }
    if (row.status === 'done' && typeof machine === 'string') {
      const m = at(machines, who, machine, () => ({ steps: 0, last: '', file: 0 })); // the names in the order the Python keeper writes them
      m.last = row.id; m.file = number; m.steps += 1;
    }
  }
  const plain = <T>(all: Map<string, Map<string, T>>): Record<string, Record<string, T>> => named([...all].map(([who, by]) => [who, named([...by])]));
  return entry({ ...base({}), finished: state.finished, slips: [...taken].sort(), keys: plain(keys), machines: plain(machines) });
}

/** What a carry record says of a request that ended in the file before it. */
function endedRow(row: RequestInfo): gate.EndedRow {
  const out: gate.EndedRow = { id: row.id, who: row.who, rule: row.rule, how: row.status }, data = row.data;
  if (!isObject(data)) return out;
  for (const name of ['key', 'machine'] as const) {
    const value = Object.prototype.hasOwnProperty.call(data, name) ? data[name] : undefined;
    if (typeof value === 'string') out[name] = value;
  }
  const slip = slipMade(row.who, row.what, row.rule, data);
  if (slip !== null) out.slip = slip;
  return out;
}

/** The place of the first item of a list in text order that is not before `x`. */
function placeOf(list: string[], x: string): number {
  let lo = 0, hi = list.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (list[mid] < x) lo = mid + 1; else hi = mid;
  }
  return lo;
}

/** A finished request a carry record names, and that record as a log of its own. */
interface Named { id: string; rule: string; how: gate.Status; by: Chain }

/** The last stamp of an older file -> the last stamp of the file before it, for the files whose every seal
 *  this process has checked: see Past.stamp. */
const BEFORE = new Map<string, string>();
/** Forget what this process has found out about older files: what a new process knows. For tests. */
export const forget = (): void => { BEFORE.clear(); CHECKED.clear(); };

/** Remember what an older file, whose every seal has been checked, says of the file before it. */
function noteBefore(log: Chain): void {
  const d = carriedBy(log);
  if (d !== null) BEFORE.set(head(log), d.from);
}

/** What the files before the newest hold of finished requests, for one call. (26 Dec 2026) A carry
 *  record names what ended in the file before it. So whoever looks for a key, a slip, a machine or a
 *  finished request goes back from the newest file, from one carry record to the one before: that of the
 *  file it names, which must end at the stamp it names and start with the record whose stamp it names.
 *  One of the second form names everything before it, and there the way ends. Of each older file only the
 *  start and the last lines are read (firstLink). What was read is held for as long as the one call lasts.
 *
 *  So the newest file, which the gate checks whole, stands for every one of these records: a record
 *  changed in an older file, and sealed again, is not the one named. Without the stamp of the first
 *  record a writer believed it, and a key it no longer named was asked anew. Before an action runs the
 *  whole log is checked (wholeLog). */
export class Past {
  private readonly path: string;
  private readonly held = new Map<string, Link>();

  constructor(path: string) { this.path = path; }

  /** The carry records of the log whose newest file is `log`, newest first. */
  private* links(log: Chain): Generator<{ link: Link; d: Carry }> {
    let d = carriedBy(log), link = log[0];
    while (d !== null) {
      yield { link, d };
      if (isOld(d) || d.file === 1) return;
      const at = d.from + d.first;
      if (!this.held.has(at)) this.held.set(at, carryOf(real(this.path), d.file, d.from, d.first));
      link = this.held.get(at)!;
      d = carriedBy([link]);
    }
  }

  /** The stamp the older file with this number ends at, as the carry record after it names it.
   *  (27 Dec 2026) The way back ends at a record of the second form, which does not name the first record of
   *  the file before it. Past it each file is read whole: when it ends at the stamp the one after it names
   *  and has its seals, the stamp its own first record names holds too. Until then such a file had only its
   *  own word, and one written anew, every seal of it, was believed: a machine went on from a state it never
   *  was in. What a file with a given last stamp says of the one before it cannot change, so it is read for
   *  this once in a process, and not at all once an action has checked the whole log (BEFORE). */
  stamp(log: Chain, number: number): string {
    let last: Carry | null = null;
    for (const { d } of this.links(log)) {
      if (d.file === number) return d.from;
      last = d;
    }
    const name = real(this.path);
    if (last === null || !(number >= 1 && number < last.file)) throw new KeeperError(`keeper: ${name} does not go on from a file ${number}`);
    let stamp = last.from;
    for (let at = last.file; at > number; at--) {
      if (!BEFORE.has(stamp)) olderFile(name, at, stamp);
      stamp = BEFORE.get(stamp)!;
    }
    return stamp;
  }

  /** The older file with this number: olderFile, with the stamp it must end at. */
  olderFile(log: Chain, number: number): Chain { return olderFile(real(this.path), number, this.stamp(log, number)); }

  /** The finished requests whose id starts with prefix, and the carry record that names each. */
  startsWith(log: Chain, prefix: string): Named[] {
    const hits: Named[] = [];
    for (const { link, d } of this.links(log)) {
      if (!isOld(d)) {
        for (const row of d.ended) if (row.id.startsWith(prefix)) hits.push({ id: row.id, rule: row.rule, how: row.how, by: [link] });
        continue;
      }
      for (const [rule, by] of Object.entries(d.finished)) {
        for (const [how, ids] of Object.entries(by)) {
          for (let at = placeOf(ids, prefix); at < ids.length && ids[at].startsWith(prefix); at++) hits.push({ id: ids[at], rule, how: how as gate.Status, by: [link] });
        }
      }
    }
    return hits;
  }

  /** Whether a finished request was made of this slip. */
  took(log: Chain, id: string): boolean {
    for (const { d } of this.links(log)) if (isOld(d) ? d.slips[placeOf(d.slips, id)] === id : d.ended.some((row) => row.slip === id)) return true;
    return false;
  }

  /** The finished requests `who` asked with this key, each with the file it ended in, in the order they ended. */
  keyed(log: Chain, who: string, key: string): [string, number][] {
    const own = <T>(all: Record<string, T>, name: string): T | undefined => (Object.prototype.hasOwnProperty.call(all, name) ? all[name] : undefined);
    const out: [string, number][][] = [];
    for (const { d } of this.links(log)) {
      out.push(isOld(d) ? own(own(d.keys, who) ?? {}, key) ?? []
        : d.ended.filter((row) => row.who === who && row.key === key).map((row): [string, number] => [row.id, d.file]));
    }
    return out.reverse().flat();
  }

  /** The number of the file a finished request ended in; null when no record says it: one of the second
   *  form says it of a request with a key only (keyed). */
  where(log: Chain, id: string): number | null {
    for (const { d } of this.links(log)) if (!isOld(d) && d.ended.some((row) => row.id === id)) return d.file;
    return null;
  }

  /** The steps done of a machine, from the newest carry record back: the last one that record names, the
   *  file it was done in, how many it stands for. */
  private* machine(log: Chain, who: string, name: string): Generator<Machine> {
    for (const { d } of this.links(log)) {
      if (isOld(d)) {
        const by = Object.prototype.hasOwnProperty.call(d.machines, who) ? d.machines[who] : {};
        if (Object.prototype.hasOwnProperty.call(by, name)) yield by[name];
        continue;
      }
      const steps = d.ended.filter((row) => row.machine === name && row.who === who && row.how === 'done');
      if (steps.length) yield { last: steps[steps.length - 1].id, file: d.file, steps: steps.length };
    }
  }

  /** The last step done of a machine: its id and the number of the file it was done in, or null. */
  lastStep(log: Chain, who: string, name: string): { last: string; file: number } | null {
    for (const { last, file } of this.machine(log, who, name)) return { last, file };
    return null;
  }

  /** How many steps of a machine were done in the files before the newest. */
  steps(log: Chain, who: string, name: string): number {
    let count = 0;
    for (const { steps } of this.machine(log, who, name)) count += steps;
    return count;
  }
}

/** Whether the last lines of an open file, as keepers write them, say that it ends at this stamp. */
function endsAt(fd: number, stamp: string): boolean {
  const size = fstatSync(fd).size, tail = Buffer.alloc(Math.min(size, 200));
  if (readSync(fd, tail, 0, tail.length, size - tail.length) !== tail.length) return false;
  return /\n "head": "([0-9a-f]{64})"(,\n "limit": [0-9]+)?\n\}\n$/.exec(tail.toString('latin1'))?.[1] === stamp;
}

/** The carry record file `number` of a log starts with, when the file ends at this stamp: read from the
 *  start and the last lines of the file, without what lies between. A keeper gives every item its own
 *  line, one space further in for each level, so the first record ends at the first line that is two
 *  spaces and a brace. null for a file that is laid out in another way or is not the one asked for: the
 *  caller then reads all of it. */
function firstLink(file: string, number: number, stamp: string): Link | null {
  let fd: number;
  try { fd = openSync(file, 'r'); } catch { return null; }
  try {
    if (!endsAt(fd, stamp)) return null;
    let data = Buffer.alloc(0), end = -1;
    while (end < 0) {
      const more = Buffer.alloc(Math.max(2 ** 18, data.length));
      const got = readSync(fd, more, 0, more.length, data.length);
      if (got === 0) return null;
      data = Buffer.concat([data, more.subarray(0, got)]);
      end = data.indexOf('\n  }');
    }
    const name = NAMES.find((one) => data.subarray(0, 32).toString('latin1').startsWith(`{\n "${one}": [\n  {`));
    if (name === undefined) return null;
    const link = parse(new TextDecoder('utf-8', { fatal: true, ignoreBOM: true }).decode(data.subarray(data.indexOf('  {'), end + 4))) as Link;
    const d = carriedBy([link]);
    if (d === null || nameFor(d) !== name || !carryOk(d as unknown as Record<string, unknown>) || d.file !== number - 1 || unkept(link, LINK_DEPTH) !== null) return null;
    return link;
  } catch {
    return null;
  } finally {
    closeSync(fd);
  }
}

/** The carry record file `number` of the log starts with; the file must end at this stamp, and this
 *  record must have the stamp `first`. While a roll-over is under way the file may still stand at the name
 *  of the log: see olderFile. */
function carryOf(name: string, number: number, stamp: string, first: string): Link {
  const file = `${name}.${number}`, link = firstLink(file, number, stamp) ?? firstLink(name, number, stamp) ?? olderFile(name, number, stamp)[0];
  if (link.prev !== GENESIS || link.seal !== head(append([], link.entry))) throw new KeeperError(`keeper: ${file}: broken link at its first record: the carry record was changed`);
  if (link.seal !== first) throw new KeeperError(`keeper: ${file} does not start with the record the file after it names: it was changed, cut or replaced`);
  const d = carriedBy([link]);
  if (d !== null && isOld(d) && !finishedOk(d.finished)) throw new KeeperError(`keeper: ${file} does not hold a log`);
  return link;
}

/** An object of these names, each a name of its own ("__proto__" too, which a plain assignment would lose). */
function named<T>(pairs: [string, T][]): Record<string, T> {
  const out: Record<string, T> = {};
  for (const [name, value] of pairs) Object.defineProperty(out, name, { value, enumerable: true, writable: true, configurable: true });
  return out;
}

/** Whether a and b are names of one file. */
function sameFile(a: string, b: string): boolean {
  try {
    const x = statSync(a), y = statSync(b);
    return x.dev === y.dev && x.ino === y.ino;
  } catch {
    return false;
  }
}

/** Equal as the seals see it. */
function same(a: unknown, b: unknown): boolean {
  try {
    return hash(a) === hash(b);
  } catch {
    return false;
  }
}

/** Whether something stands at the name, a link that leads nowhere included. */
function there(file: string): boolean {
  try { lstatSync(file); return true; } catch { return false; }
}

/** Whether file holds an earlier length of this very log: what a roll-over that was killed leaves
 *  behind when a keeper that does not roll has written to the log since. */
function staleCopy(file: string, old: Chain): boolean {
  let links: Chain;
  try {
    links = readFile(file).log;
  } catch {
    return false;
  }
  return links.length > 0 && links.length <= old.length && same(links, old.slice(0, links.length));
}

/** Whether file holds these records: it ends at their last stamp. */
function holds(file: string, old: Chain): boolean {
  let fd: number | undefined;
  try {
    fd = openSync(file, 'r');
    return endsAt(fd, head(old)) || same(readFile(file).log, old);
  } catch {
    return false;
  } finally {
    if (fd !== undefined) closeSync(fd);
  }
}

/** The first half of a roll-over: give the file of the log a second name, `<log>.<number>`, and
 *  put that name on disk. Nothing is copied: the name is a hard link to the same file, whose
 *  content was synced when it was saved. The name is made under a name of this writer's own first
 *  and renamed into place, so `<log>.<number>` is this file or is not there. After this the log is
 *  still not rolled: no file names `<log>.<number>` as the file before it.
 *  (26 Dec 2026) What was linked is looked at before it gets the name: a writer whose lock was deleted, while
 *  another rolled the log over, put that one's new file in the place of the full one, which was gone. */
function keepOld(path: string, number: number, old: Chain): void {
  const target = `${path}.${number}`;
  const mine = own(`${path}.tmp.`);
  try {
    try {
      linkSync(path, mine);
      if (!holds(mine, old)) throw new KeeperError(`keeper: ${path} was written by another writer while this one was at work; nothing was written`);
      if (there(target) && !sameFile(target, path) && !staleCopy(target, old)) {
        throw new KeeperError(`keeper: cannot go on from ${path} in a new file: ${target} is in the way and is not an earlier length of this log; move it away`);
      }
      renameSync(mine, target);
    } finally {
      try { unlinkSync(mine); } catch { /* renamed. It is still there when the name already was this file: such a rename does nothing */ }
    }
    syncDir(dirname(path));
  } catch (e) {
    if (e instanceof KeeperError) throw e;
    throw new KeeperError(`keeper: cannot go on from ${path} in a new file: ${target} could not be put on disk (${(e as Error).message}); nothing was written`);
  }
}

/** Every file of the log, oldest first, each as load gives a log: the newest is the file at path,
 *  the others stand beside it as `<path>.1`, `<path>.2` and so on. Each file is checked against
 *  its own head, and each must end at the stamp the carry record after it names and be the file
 *  with the number that record names. A file that is missing is an error. What the records and
 *  the carry records say is not judged here: audit does that. */
export function parts(path: string): Chain[] {
  let log = readFile(path).log;
  path = real(path);
  const out = [log];
  let before = carriedBy(log);
  while (before !== null) {
    const number = before.file, older = `${path}.${number}`;
    if (!there(older)) throw new KeeperError(`keeper: ${older} is missing: the log goes on from it`);
    log = readFile(older).log;
    if (head(log) !== before.from) throw new KeeperError(`keeper: ${older} does not end at the stamp the file after it names: it was changed, cut or replaced`);
    const earlier = carriedBy(log);
    if ((earlier ? earlier.file : 0) !== number - 1) throw new KeeperError(`keeper: ${older} is not file ${number} of the log`);
    out.push(log);
    before = earlier;
  }
  return out.reverse();
}

/** The older file with this number: it must end at this stamp, which the file after it names, and have
 *  every seal (26 Dec 2026: only its last one was looked at, so a result changed in it was
 *  believed). While a roll-over is under way (inside the keeper's update, or after
 *  a kill half way through one) the file before the new one still stands at the name of the log,
 *  and `<log>.<number>` is not there yet or holds an earlier length: then the file at the name of
 *  the log is the one. For the toolbox and the kept machine. */
export function olderFile(real: string, number: number, stamp: string): Chain {
  const name = `${real}.${number}`;
  for (const file of [name, real]) {
    if (!there(file)) continue;
    let part: Chain;
    try {
      part = load(file, true);
    } catch (e) {
      if (e instanceof KeeperError && file === name) continue;
      throw e;
    }
    if (head(part) === stamp) {
      const earlier = carriedBy(part);
      if ((earlier ? earlier.file : 0) !== number - 1) throw new KeeperError(`keeper: ${file} is not file ${number} of the log`);
      const at = firstBroken(part);
      if (at >= 0) throw new KeeperError(`keeper: ${file}: broken link at record ${at}: the file was changed`);
      noteBefore(part);
      return part;
    }
  }
  if (!there(name)) throw new KeeperError(`keeper: ${name} is missing: the log goes on from it`);
  throw new KeeperError(`keeper: ${name} does not end at the stamp the file after it names: it was changed, cut or replaced`);
}

/** Text order as Python has it, by character and not by half of a pair: only so that the checkers
 *  name the same request first when a carry record is wrong in several. */
function byText(a: string, b: string): number {
  const x = Array.from(a), y = Array.from(b);
  for (let i = 0; i < x.length && i < y.length; i++) {
    const d = x[i].codePointAt(0)! - y[i].codePointAt(0)!;
    if (d !== 0) return d;
  }
  return x.length - y.length;
}

/** What is wrong with the carry record `log` starts with, given the file before it, or ''.
 *  The carry record is not believed: it is computed again from the file before and compared. */
function carryFault(rules: Rules, before: Chain, log: Chain): string {
  const g = carriedBy(log)!, want = carry(rules, before, isOld(g))[0].entry as { detail: Carry }, got = log[0].entry;
  if (same(want, got)) return '';
  const w = want.detail;
  type Row = [string, string, string];
  const ended = (d: Carry): Map<string, Row> => {
    if (!isOld(d)) return new Map(d.ended.map((row) => [JSON.stringify([row.rule, row.how, row.id]), [row.rule, row.how, row.id]]));
    const out = new Map<string, Row>();
    for (const [rule, by] of Object.entries(d.finished)) {
      for (const [how, ids] of Object.entries(by)) for (const id of ids) out.set(JSON.stringify([rule, how, id]), [rule, how, id]);
    }
    return out;
  };
  const we = ended(w), ge = ended(g);
  const less = (from: Map<string, Row>, other: Map<string, Row>): Row[] =>
    [...from].filter(([key]) => !other.has(key)).map(([, row]) => row).sort((a, b) => byText(a[0], b[0]) || byText(a[1], b[1]) || byText(a[2], b[2]));
  const extra = less(ge, we), missing = less(we, ge);
  if (extra.length) return `the carry record claims a finished request the file before it does not show (${extra[0][2].slice(0, 12)} as ${extra[0][1]})`;
  if (missing.length) return `the carry record leaves out a finished request of the file before it (${missing[0][2].slice(0, 12)}, ${missing[0][1]})`;
  const wo = new Map(w.open.map((row) => [row.id, row])), go = new Map(g.open.map((row) => [row.id, row]));
  for (const [id, row] of wo) {
    if (!go.has(id)) return `the carry record drops an open request of the file before it (${id.slice(0, 12)})`;
    if (!same(row, go.get(id))) return `the carry record alters an open request of the file before it (${id.slice(0, 12)})`;
  }
  for (const id of go.keys()) {
    if (!wo.has(id)) return `the carry record holds an open request the file before it does not (${id.slice(0, 12)})`;
  }
  if (w.open.map((row) => row.id).join() !== g.open.map((row) => row.id).join()) return 'the carry record does not hold the open requests in their order';
  if (isOld(w) && isOld(g) && !same(w.slips, g.slips)) return 'the carry record does not hold the slips the file before it took';
  if (!same(w.records, g.records)) return 'the carry record does not count the records before it rightly';
  if (!isOld(w) || !isOld(g)) {
    if ((w as NewCarry).first !== (g as NewCarry).first) return 'the carry record does not name the first record of the file before it';
    const rows = (w as NewCarry).ended, theirs = (g as NewCarry).ended, by = new Map(theirs.map((row) => [row.id, row]));
    const other = rows.find((row) => !same(row, by.get(row.id)));
    if (other !== undefined) return `the carry record alters a finished request of the file before it (${other.id.slice(0, 12)})`;
    if (!same(rows, theirs)) return 'the carry record does not hold the finished requests in their order';
    return 'the carry record is not the one the file before it gives';
  }
  if (!same(w.keys, g.keys)) {
    // each request named under a key, with the file it is said to have ended in (the smallest, when it is named twice)
    const keyed = (d: OldCarry): Map<string, number> => {
      const out = new Map<string, number>();
      for (const by of Object.values(d.keys)) {
        for (const pairs of Object.values(by)) for (const [id, number] of pairs) out.set(id, Math.min(out.get(id) ?? number, number));
      }
      return out;
    };
    const wk = keyed(w), gk = keyed(g);
    const first = (from: Map<string, number>, other: Map<string, number>): string | undefined => [...from.keys()].filter((id) => !other.has(id)).sort(byText)[0];
    const added = first(gk, wk), left = first(wk, gk);
    if (added !== undefined) return `the carry record names under a key a request the files before it do not show (${added.slice(0, 12)})`;
    if (left !== undefined) return `the carry record leaves out a request asked with a key (${left.slice(0, 12)})`;
    for (const id of [...wk.keys()].sort(byText)) {
      if (gk.get(id) !== wk.get(id)) return `the carry record names another file than the one a request ended in (${id.slice(0, 12)}: ${gk.get(id)} for ${wk.get(id)})`;
    }
    return 'the carry record does not hold the keys of the files before it';
  }
  if (!same(w.machines, g.machines)) {
    type At = [string, string, Machine];
    const moved = (d: OldCarry): At[] =>
      Object.entries(d.machines).flatMap(([who, by]) => Object.entries(by).map(([name, m]): At => [who, name, m])).sort((a, b) => byText(a[0], b[0]) || byText(a[1], b[1]));
    const wm = moved(w), gm = moved(g);
    const find = (all: At[], at: At): Machine | undefined => all.find((x) => x[0] === at[0] && x[1] === at[1])?.[2];
    for (const at of wm) {
      const want = at[2], got = find(gm, at);
      if (got === undefined) return `the carry record leaves out a machine of the files before it (last step ${want.last.slice(0, 12)})`;
      if (got.last !== want.last) return `the carry record names a last step of a machine that is not its last (${got.last.slice(0, 12)} for ${want.last.slice(0, 12)})`;
      if (got.file !== want.file) return `the carry record names another file than the one the last step of a machine is in (${want.last.slice(0, 12)}: ${got.file} for ${want.file})`;
      if (got.steps !== want.steps) return `the carry record does not count the steps of a machine rightly (${want.last.slice(0, 12)}: ${got.steps} for ${want.steps})`;
    }
    for (const at of gm) {
      if (find(wm, at) === undefined) return `the carry record holds a machine the files before it do not (last step ${at[2].last.slice(0, 12)})`;
    }
  }
  return 'the carry record is not the one the file before it gives';
}

const stateOf = (file: string): string => {
  try {
    return readFileSync(file, 'latin1').split(')').pop()!.trim().split(' ')[0];
  } catch {
    return '';
  }
};

/** The state letter `ps` gives a process, for a system without /proc (a Mac): "Z" for a zombie, ""
 *  when it cannot be asked. */
const psState = (pid: number): string =>
  (spawnSync('/bin/ps', ['-o', 'stat=', '-p', String(pid)], { encoding: 'utf8', timeout: 5000 }).stdout ?? '').trim().slice(0, 1);

/** A process that has ended but whose parent has not collected it yet: it answers a signal, but runs
 *  nothing and holds nothing. Until 29 Nov 2026 its lock counted as held by a live writer, and every
 *  other writer waited for ever. Read from /proc on Linux; on a system without it `ps` is asked,
 *  unless ask is false (24 Dec 2026: there it was never known, so on a Mac the others still waited
 *  for ever).
 *  (6 Dec 2026: only the state of the first thread was read. A live process whose first thread has
 *  ended shows Z there while its other threads run, so a live writer's lock was cleared. Now a
 *  process is a zombie only when none of its threads is alive.) */
function zombie(pid: number, ask: boolean): boolean {
  let threads: string[] = [];
  try {
    threads = readdirSync(`/proc/${pid}/task`);
  } catch { /* no /proc here, or the process is gone */ }
  const states = threads.map((t) => stateOf(`/proc/${pid}/task/${t}/stat`)).filter((s) => s);
  if (states.length) return states.every((s) => s === 'Z' || s === 'X');
  let state = stateOf(`/proc/${pid}/stat`);
  if (!state && ask && !existsSync('/proc/self/stat')) state = psState(pid);
  return state === 'Z';
}

export interface LockOwner { pid: number; host: string; at: string | null; alive: boolean | null }
/** What an owner file says, beyond what lockOwner shows: the pid namespace, when the holder was started, and its token. */
interface Seen { pid: number; host: string; at: string | null; ns: string; start: string; token: string | null }

/** When the process with this pid was started, in the system's own count (field 22 of
 *  /proc/<pid>/stat, clock ticks since the machine started: no change of the clock moves it), or ''
 *  where the system does not say it. Two processes that had one pid, one after the other, differ in
 *  it. /proc is asked only when it shows this process under its own pid: a /proc of another pid
 *  namespace shows somebody else at that number. */
function startedAt(pid: number): string {
  try {
    if (readlinkSync('/proc/self') !== String(process.pid)) return '';
    return readFileSync(`/proc/${pid}/stat`, 'latin1').split(')').pop()!.trim().split(/\s+/)[19] ?? '';
  } catch {
    return '';
  }
}

/** Who holds the lock of the log at path, or null when there is no lock or it does not say.
 *  alive is true or false for a process on this machine, null for a lock taken on another machine,
 *  or in another pid namespace (another container), where this one cannot look. */
export function lockOwner(path: string): LockOwner | null {
  const o = ownerOf(real(path) + '.lock');
  return o && { pid: o.pid, host: o.host, at: o.at, alive: o.alive };
}

function pidAlive(pid: number, ask = true): boolean {
  try {
    process.kill(pid, 0);
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'ESRCH') return false; // otherwise it exists; we may not signal it
  }
  return !zombie(pid, ask);
}

function seenOf(file: string): Seen | null {
  let o: { pid?: unknown; host?: unknown; at?: unknown; ns?: unknown; start?: unknown; token?: unknown };
  try {
    o = JSON.parse(readFileSync(file, 'utf8'));
  } catch {
    return null;
  }
  if (!o || typeof o.pid !== 'number' || !Number.isInteger(o.pid) || o.pid <= 0 || typeof o.host !== 'string') return null;
  return { pid: o.pid, host: o.host, at: typeof o.at === 'string' ? o.at : null, ns: typeof o.ns === 'string' ? o.ns : '', start: typeof o.start === 'string' ? o.start : '', token: typeof o.token === 'string' ? o.token : null };
}

/** seenOf, and whether that process is alive: true or false when it is on this host and in this pid
 *  namespace, null when it is somewhere this process cannot look. An owner record with no namespace
 *  (written by a keeper older than 6 Dec 2026, or on a system that has none) is judged by host name
 *  and pid, as before. ask: see zombie.
 *  (24 Dec 2026) A pid is used again: a container that is started again has the same host name, the
 *  same process 1 and mostly the same namespace number, and after a reboot any program can have the
 *  pid. The dead holder then counted as alive for as long as the other one ran. So the process must
 *  also have been started when the record says, where both can be read. */
function ownerOf(file: string, ask = true): (Seen & { alive: boolean | null }) | null {
  const seen = seenOf(file);
  if (!seen) return null;
  const mine = ns();
  const here = seen.host === hostname() && (!seen.ns || !mine || seen.ns === mine);
  let alive = here ? pidAlive(seen.pid, ask) : null;
  if (alive && seen.start && !['', seen.start].includes(startedAt(seen.pid))) alive = false;
  return { ...seen, alive };
}

const tokenOf = (file: string): string | null => seenOf(file)?.token ?? null;

/** Create file holding who takes it ({pid, host, at, ns, start, token}), only if it is not there; the token
 *  when this call made it, else null. The owner is written to a file of this writer's own and linked
 *  into place, so the file appears with its owner in it or not at all (the same words the Python and
 *  Go keepers write and read). Until 29 Nov 2026 the lock was made empty and the owner written
 *  after: a writer killed in between left a lock that said nobody. A writer killed between the link
 *  and the unlink leaves `<file>.<pid>.<hex>.<tag>`.
 *  (6 Dec 2026: the owner was {pid, host, at}. Two containers that share a folder, with the same
 *  host name, each took the other's live lock for a dead one, because the pid was not running where
 *  they looked; and nothing told a writer that the lock at the name was no longer its own. Now the
 *  record also holds the pid namespace, ns, and a random token of this holder.
 *  24 Dec 2026: and start, when this process was started: see startedAt.) */
function take(file: string): string | null {
  const mine = own(file + '.'), token = randomBytes(16).toString('hex');
  try {
    const fd = openSync(mine, 'wx', 0o600);
    try {
      writeAll(fd, JSON.stringify({ pid: process.pid, host: hostname(), at: new Date().toISOString().slice(0, 19) + 'Z', ns: ns(), start: startedAt(process.pid), token }));
    } finally {
      closeSync(fd);
    }
    linkSync(mine, file); // fails when file is there; never replaces it
    return token;
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'EEXIST') return null;
    throw e;
  } finally {
    try { unlinkSync(mine); } catch { /* not made */ }
  }
}

/** Remove a lock, a clearer's file or a marker, only when it is still this holder's own. */
function release(file: string, token: string | null): void {
  try {
    if (token && tokenOf(file) === token) unlinkSync(file);
  } catch { /* gone already */ }
}

/** Remove file, only if it is still the one that was judged. It is renamed to a name of this
 *  process's own first, which one process at most can do, and looked at again there; another one
 *  found in its place is put back. True when the judged file was removed.
 *  (6 Dec 2026: a dead clearer's file, and the dead lock itself, were removed by name after they
 *  were read. Two clearers could both read the dead clearer's file, and the second then removed the
 *  file the first had just made in its place: both went on, and the second removed the lock of a
 *  writer that had started after the first had cleared the dead one.) */
function steal(file: string, judged: Seen): boolean {
  const mine = own(file + '.');
  try {
    renameSync(file, mine);
  } catch {
    return false;
  }
  const got = seenOf(mine);
  const same = !!got && got.pid === judged.pid && got.host === judged.host && got.at === judged.at && got.ns === judged.ns && got.token === judged.token;
  if (!same) {
    try { linkSync(mine, file); } catch { /* another one stands there by now */ }
  }
  try { unlinkSync(mine); } catch { /* gone already */ }
  return same;
}

const runningFile = (path: string, id: string): string => `${path}.running.${id.slice(0, 16)}`;

/** Whether the request is being carried out right now by a live process: true when a process on this
 *  machine that is still running started it, false when none is (it died, or nothing runs it), null
 *  when it was started on another machine. Added 29 Nov 2026: until then a call another live program
 *  was running looked exactly like one left by a dead program. */
export function running(path: string, id: string): boolean | null {
  const marker = runningFile(real(path), id);
  const owner = ownerOf(marker);
  if (!owner) return false;
  if (owner.alive === false) {
    try { unlinkSync(marker); } catch { /* gone already */ }
    return false;
  }
  return owner.alive;
}

/** Remove what killed writers left of their own files (`<log>.lock.<pid>.<hex>.<tag>`, and the same
 *  under .lock.clearing, .running.<id>, .tmp and .new), when the tag says they were made on this
 *  host and pid namespace and that process is gone. A live writer's own file, and a file made
 *  somewhere else, is left alone. (6 Dec 2026: see own. A file named in the old way, without the
 *  tag, says nothing of where it was made and is left alone too; it is never read and can be
 *  deleted by hand. Files left by a killed init, `<log>.new.*`, were not swept.) */
function sweep(path: string): void {
  const dir = dirname(path), base = basename(path);
  let names: string[];
  try {
    names = readdirSync(dir);
  } catch {
    return;
  }
  const mine = tag();
  for (const name of names) {
    for (const prefix of [base + '.lock.', base + '.lock.clearing.', base + '.running.', base + '.tmp.', base + '.new.']) {
      if (!name.startsWith(prefix)) continue;
      let rest = name.slice(prefix.length).split('.');
      if (prefix.endsWith('.running.')) {
        if (rest.length === 1 && rest[0].length === 16) { // a marker itself, left by a process that died after its outcome
          if (ownerOf(join(dir, name))?.alive === false) { try { unlinkSync(join(dir, name)); } catch { /* gone already */ } }
          continue;
        }
        rest = rest.slice(1); // <log>.running.<id>.<pid>.<hex>.<tag>: a marker's own file
      }
      if (rest.length === 3 && /^[0-9]+$/.test(rest[0]) && rest[1].length === 8 && rest[2] === mine && !pidAlive(Number(rest[0]))) {
        try { unlinkSync(join(dir, name)); } catch { /* gone already */ }
      }
    }
  }
}

/** Remove the lock of the log at path, only when it says it was taken by a process on this machine
 *  that is no longer running. True when a lock was removed. Any other lock is left alone: one that
 *  does not say who took it, one taken on another machine or in another pid namespace, one whose
 *  process is running. */
export function clearDeadLock(path: string): boolean {
  path = real(path);
  const lock = path + '.lock', clearing = path + '.lock.clearing';
  sweep(path);
  let token: string | null;
  try {
    token = take(clearing); // one clearer at a time
    if (!token) { // a clearer that was killed left its file: remove exactly that file and take its place
      const mate = ownerOf(clearing);
      if (!mate || mate.alive !== false || !steal(clearing, mate)) return false;
      token = take(clearing);
      if (!token) return false;
    }
  } catch {
    return false;
  }
  try {
    const owner = ownerOf(lock);
    if (!owner || owner.alive !== false) return false;
    return steal(lock, owner);
  } catch {
    return false;
  } finally {
    release(clearing, token); // (6 Dec 2026: removed whatever clearer's file was there)
  }
}

const pause = (ms: number): void => { Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms); };

/** Take the lock of the log at path, waiting up to waitMs. Returns this holder's token. */
function lockOf(path: string, lock: string, waitMs: number): string {
  const deadline = Date.now() + waitMs;
  for (;;) {
    let token: string | null;
    try {
      token = take(lock);
    } catch (e) {
      // Only a lock that exists is worth waiting for. A missing folder, or one that may not be
      // written, will not get better by waiting.
      throw new KeeperError(`keeper: cannot take the lock for ${path}: ${(e as Error).message}`);
    }
    if (token) return token;
    const late = Date.now() >= deadline;
    const owner = ownerOf(lock, late); // starting `ps` at every try would slow a busy log: once, at the end
    if (owner && owner.alive === false) throw locked(`keeper: ${path} is locked by another writer, process ${owner.pid} on this machine, which is no longer running; call clearDeadLock or delete ${lock}`);
    if (late) throw locked(`keeper: ${path} is locked by another writer; if none is running, delete ${lock}`);
    pause(50);
  }
}

/** Load, change, save, with one writer at a time. Nothing is saved when change throws.
 *
 *  (7 Dec 2026) A log may be in several files. A caller that gives the rules says it knows that:
 *  change may then be handed the newest file alone, which starts with a carry record, and when
 *  that file has reached its limit, a new file that holds the carry record alone. The log rolls
 *  over only when change adds a record to it. Without the rules a log in several files is refused,
 *  and a log in one file is never rolled over, however long it is. */
export function update(path: string, change: (log: Chain) => Chain, waitMs = 5000, rules?: Rules): Chain {
  path = real(path);
  const lock = path + '.lock';
  const token = lockOf(path, lock, waitMs);
  try {
    const { log: old, limit } = readFile(path);
    if (rules === undefined && gate.carried(old) !== null) {
      throw new KeeperError(`keeper: ${path} goes on from an older file (it starts with a carry record), and update without the rules reads a log that is whole in one file`);
    }
    const full = limit !== null ? limit : DEFAULT_LIMIT;
    let log: Chain;
    if (rules !== undefined && full && old.length >= full) {
      // The file is full. The change is tried on the file that would go on from it. Only when it
      // adds a record is anything rolled: first the old file gets its name and that name is put
      // on disk, then the new file takes the name of the log in one rename.
      const fresh = carry(rules, old, forTests.second(old));
      log = wrap(() => change(fresh));
      if (!Array.isArray(log) || log.length < 1 || !(log[0] === fresh[0] || same(log[0], fresh[0]))) {
        throw new KeeperError('keeper: a change may only add records to a log that goes on in a new file');
      }
      if (log.length > 1) {
        keepLinks(log);
        stillLocked(path, lock, token);
        keepOld(path, carriedBy(fresh)!.file, old);
        write(path, log, lock, token, limit);
        return log;
      }
      log = old; // nothing was added: nothing rolls, and the file is saved as every update saves it
    } else {
      log = wrap(() => change(old));
      keepLinks(log.slice(old.length)); // what this change adds; what was there was checked by load
    }
    write(path, log, lock, token, limit);
    return log;
  } finally {
    release(lock, token); // (6 Dec 2026: the release removed whatever lock file was there, also another writer's)
  }
}

/** Say after how many records a file of this log is full (at least 2; 0: never; null: the keeper's
 *  default). The limit is kept in the file of the log, beside its head, and every save of this
 *  keeper keeps it. It decides when a writer rolls over, and nothing else: a checker does not
 *  read it. */
export function setLimit(path: string, limit: number | null, waitMs = 5000): void {
  if (limit !== null && !limitOk(limit)) throw new KeeperError(BAD_LIMIT);
  path = real(path);
  const lock = path + '.lock';
  const token = lockOf(path, lock, waitMs);
  try {
    write(path, readFile(path).log, lock, token, limit);
  } finally {
    release(lock, token);
  }
}

/** The time for the next record: the clock in UTC, never earlier than the last record. */
export function now(log: Chain, at?: string): string {
  const t = at ?? new Date().toISOString().slice(0, 19) + 'Z';
  const last = log.length ? (log[log.length - 1].entry as { when: string }).when : '';
  return t > last ? t : last;
}

// ---- reading ----
/** The file at path: the whole log, or the newest file of a log in several. */
const newest = (path: string): Chain => readFile(path).log;

/** How many records the log holds up to the end of this file, in all its files. */
export function count(log: Chain): number {
  const before = carriedBy(log);
  return (before ? before.records : 0) + log.length;
}

/** Every request of the log, oldest first. For a log in several files every file is read. */
export function requests(path: string, rules: Rules): RequestInfo[] {
  const files = parts(path), newestOne = files[files.length - 1], today = now(newestOne);
  if (files.length === 1) return wrap(() => gate.requests(rules, files[0], 0, today));
  const rows = new Map<string, RequestInfo>();
  for (const log of files) {
    // a request carried on is told again by each file, as it stood at that file's end
    for (const q of wrap(() => gate.requests(rules, log, 0, log === newestOne ? today : null))) rows.set(q.id, q);
  }
  return [...rows.values()];
}

/** The requests that still need something: an approval, to be run, or a person to resolve them.
 *  For a log in several files only the newest is read: every open request is in it.
 *  It tells where they stand now (or at `at`): one whose approval has run out waits again (27 Dec 2026). */
export function pending(path: string, rules: Rules, at?: string): RequestInfo[] {
  const log = newest(path);
  return wrap(() => gate.requests(rules, log, 0, now(log, at))).filter((q) => OPEN.includes(q.status));
}

/** A request that finished in an older file of the log, as a carry record tells it: its id, its rule and
 *  how it ended, with that record as a log of its own (`by`), and nothing else. */
type Ended = Omit<RequestInfo, 'who' | 'what' | 'when'> & { who: null; what: null; when: null; by: Chain };

/** The log whose gate is asked for a change of this request: `log`, the newest file, when that holds it;
 *  for one that finished in an older file, the carry record that names it, as a log of its own. The gate
 *  refuses every change of a finished request, and there it knows it and says why in the words it has for
 *  it in a log that is whole in one file. */
function judges(log: Chain, id: string, past: Past): Chain {
  if (log.some((link) => link.seal === id) || carriedBy(log)?.open.some((row) => row.id === id)) return log;
  return past.startsWith(log, id)[0]?.by ?? log;
}

/** The one request of the log whose id starts with prefix; `log` is its newest file. A request that
 *  finished in an older file is found in a carry record (`past`) by its id, its rule and how it ended,
 *  and is given with those and nothing else (who, what, when and data are null): enough to refuse it by
 *  name. Without `past` only this file is looked in. */
function findIn(rules: Rules, log: Chain, prefix: string, past: Past | null = null, at?: string): RequestInfo | Ended {
  const known = typeof prefix === 'string' && prefix.length >= 6;
  const hits: (RequestInfo | Ended)[] = wrap(() => gate.requests(rules, log, 0, now(log, at))).filter((q) => known && q.id.startsWith(prefix));
  if (known && past !== null && !(hits.length && prefix.length === 64)) { // a whole id is one request's
    for (const { id, rule, how, by } of past.startsWith(log, prefix)) {
      hits.push({ id, who: null, what: null, rule, when: null, data: null, status: how, approvals: [], checked: null, by });
    }
  }
  if (hits.length !== 1) throw new KeeperError(`keeper: ${hits.length ? 'more than one' : 'no'} request starts with ${JSON.stringify(prefix)} (give at least 6 characters)`);
  return hits[0];
}

/** findIn after a change that was written: a request the gate has just written a record for is
 *  open or finished in this very file, never one the carry record tells by its id alone. */
const found = (rules: Rules, log: Chain, prefix: string, at?: string): RequestInfo => findIn(rules, log, prefix, null, at) as RequestInfo;

/** The one request whose id starts with prefix (at least 6 characters). For a request that
 *  finished in an older file of the log, that file is found and read. */
export function find(path: string, rules: Rules, prefix: string, at?: string): RequestInfo {
  const log = readFile(path).log;
  path = real(path);
  const q = findIn(rules, log, prefix, new Past(path), at);
  if (q.who !== null) return q;
  // A carry record of the third form names what ended in the very file before it; one of the second,
  // what ended there or in any file before that. Each file must be the one the file after it names
  // (26 Dec 2026: a file cut before the end of a request told that it was still waiting).
  const named = carriedBy(q.by)!;
  let stamp = named.from;
  for (let number = named.file; number > (isOld(named) ? 0 : named.file - 1); number--) {
    const part = olderFile(path, number, stamp);
    for (const row of wrap(() => gate.requests(rules, part))) if (row.id === q.id) return row;
    stamp = carriedBy(part)?.from ?? '';
  }
  throw new KeeperError(`keeper: the older files of ${path} do not hold the request ${q.id.slice(0, 12)} its carry record names`);
}

/** The head, every link, every rule and every signature, checked again.
 *  For a log in several files: every file, oldest first, each as a log of its own; that each ends
 *  at the stamp the next one names; and that each carry record is exactly the one the file before
 *  it gives, computed again here. `at` is then the position in the file the reason names. */
export function audit(path: string, rules: Rules): gate.Audit {
  if (allCheckOut(real(path), rules, true) !== null) return { ok: true, at: -1, reason: '' };
  return audited(path, rules)[0];
}

/** The older files that checked out while this process ran, for its next action: see allCheckOut. */
const CHECKED = new Map<string, Kept>();
/** The seal of the carry record a file starts with (null for the first file), whether that is of the
 *  second form, and the seals of the carry records the file gives, by whether they are of the second. */
interface Kept { starts: string | null; old: boolean; gives: Map<boolean, string> }

/** An older file in the hand of allCheckOut: read this time, or known by its bytes (`kept`). The gate has
 *  judged every record of the file by the time `kept` holds a carry record it gives. */
class Checked {
  readonly kept: Kept;
  private log: Chain | null = null;
  private known = false;
  private readonly given = new Map<boolean, Link>();

  constructor(private readonly rules: Rules, private readonly file: string, private readonly data: Buffer, before: Checked | null, kept: Kept | undefined) {
    if (kept === undefined) {
      const log = this.read(before), carry = carriedBy(log);
      kept = { starts: carrySeal(log), old: carry !== null && isOld(carry), gives: new Map() };
    }
    this.kept = kept;
  }

  private read(before: Checked | null): Chain {
    this.log = linksOf(this.file, this.data, before && ((old) => before.gives(old))).log;
    this.known = before !== null && [...before.given.values()].includes(this.log[0]);
    return this.log;
  }

  /** The carry record the next file must start with, worked out; null when this file was not read. */
  gives(old: boolean): Link | null {
    if (!this.given.has(old) && this.log !== null) {
      const link = append([], handedOn(this.rules, this.log, this.known, old))[0];
      this.given.set(old, link);
      this.kept.gives.set(old, link.seal);
      noteBefore(this.log);
    }
    return this.given.get(old) ?? null;
  }

  seal(old: boolean): string {
    if (!this.kept.gives.has(old)) {
      if (this.log === null) this.read(null); // known, but the file after it was of the other form when it was checked
      this.gives(old);
    }
    return this.kept.gives.get(old)!;
  }
}

/** Rules as a text that tells them from any others. Throws for what is not plain data. (The hash of
 *  level 0 will not do: it reads half a character as U+FFFD and 2n as 2, and the gate does not, so two
 *  tables of rules that judge a log differently had one hash.) */
function exactly(value: unknown): string {
  if (typeof value === 'string') return JSON.stringify(value);
  if (typeof value === 'number') return Object.is(value, -0) ? '-0' : String(value);
  if (value === null || value === undefined || typeof value === 'boolean') return String(value);
  const kind = [Object.prototype, null, Array.prototype].indexOf(typeof value === 'object' ? Object.getPrototypeOf(value) : undefined);
  if (kind < 0 || Array.isArray(value) !== (kind === 2)) throw new TypeError('rules that are not plain data');
  const own = Object.getOwnPropertyDescriptors(value) as Record<string, PropertyDescriptor>;
  const parts = Reflect.ownKeys(own).map((name) => {
    const field = own[name as string];
    if (typeof name === 'symbol' || !('value' in field) || !(field.enumerable || (kind === 2 && name === 'length'))) throw new TypeError('rules that are not plain data');
    return `${JSON.stringify(name)}:${exactly(field.value)}`;
  });
  return `${kind}{${parts.join()}}`;
}

/** For a log in several files that checks out, every file of it: the seal of the carry record the
 *  newest starts with. null for every other log; `audited` then says what is wrong, if anything is.
 *
 *  From the oldest file on, with a file and the one before it in hand. A file checks out when the gate
 *  accepts it from its own carry record; the log does when each file starts with the carry record the
 *  file before it gives, by its seal: that covers its number, its last stamp and all it hands on.
 *
 *  Each carry record is worked out here, from the file before, and sealed once. The file that follows
 *  must start with that very record: it is compared with it (`linksOf`), and what is read after that is
 *  the one worked out, not the one in the file.
 *
 *  What a file gives depends on the rules and on its bytes alone, and on the form the next file has.
 *  CHECKED holds, by the first two, the seal of the carry record each file that checked out starts with
 *  (null for the first file) and, by the form, the seal of the one it gives. So a file is read every
 *  time, and checked again only when one of the two is another.
 *  anew: every file is checked again, for audit, which believes nothing. Rules that are not plain data
 *  are not remembered. (25 Dec 2026: every action checked every file again, 27 seconds on a log of
 *  20 000 calls.) */
function allCheckOut(name: string, rules: Rules, anew = false): string | null {
  if (!there(`${name}.1`)) return null;
  try {
    const law = createHash('sha256').update(exactly(rules)).digest('hex'), log = readFile(name).log;
    gate.requests(rules, log);
    const newest = carriedBy(log);
    if (newest === null) return null;
    let before: Checked | null = null; // the file before
    for (let number = 1; number <= newest.file; number++) {
      const file = `${name}.${number}`, data = bytesOf(file);
      const key = `${law} ${createHash('sha256').update(data).digest('hex')}`;
      const part: Checked = new Checked(rules, file, data, before, anew ? undefined : CHECKED.get(key));
      if (part.kept.starts !== (before === null ? null : before.seal(part.kept.old))) return null;
      if (CHECKED.size >= 2 ** 16) CHECKED.clear();
      CHECKED.set(key, part.kept);
      before = part;
    }
    return log[0].seal === before!.seal(isOld(newest)) ? log[0].seal : null;
  } catch {
    return null;
  }
}

/** What audit says, and the newest file it read (null when the files could not be read). */
function audited(path: string, rules: Rules): [gate.Audit, Chain | null] {
  try {
    const files = parts(path), newest = files[files.length - 1];
    if (files.length === 1) return [gate.audit(rules, newest), newest];
    const name = real(path);
    for (let number = 1; number <= files.length; number++) {
      const log = files[number - 1];
      let verdict = gate.audit(rules, log);
      if (verdict.ok && number > 1) {
        let fault: string;
        try {
          fault = carryFault(rules, files[number - 2], log);
        } catch (e) {
          fault = (e as Error).message;
        }
        if (fault) verdict = { ok: false, at: 0, reason: fault };
      }
      if (!verdict.ok) return [{ ok: false, at: verdict.at, reason: `${verdict.reason} (in ${number === files.length ? name : `${name}.${number}`})` }, newest];
    }
    return [{ ok: true, at: -1, reason: '' }, newest];
  } catch (e) {
    return [{ ok: false, at: 0, reason: (e as Error).message }, null];
  }
}

/** The seal of the carry record this file starts with; null for a log that is whole in one file. */
const carrySeal = (log: Chain): string | null => (gate.carried(log) === null ? null : log[0].seal);

/** Before anything is run: the whole log checked, as audit does. (25 Dec 2026, the owner's
 *  decision. Until then act believed the carry record, so whoever could write the file could put a
 *  request there that nobody asked for, as allowed, and act ran it.)
 *
 *  It reads every file, so it is called before the lock is taken: other writers wait for a start,
 *  not for the reading. What it gives is called inside the change, with the log as it is under the
 *  lock. The gate judges every record of that file there, so all that is left is that its carry
 *  record is still the one checked. When another writer has rolled the log over since, the whole
 *  log is checked again, under the lock. A log in one file has no carry record and costs nothing.
 *  An older file this process has checked before is read and compared, not checked again. */
function wholeLog(path: string, rules: Rules): (log: Chain) => void {
  const check = (): string | null => {
    const seal = allCheckOut(path, rules);
    if (seal !== null) return seal;
    const [verdict, newest] = audited(path, rules);
    if (!verdict.ok) throw new KeeperError(`keeper: the log does not check out, and nothing was run: ${verdict.reason.replace(/^keeper: /, '')}`);
    return carrySeal(newest!);
  };
  const checked = there(`${path}.1`) ? check() : null;
  return (log) => {
    const before = carriedBy(log);
    if (before === null || carrySeal(log) === checked) return;
    // When this start rolls the log over, the new file was just made from the full one, which is
    // still at the name of the log: that is the one to look at.
    const full = readFile(path).log;
    const seal = carrySeal(head(full) === before.from ? full : log);
    if (seal !== null && seal !== checked && seal !== check()) throw new KeeperError('keeper: the log was changed while it was checked, and nothing was run');
  };
}

/** The asker's signature of a request about to be added to this log, or undefined without a key.
 *  It is made for this place: the head of the log as it is now, inside the lock.
 *  rules: the rules the request is asked under; where its rule is stamped, the stamp is signed too. */
export function signRequest(log: Chain, who: string, what: string, rule: string, when: string, data: unknown, secret?: string | null, rules?: Rules): string | undefined {
  if (secret === undefined || secret === null) return undefined;
  try {
    return sign(gate.requestMessage(head(log), who, what, rule, when, data ?? null, rules === undefined ? null : gate.stampFor(rules, rule)), secret);
  } catch {
    throw new KeeperError('keeper: that is not a signing key');
  }
}

/** Record a request and return its id. With a secret key the request is signed by its asker,
 *  which a rule that lists askers demands. */
export const request = (path: string, rules: Rules, who: string, what: string, rule: string, data: unknown = null, at?: string, secret?: string | null): string => {
  data = plain(data ?? null);
  return head(update(path, (log) => {
    const when = now(log, at);
    return gate.request(rules, log, who, what, rule, when, data, signRequest(log, who, what, rule, when, data, secret, rules));
  }, undefined, rules));
};

/** Approve or deny. With a secret key the answer is signed.
 *  until: the last time at which an approval is good, as 2026-11-22T10:00:00Z; without it, it has no end. */
export function answer(path: string, rules: Rules, kind: 'approve' | 'deny', prefix: string, who: string, secret?: string, at?: string, until?: string): RequestInfo {
  if (until !== undefined && (kind === 'deny' || !isWhen(until))) throw new KeeperError('keeper: only an approval has an end, and it is a time such as 2026-11-22T10:00:00Z');
  const past = new Past(path);
  let id = '';
  const log = update(path, (log) => {
    const q = findIn(rules, log, prefix, past, at), when = now(log, at);
    if (until !== undefined && until < when) throw new KeeperError(`keeper: that approval would have ended already: it is ${when}`);
    id = q.id;
    let sig: string | undefined;
    if (secret !== undefined) {
      try {
        sig = sign(gate.approvalMessage(kind === 'approve' ? 'approval' : 'denial', q.id, who, when, until ?? null), secret);
      } catch {
        throw new KeeperError('keeper: that is not a signing key');
      }
    }
    return kind === 'approve' ? gate.approve(rules, judges(log, q.id, past), who, q.id, when, sig, until) : gate.deny(rules, judges(log, q.id, past), who, q.id, when, sig);
  }, undefined, rules);
  return found(rules, log, id, at);
}

/** Run a request's check and record what was seen: run gets the request and returns [passed, evidence].
 *  With a secret key the record is signed. The check runs outside the lock. */
export function check(path: string, rules: Rules, prefix: string, who: string, run: (q: RequestInfo) => [boolean, unknown], secret?: string, at?: string): RequestInfo {
  const q = find(path, rules, prefix, at);
  const [seen, shown] = run(q);
  const passed = seen === true;
  const evidence = plain(shown ?? null);
  const past = new Past(path);
  const log = update(path, (log) => {
    const when = now(log, at);
    let sig: string | undefined;
    if (secret !== undefined) {
      try {
        sig = sign(gate.checkMessage(q.id, who, when, passed, evidence), secret);
      } catch {
        throw new KeeperError('keeper: that is not a signing key');
      }
    }
    return gate.checked(rules, judges(log, q.id, past), who, q.id, when, passed, evidence, sig);
  }, undefined, rules);
  return found(rules, log, q.id, at);
}

/** What an effect that failed said, as text a record can hold: a lone surrogate is read as U+FFFD,
 *  and a thrown value that cannot be read as text is 'failed'. (24 Dec 2026: such a failure could not
 *  be recorded, so its request stayed started, as if the process had died.) */
const whyFailed = (e: unknown): string => {
  try {
    return repaired(String((e as Error)?.message ?? e) || 'failed');
  } catch {
    return 'failed';
  }
};
/** The first `most` units of a text, and never half of a character: a cut in the middle of an emoji
 *  left a lone surrogate, which no record takes. */
const cut = (text: string, most: number): string => text.slice(0, most).replace(/[\ud800-\udbff]$/, '');

export type Outcome = { ok: true; result: unknown; attempts?: number } | { ok: false; reason: string; attempts?: number };
/** Tries for `act`: up to `attempts` in all (1 when left out), `waitMs` between them. Ask for more
 *  than one only when a failed attempt leaves the outside world as it was: the keeper cannot check it.
 *  `outcomeWaitMs` is how long act keeps trying to save the outcome while another writer holds the
 *  lock (60 seconds when left out). */
export interface Tries { attempts?: number; waitMs?: number; outcomeWaitMs?: number }

/** Carry out an allowed request, at most once. The whole log is checked first, every file of it, as
 *  audit does; when it does not check out nothing is run and nothing is written. "start" is saved
 *  to the file before effect runs; effect gets the request and returns the result, or throws to report a failure. A request found
 *  started, with no outcome, is not run: a person has to find out what happened and call resolve.
 *  When the outcome cannot be saved because another writer holds the lock, act keeps trying for
 *  outcomeWaitMs. If it still cannot be saved, act throws a KeeperError that says the effect ran
 *  and its outcome is not recorded, and the request stays started: resolve it. */
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => Promise<unknown>, at?: string, tries?: Tries): Promise<Outcome>;
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => unknown, at?: string, tries?: Tries): Outcome;
export function act(path: string, rules: Rules, prefix: string, effect: (q: RequestInfo) => unknown, at?: string, tries?: Tries): Outcome | Promise<Outcome> {
  path = real(path);
  // The marker says, while the effect runs, which process is carrying it out (see running). It is
  // made inside the update, before "start" is saved, so nobody can see the request started with no
  // marker. Until 29 Nov 2026 it was made after: in between, another program saw a started request
  // that no live process was running, and stuck() called a person.
  let marker = '';
  let marked: string | null = null;
  const unmark = (): void => { if (marked) { release(marker, marked); marked = null; } };
  const stillWhole = wholeLog(path, rules), past = new Past(path);
  let started: Chain, id = '';
  try {
    started = update(path, (log) => {
      const q = findIn(rules, log, prefix, past, at);
      id = q.id;
      if (q.status === 'started') throw new KeeperError('keeper: that request was started and its outcome was never recorded; it will not be run again: resolve it');
      if (q.status !== 'allowed') throw new KeeperError(`keeper: that request is ${q.status}, not allowed`);
      stillWhole(log);
      if (!marked) {
        marker = runningFile(path, q.id);
        try { marked = take(marker); } catch { /* the request still runs; running() then says false */ }
      }
      return gate.start(rules, log, q.id, now(log, at));
    }, undefined, rules);
  } catch (e) {
    unmark();
    // (8 Dec 2026) "start" is in the log and not known to be on disk: the effect must not run, or
    // a power cut could let it run a second time.
    if (inPlaceTrouble.has(e as object)) throw inPlace(`${(e as Error).message}. The effect was not run and the request stays started: resolve it`);
    throw e;
  }
  const q = found(rules, started, id);
  // How many tries: a whole number, at least 1. Anything else is one try.
  const asked = tries?.attempts;
  const limit = typeof asked === 'number' && Number.isFinite(asked) && asked >= 1 ? Math.floor(asked) : 1;
  const waitMs = typeof tries?.waitMs === 'number' && tries.waitMs > 0 ? tries.waitMs : 0;
  const outcomeWaitMs = typeof tries?.outcomeWaitMs === 'number' && tries.outcomeWaitMs >= 0 ? tries.outcomeWaitMs : 60000;
  let made = 0;
  // What to write for an effect that failed, or that ran: the record, and what act hands back.
  const failure = (e: unknown): [(log: Chain) => Chain, Outcome] => {
    let reason = cut(whyFailed(e), 300);
    if (made > 1) reason = `${cut(reason, 270)} (after ${made} attempts)`;
    return [(log) => gate.fail(rules, log, q.id, now(log, at), reason), limit === 1 ? { ok: false, reason } : { ok: false, reason, attempts: made }];
  };
  const success = (result: unknown): [(log: Chain) => Chain, Outcome] => {
    // The effect ran. If what it gave cannot be written to the log, the log still says done, with
    // a note in place of the result: "started" is kept for a process that died.
    // (6 Dec 2026: the same for a result no log may hold, a NaN or a number too large: see unkept.
    // 24 Dec 2026: and for text that is not valid Unicode, an emoji cut in half, say.)
    let recorded: unknown = result ?? null;
    try {
      let reason = unkept(recorded);
      hash([recorded]);
      if (!reason && !validValue(recorded)) reason = NOT_TEXT;
      recorded = reason ? { result_not_recorded: reason } : plain(recorded);
    } catch {
      recorded = { result_not_recorded: `a ${typeof result} is not plain data` };
    }
    return [(log) => gate.done(rules, log, q.id, now(log, at), [recorded]), limit === 1 ? { ok: true, result: result ?? null } : { ok: true, result: result ?? null, attempts: made }];
  };
  // Saving the outcome of an effect that has run. (6 Dec 2026: one wait of 5 seconds for the lock,
  // and when another writer held it longer the request stayed started with this process alive,
  // against "only a death leaves a request started", and the marker was left too. Now the save is
  // tried again for outcomeWaitMs, and when it still fails the error says so in plain words.)
  const notRecorded = (e: unknown): KeeperError =>
    inPlaceTrouble.has(e as object) // (8 Dec 2026) the outcome is in the log
      ? inPlace(`keeper: the effect ran and its outcome is in the log; ${(e as Error).message.replace(/^keeper: /, '')}`)
      : new KeeperError(`keeper: the effect ran and its outcome is not recorded: ${String((e as Error)?.message ?? e).replace(/^keeper: /, '')}. The request stays started: resolve it`);
  const record = ([change, outcome]: [(log: Chain) => Chain, Outcome]): Outcome => {
    const deadline = Date.now() + outcomeWaitMs;
    try {
      for (;;) {
        try {
          update(path, change, Math.max(0, Math.min(5000, deadline - Date.now())), rules);
          return outcome;
        } catch (e) {
          if (!(lockTrouble.has(e as object) && Date.now() < deadline)) throw notRecorded(e);
          pause(50);
        }
      }
    } finally {
      unmark();
    }
  };
  // The same for an effect that handed back a promise: between tries the program goes on.
  const recordLater = async ([change, outcome]: [(log: Chain) => Chain, Outcome]): Promise<Outcome> => {
    const deadline = Date.now() + outcomeWaitMs;
    try {
      for (;;) {
        try {
          update(path, change, 0, rules);
          return outcome;
        } catch (e) {
          if (!(lockTrouble.has(e as object) && Date.now() < deadline)) throw notRecorded(e);
          await new Promise((r) => setTimeout(r, 50));
        }
      }
    } finally {
      unmark();
    }
  };
  const isPromise = (v: unknown): v is Promise<unknown> => v !== null && typeof v === 'object' && typeof (v as { then?: unknown }).then === 'function';
  // An effect that hands back a promise is still running: its outcome is recorded when it ends,
  // and a failed one is tried again in the same way.
  // (6 Dec 2026: saving the outcome stood inside the try that catches the effect's failure. When
  // the save failed, the effect, which had succeeded, was run again, or recorded as failed.
  // Running the effect and recording its outcome are now apart, as in the path without a promise.)
  const later = async (first: Promise<unknown>): Promise<Outcome> => {
    let current = first;
    for (;;) {
      let result: unknown;
      try {
        result = await current;
      } catch (e) {
        if (made >= limit) return recordLater(failure(e));
        if (waitMs > 0) await new Promise((r) => setTimeout(r, waitMs));
        made++;
        try {
          current = Promise.resolve(effect(q));
        } catch (thrown) {
          current = Promise.reject(thrown);
        }
        continue;
      }
      return recordLater(success(result));
    }
  };
  for (;;) {
    made++;
    let result: unknown;
    try {
      result = effect(q);
    } catch (e) {
      if (made >= limit) return record(failure(e));
      if (waitMs > 0) pause(waitMs);
      continue;
    }
    return isPromise(result) ? later(result) : record(success(result));
  }
}

/** A person records how a started request ended, after checking the outside world: exactly one of
 *  done (what was found) and failed (why). A null or an undefined counts as not given. */
export function resolve(path: string, rules: Rules, prefix: string, who: string, how: { done: unknown } | { failed: string }, at?: string): RequestInfo {
  const { done, failed } = how as { done?: unknown; failed?: string };
  if ((done ?? null) === null === ((failed ?? null) === null)) throw new KeeperError('keeper: say how it ended: done (what you found) or failed (why)');
  const found_ = plain(done ?? null);
  const past = new Past(path);
  let id = '';
  const log = update(path, (log) => {
    const q = findIn(rules, log, prefix, past, at);
    id = q.id;
    if (q.status !== 'started') throw new KeeperError(`keeper: that request is ${q.status}; only a started one with no outcome is resolved`);
    if (q.who === who) throw new KeeperError('keeper: self resolve: whoever asked cannot say how it ended; someone else checks the outside world');
    return (failed ?? null) === null ? gate.done(rules, log, q.id, now(log, at), [{ resolved_by: who, found: found_ }])
      : gate.fail(rules, log, q.id, now(log, at), `resolved by ${who}: ${failed}`);
  }, undefined, rules);
  return found(rules, log, id, at);
}

// ---- slips: asking from a machine that does not hold the log ----
export interface Slip { who: string; what: string; rule: string; data: unknown; asked_at: string }
export type SlipFile = { id: string; file: string; slip: Slip } | { file: string; problem: string };
/** skipped is there only when a slip had to be left where it is (its note could not be written). */
export interface IngestReport { taken: { slip: string; id: string }[]; refused: { file: string; reason: string }[]; known: number; skipped?: { file: string; reason: string }[] }

/** Write a request slip into the inbox folder and return its id. A slip is one small file named
 *  after its own content, so two parties writing slips never touch the same file. The keeper of
 *  the log takes slips in with ingest. */
export function submit(inbox: string, who: string, what: string, rule: string, data: unknown = null, at?: string): string {
  const slip: Slip = { who, what, rule, data: data ?? null, asked_at: at ?? new Date().toISOString().slice(0, 19) + 'Z' };
  for (const key of ['who', 'what', 'rule'] as const) {
    if (typeof slip[key] !== 'string' || !slip[key]) throw new KeeperError(`keeper: a slip needs ${key}`);
  }
  keep(slip.data);
  let id: string, text: string;
  try {
    slip.data = plain(slip.data); // the name is the hash of what the file will hold
    id = hash(slip);
    text = JSON.stringify(slip, null, 1) + '\n';
  } catch {
    throw new KeeperError('keeper: the data of a slip must be plain data');
  }
  if (Buffer.byteLength(text, 'utf8') > MAX_SLIP_BYTES) throw new KeeperError('keeper: ' + TOO_LARGE);
  const target = join(inbox, id.slice(0, 16) + '.json');
  try {
    makeDirs(inbox);
    writeNew(target, text); // not through a link (29 Nov 2026)
  } catch (e) {
    if (inPlaceTrouble.has(e as object)) throw e;
    throw new KeeperError(`keeper: cannot write a slip into ${inbox}: ${(e as Error).message}`);
  }
  return id;
}

/** The slips waiting in the inbox, in name order.
 *  (6 Dec 2026: a slip holding a whole number beyond 2^53 - 1, or nested deeper than Python reads,
 *  was taken in, and the log was then unreadable for another keeper; Python took in NaN. A slip of
 *  any size was read and taken. Now the three refuse the same slips with the same words.) */
export function slips(inbox: string): SlipFile[] {
  if (!existsSync(inbox)) return [];
  const out: SlipFile[] = [];
  for (const name of readdirSync(inbox).sort()) {
    const file = join(inbox, name);
    let size = 0;
    try {
      const st = lstatSync(file);
      if (!name.endsWith('.json') || name.endsWith('.refused.json') || !st.isFile()) continue; // a link is not read
      size = st.size;
    } catch {
      continue; // another keeper took it meanwhile
    }
    let slip: Slip | undefined, id = '', problem: string | null = 'not a slip';
    if (size > MAX_SLIP_BYTES) problem = TOO_LARGE;
    else {
      try {
        const v = JSON.parse(readFileSync(file, 'utf8'));
        if (typeof v === 'object' && v !== null && !Array.isArray(v) && Object.keys(v).sort().join() === 'asked_at,data,rule,what,who') {
          problem = unkept(v.data);
          if (problem === null) {
            slip = v;
            id = hash(v);
            if (id.slice(0, 16) + '.json' !== name) problem = 'the name does not match the content: the slip was edited';
          }
        }
      } catch {
        problem = 'not a slip';
      }
    }
    if (problem !== null || !slip) out.push({ file, problem: problem ?? 'not a slip' });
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

/** Whether the log whose newest file is `log` holds the request ingest made of this slip: a request whose data is
 *  {slip, asked_at, payload} and which, put back together as a slip, has this very id.
 *  (6 Dec 2026: any request whose data said {"slip": <id>} counted, so whoever could file a request
 *  could make somebody else's slip vanish as "known" before it was ever taken.)
 *  (7 Dec 2026) In a file that goes on from an older one, the carry records say which slips the older
 *  files took: by id for a request that is finished (`past`), and in the open request itself. */
function hasSlip(log: Chain, id: string, past: Past): boolean {
  const before = carriedBy(log);
  if (before !== null) {
    for (const row of before.open) {
      const data = row.data;
      if (isObject(data) && data.slip === id && slipMade(row.who, row.what, row.rule, data) === id) return true;
    }
  }
  return (before !== null ? log.slice(1) : log).some((l) => {
    const e = l.entry as { who?: unknown; what?: unknown; rule?: unknown; detail?: { kind?: string; data?: unknown } };
    const d = e?.detail?.data;
    return e?.detail?.kind === 'request' && isObject(d) && d.slip === id && slipMade(e.who, e.what, e.rule, d) === id;
  }) || past.took(log, id);
}

/** What accept said: a text that is not empty is the reason to refuse the slip; false refuses it
 *  with no reason of its own; nothing (null, undefined) or an empty text takes it. Anything else is
 *  a mistake in accept. (6 Dec 2026: Python refused on "" and TypeScript took the slip on false.) */
function verdict(answer: unknown): string | null {
  if (answer === null || answer === undefined || answer === '') return null;
  if (answer === false) return 'refused by accept';
  if (typeof answer === 'string') return answer;
  throw new KeeperError('keeper: accept gives a reason (a text) to refuse a slip, or nothing to take it');
}

/** Take every slip in the inbox into the log, one request each, and remove its file. Only the
 *  keeper of the log calls this, so the log has one writer however many parties ask. The request's
 *  data is {slip, asked_at, payload}. A slip already in the log is not taken twice. accept(slip)
 *  may return a reason to refuse one; a refused slip is renamed <name>.refused.json. */
export function ingest(path: string, rules: Rules, inbox: string, accept?: (slip: Slip) => string | null | undefined | false, at?: string): IngestReport {
  const report: IngestReport = { taken: [], refused: [], known: 0 };
  const past = new Past(path);
  for (const item of slips(inbox)) {
    if ('slip' in item && hasSlip(newest(path), item.id, past)) { // it came round again: drop it quietly, before judging it
      // (7 Dec 2026: "in the log" was taken as "safely stored". After a save whose folder sync
      // failed, the error was thrown once; the next ingest found the slip here and removed it,
      // and nothing had ever synced the folder: a power cut could take the request with its slip
      // already gone. Now the folder of the log is synced after the log was read and before the
      // slip goes; when that fails the slip stays.)
      try {
        syncDir(dirname(real(path)));
      } catch (e) {
        (report.skipped ??= []).push({ file: item.file, reason: `the slip is in the log, but the folder of the log could not be synced (${(e as Error).message}): its request is not known to survive a power cut, so the slip was left in place` });
        continue;
      }
      report.known++;
      remove(item.file);
      continue;
    }
    let reason: string | null = 'problem' in item ? item.problem : accept ? verdict(accept(item.slip)) : null;
    if (reason === null && 'slip' in item) {
      const { slip, id } = item;
      let took = false, refusal: string | null = null;
      try {
        const log = update(path, (log) => {
          // Asked again inside the lock: another keeper may have taken it in the meantime.
          if (hasSlip(log, id, past)) return log;
          took = true;
          try {
            return gate.request(rules, log, slip.who, slip.what, slip.rule, now(log, at), { slip: id, asked_at: slip.asked_at, payload: slip.data });
          } catch (e) {
            refusal = (e as Error).message; // the gate refuses this slip: that is the slip's reason
            throw e;
          }
        }, undefined, rules);
        if (!took) report.known++;
        else report.taken.push({ slip: id, id: head(log) });
        remove(item.file);
        continue;
      } catch (e) {
        // (6 Dec 2026: every error but three known sentences was taken as a reason to refuse the
        // slip, so a full disk, or a lock that could not be made, refused a good slip for good. Now
        // only what the gate says of the slip refuses it; anything else leaves the slip where it is
        // and is thrown.)
        if (refusal === null) throw e;
        reason = refusal;
      }
    }
    const refused = item.file.slice(0, -'.json'.length) + '.refused.json';
    // Until 29 Nov 2026 the refused note was written through whatever stood at its name: an inbox writer (an agent) who put a link there, to a file of the keeper's owner, had that file overwritten. Now it is written to a new file of its own and renamed into place, which replaces a link instead of following it; and a link in the inbox is not read as a slip.
    try {
      writeNew(refused, JSON.stringify({ reason, slip: 'slip' in item ? item.slip : null }, null, 1) + '\n');
    } catch (e) {
      // (6 Dec 2026: a folder at the note's name stopped the whole ingest with a bare EISDIR, on
      // every run, before the good slips after it were taken.)
      // (8 Dec 2026) A note that is written and not known to be on disk: the slip stays as well,
      // so the next ingest writes the note again.
      const trouble = inPlaceTrouble.has(e as object) ? (e as Error).message.replace(/^keeper: /, '') : `the note ${refused} could not be written (${(e as Error).message})`;
      (report.skipped ??= []).push({ file: item.file, reason: `${trouble}, so the slip was left in place; it is refused because: ${reason}` });
      continue;
    }
    remove(item.file);
    report.refused.push({ file: refused, reason: reason as string });
  }
  return report;
}

export default { init, openLog, load, save, update, setLimit, parts, count, now, requests, pending, find, audit, request, signRequest, answer, check, act, resolve, submit, slips, ingest };
