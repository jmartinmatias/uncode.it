/**
 * keeper — Level 4 Primitive
 *
 * Keeps a gate's log in a file, so that programs and people can share one gate across runs:
 * load and save with the head checked, one writer at a time, the clock, and the pattern for
 * acting on the outside world at most once (specs/level-4/keeper/SPEC.md).
 * The file is the same in every language: {"log": [...], "head": "..."}.
 */
import { closeSync, existsSync, fchmodSync, fsyncSync, linkSync, lstatSync, mkdirSync, openSync, readdirSync, readFileSync, readlinkSync, realpathSync, renameSync, statSync, unlinkSync, writeSync } from 'node:fs';
import { createHash, randomBytes } from 'node:crypto';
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

const keepLinks = (links: readonly unknown[]): void => {
  for (const link of links) {
    const reason = unkept(link, LINK_DEPTH);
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
function real(path: string): string {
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

function writeTo(file: string, log: Chain, mode?: number): void {
  const fd = openSync(file, 'wx'); // a new file, never through a link
  try {
    writeAll(fd, JSON.stringify({ log, head: head(log) }, null, 1) + '\n');
    if (mode !== undefined) fchmodSync(fd, mode);
    fsyncSync(fd);
  } finally {
    closeSync(fd); // (6 Dec 2026: left open when the write failed)
  }
}

function write(path: string, log: Chain, lock?: string, token?: string | null): void {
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
    writeTo(tmp, log, mode);
    if (lock !== undefined && tokenOf(lock) !== token) {
      throw locked(`keeper: the lock of ${path} was taken from this writer before it saved (it was cleared or deleted while the writer was alive); nothing was written`);
    }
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
function create(path: string): boolean {
  const mine = own(`${path}.new.`);
  try {
    writeTo(mine, []);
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

/** Read the log and check it against its recorded head. A log that holds a value no keeper writes
 *  (see MAX_WHOLE, MAX_DEPTH) is refused with the reason. (6 Dec 2026: such a log, written by
 *  Python, was called cut, "the log was cut or its head changed", which it was not.) */
export function load(path: string): Chain {
  let stored: { log: Chain; head: string };
  try {
    stored = JSON.parse(readFileSync(path, 'utf8'));
    if (!Array.isArray(stored.log) || typeof stored.head !== 'string') throw new Error('shape');
  } catch {
    throw new KeeperError(`keeper: cannot read a log from ${path}`);
  }
  for (let at = 0; at < stored.log.length; at++) {
    const reason = unkept(stored.log[at], LINK_DEPTH);
    if (reason) throw new KeeperError(`keeper: ${path}: record ${at}: ${reason}`);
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

export const save = (path: string, log: Chain): void => {
  keepLinks(log);
  write(real(path), log);
};

const stateOf = (file: string): string => {
  try {
    return readFileSync(file, 'latin1').split(')').pop()!.trim().split(' ')[0];
  } catch {
    return '';
  }
};

/** A process that has ended but whose parent has not collected it yet: it answers a signal, but runs
 *  nothing and holds nothing. Until 29 Nov 2026 its lock counted as held by a live writer, and every
 *  other writer waited for ever. Read from Linux /proc; elsewhere not known: false.
 *  (6 Dec 2026: only the state of the first thread was read. A live process whose first thread has
 *  ended shows Z there while its other threads run, so a live writer's lock was cleared. Now a
 *  process is a zombie only when none of its threads is alive.) */
function zombie(pid: number): boolean {
  let threads: string[] = [];
  try {
    threads = readdirSync(`/proc/${pid}/task`);
  } catch { /* no /proc here, or the process is gone */ }
  const states = threads.map((t) => stateOf(`/proc/${pid}/task/${t}/stat`)).filter((s) => s);
  if (states.length) return states.every((s) => s === 'Z' || s === 'X');
  return stateOf(`/proc/${pid}/stat`) === 'Z';
}

export interface LockOwner { pid: number; host: string; at: string | null; alive: boolean | null }
/** What an owner file says, beyond what lockOwner shows: the pid namespace and the holder's token. */
interface Seen { pid: number; host: string; at: string | null; ns: string; token: string | null }

/** Who holds the lock of the log at path, or null when there is no lock or it does not say.
 *  alive is true or false for a process on this machine, null for a lock taken on another machine,
 *  or in another pid namespace (another container), where this one cannot look. */
export function lockOwner(path: string): LockOwner | null {
  const o = ownerOf(real(path) + '.lock');
  return o && { pid: o.pid, host: o.host, at: o.at, alive: o.alive };
}

function pidAlive(pid: number): boolean {
  try {
    process.kill(pid, 0);
  } catch (e) {
    if ((e as NodeJS.ErrnoException).code === 'ESRCH') return false; // otherwise it exists; we may not signal it
  }
  return !zombie(pid);
}

function seenOf(file: string): Seen | null {
  let o: { pid?: unknown; host?: unknown; at?: unknown; ns?: unknown; token?: unknown };
  try {
    o = JSON.parse(readFileSync(file, 'utf8'));
  } catch {
    return null;
  }
  if (!o || typeof o.pid !== 'number' || !Number.isInteger(o.pid) || o.pid <= 0 || typeof o.host !== 'string') return null;
  return { pid: o.pid, host: o.host, at: typeof o.at === 'string' ? o.at : null, ns: typeof o.ns === 'string' ? o.ns : '', token: typeof o.token === 'string' ? o.token : null };
}

/** seenOf, and whether that process is alive: true or false when it is on this host and in this pid
 *  namespace, null when it is somewhere this process cannot look. An owner record with no namespace
 *  (written by a keeper older than 6 Dec 2026, or on a system that has none) is judged by host name
 *  and pid, as before. */
function ownerOf(file: string): (Seen & { alive: boolean | null }) | null {
  const seen = seenOf(file);
  if (!seen) return null;
  const mine = ns();
  const here = seen.host === hostname() && (!seen.ns || !mine || seen.ns === mine);
  return { ...seen, alive: here ? pidAlive(seen.pid) : null };
}

const tokenOf = (file: string): string | null => seenOf(file)?.token ?? null;

/** Create file holding who takes it ({pid, host, at, ns, token}), only if it is not there; the token
 *  when this call made it, else null. The owner is written to a file of this writer's own and linked
 *  into place, so the file appears with its owner in it or not at all (the same words the Python and
 *  Go keepers write and read). Until 29 Nov 2026 the lock was made empty and the owner written
 *  after: a writer killed in between left a lock that said nobody. A writer killed between the link
 *  and the unlink leaves `<file>.<pid>.<hex>.<tag>`.
 *  (6 Dec 2026: the owner was {pid, host, at}. Two containers that share a folder, with the same
 *  host name, each took the other's live lock for a dead one, because the pid was not running where
 *  they looked; and nothing told a writer that the lock at the name was no longer its own. Now the
 *  record also holds the pid namespace, ns, and a random token of this holder.) */
function take(file: string): string | null {
  const mine = own(file + '.'), token = randomBytes(16).toString('hex');
  try {
    const fd = openSync(mine, 'wx', 0o600);
    try {
      writeAll(fd, JSON.stringify({ pid: process.pid, host: hostname(), at: new Date().toISOString().slice(0, 19) + 'Z', ns: ns(), token }));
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

/** Load, change, save, with one writer at a time. Nothing is saved when change throws. */
export function update(path: string, change: (log: Chain) => Chain, waitMs = 5000): Chain {
  path = real(path);
  const lock = path + '.lock', deadline = Date.now() + waitMs;
  let token: string | null;
  for (;;) {
    try {
      token = take(lock);
    } catch (e) {
      // Only a lock that exists is worth waiting for. A missing folder, or one that may not be
      // written, will not get better by waiting.
      throw new KeeperError(`keeper: cannot take the lock for ${path}: ${(e as Error).message}`);
    }
    if (token) break;
    const owner = lockOwner(path);
    if (owner && owner.alive === false) throw locked(`keeper: ${path} is locked by another writer, process ${owner.pid} on this machine, which is no longer running; call clearDeadLock or delete ${lock}`);
    if (Date.now() >= deadline) throw locked(`keeper: ${path} is locked by another writer; if none is running, delete ${lock}`);
    pause(50);
  }
  try {
    const old = load(path), had = old.length;
    const log = wrap(() => change(old));
    keepLinks(log.slice(had)); // what this change adds; what was there was checked by load
    write(path, log, lock, token);
    return log;
  } finally {
    release(lock, token); // (6 Dec 2026: the release removed whatever lock file was there, also another writer's)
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
export const request = (path: string, rules: Rules, who: string, what: string, rule: string, data: unknown = null, at?: string): string => {
  keep(data);
  return head(update(path, (log) => gate.request(rules, log, who, what, rule, now(log, at), data)));
};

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
  keep(evidence);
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
 *  than one only when a failed attempt leaves the outside world as it was: the keeper cannot check it.
 *  `outcomeWaitMs` is how long act keeps trying to save the outcome while another writer holds the
 *  lock (60 seconds when left out). */
export interface Tries { attempts?: number; waitMs?: number; outcomeWaitMs?: number }

/** Carry out an allowed request, at most once. "start" is saved to the file before effect runs;
 *  effect gets the request and returns the result, or throws to report a failure. A request found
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
    unmark();
    // (8 Dec 2026) "start" is in the log and not known to be on disk: the effect must not run, or
    // a power cut could let it run a second time.
    if (inPlaceTrouble.has(e as object)) throw inPlace(`${(e as Error).message}. The effect was not run and the request stays started: resolve it`);
    throw e;
  }
  const q = findIn(rules, started, prefix);
  // How many tries: a whole number, at least 1. Anything else is one try.
  const asked = tries?.attempts;
  const limit = typeof asked === 'number' && Number.isFinite(asked) && asked >= 1 ? Math.floor(asked) : 1;
  const waitMs = typeof tries?.waitMs === 'number' && tries.waitMs > 0 ? tries.waitMs : 0;
  const outcomeWaitMs = typeof tries?.outcomeWaitMs === 'number' && tries.outcomeWaitMs >= 0 ? tries.outcomeWaitMs : 60000;
  let made = 0;
  // What to write for an effect that failed, or that ran: the record, and what act hands back.
  const failure = (e: unknown): [(log: Chain) => Chain, Outcome] => {
    let reason = (String((e as Error)?.message ?? e) || 'failed').slice(0, 300);
    if (made > 1) reason = `${reason.slice(0, 270)} (after ${made} attempts)`;
    return [(log) => gate.fail(rules, log, q.id, now(log, at), reason), limit === 1 ? { ok: false, reason } : { ok: false, reason, attempts: made }];
  };
  const success = (result: unknown): [(log: Chain) => Chain, Outcome] => {
    // The effect ran. If what it gave cannot be written to the log, the log still says done, with
    // a note in place of the result: "started" is kept for a process that died.
    // (6 Dec 2026: the same for a result no log may hold, a NaN or a number too large: see unkept.)
    let recorded: unknown = result ?? null;
    try {
      const reason = unkept(recorded);
      hash([recorded]);
      if (reason) recorded = { result_not_recorded: reason };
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
          update(path, change, Math.max(0, Math.min(5000, deadline - Date.now())));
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
          update(path, change, 0);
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

/** A person records how a started request ended, after checking the outside world. */
export function resolve(path: string, rules: Rules, prefix: string, who: string, how: { done: unknown } | { failed: string }, at?: string): RequestInfo {
  if ('done' in how) keep(how.done);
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

/** Whether the log holds the request ingest made of this slip: a request whose data is
 *  {slip, asked_at, payload} and which, put back together as a slip, has this very id.
 *  (6 Dec 2026: any request whose data said {"slip": <id>} counted, so whoever could file a request
 *  could make somebody else's slip vanish as "known" before it was ever taken.) */
const hasSlip = (log: Chain, id: string): boolean =>
  log.some((l) => {
    const e = l.entry as { who?: unknown; what?: unknown; rule?: unknown; detail?: { kind?: string; data?: unknown } };
    const d = e?.detail?.data as { slip?: unknown; asked_at?: unknown; payload?: unknown } | null | undefined;
    if (e?.detail?.kind !== 'request' || typeof d !== 'object' || d === null || Array.isArray(d) || d.slip !== id) return false;
    if (Object.keys(d).sort().join() !== 'asked_at,payload,slip') return false;
    try {
      return hash({ who: e.who, what: e.what, rule: e.rule, data: d.payload, asked_at: d.asked_at }) === id;
    } catch {
      return false;
    }
  });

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
  for (const item of slips(inbox)) {
    if ('slip' in item && hasSlip(load(path), item.id)) { // it came round again: drop it quietly, before judging it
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
          if (hasSlip(log, id)) return log;
          took = true;
          try {
            return gate.request(rules, log, slip.who, slip.what, slip.rule, now(log, at), { slip: id, asked_at: slip.asked_at, payload: slip.data });
          } catch (e) {
            refusal = (e as Error).message; // the gate refuses this slip: that is the slip's reason
            throw e;
          }
        });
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

export default { init, load, save, update, now, requests, pending, find, audit, request, answer, check, act, resolve, submit, slips, ingest };
