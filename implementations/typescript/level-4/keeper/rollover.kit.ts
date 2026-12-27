/** Shared by the cases of a log in several files: the keeper's, the toolbox's and the kept machine's. */
import { readFileSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { build, head, type Chain } from '../../level-1/chain/index';
import { carried } from '../../level-3/gate/index';
import { forTests, load } from './index';

/** The forms of the carry record. Until 26 Dec 2026 it named every finished request of every file before
 *  it ("rolled"); since then, those that ended in the one file before it ("goes_on"). Logs of both forms
 *  are read, and one of the first kind goes on in the second. */
export const FORMS = ['new', 'old', 'old and new'] as const;
export type Form = typeof FORMS[number];
/** From here on the keeper rolls over in the form named; 'old and new': the second and the third file of
 *  a log in the old one, the files after them in the new one. */
export function writeForm(form: Form): void {
  forTests.second = (old) => form === 'old' || (form === 'old and new' && ((carried(old)?.file as number | undefined) ?? 0) < 2);
}
type Stored = { log?: Chain; rolled?: Chain; goes_on?: Chain; head: string; limit?: number };
/** The name the records of a file stand under. */
export const nameOf = (stored: Stored): 'log' | 'rolled' | 'goes_on' => (['log', 'rolled', 'goes_on'] as const).find((name) => name in stored)!;

/** For a child that is to die while its log rolls over: from now on this process kills itself at
 *  `moment` of a roll-over for which on(the roll-overs since rolled.count was last set to 0) is true.
 *  The moments are those of specs/level-neg2/STORAGE.md, "A log that goes on in a new file":
 *    0 before the old file gets its second name      4 after the new file's temporary file is synced
 *    1 after that name is made, under a name of its own   5 after the new file is renamed over the log
 *    2 after it is renamed to <log>.<n>               6 after the folder is synced the second time
 *    3 after the folder is synced */
export function dieAt(log: string, moment: number | undefined, on: (roll: number) => boolean): { count: number } {
  const fs = require('node:fs'), link = fs.linkSync, rename = fs.renameSync, fsync = fs.fsyncSync;
  const rolled = { count: 0 };
  let syncs = 0;
  const stop = (at: number): void => {
    if (moment !== at || !on(rolled.count)) return;
    process.kill(process.pid, 'SIGKILL');
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 60000); // nothing more is done while the signal is on its way
  };
  fs.linkSync = (src: string, dst: string): void => {
    if (src === log) { rolled.count++; syncs = 0; stop(0); }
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
    syncs++;
    stop(({ 1: 3, 2: 4, 3: 6 } as Record<number, number>)[syncs] ?? -1);
  };
  return rolled;
}

/** Every read of a file of the log from now until stop(): [the name of the file, how many records it holds]. */
export function countReads(path: string): { read: [string, number][]; stop: () => void } {
  const fs = require('node:fs'), real = fs.readFileSync, name = basename(path), read: [string, number][] = [];
  fs.readFileSync = (file: unknown, ...rest: unknown[]): unknown => {
    const text = real(file, ...rest);
    if (typeof file === 'string' && (basename(file) === name || (basename(file).startsWith(name + '.') && /^[0-9]+$/.test(basename(file).slice(name.length + 1))))) {
      const stored = JSON.parse(String(text)) as Stored;
      read.push([basename(file), stored[nameOf(stored)]!.length]);
    }
    return text;
  };
  return { read, stop: () => { fs.readFileSync = real; } };
}
export const namesRead = (read: [string, number][]): string => [...new Set(read.map(([name]) => name))].sort().join();

/** The names of the older files a process that knows nothing yet reads whole to use records of these: the files
 *  themselves and, past a carry record of the second form, each file from there down to them. */
export function readWhole(path: string, ...numbers: number[]): string[] {
  let log = load(path, true), end = carried(log)!.file as number;
  while (end > 1 && !('finished' in carried(log)!)) log = load(`${path}.${end--}`, true);
  const names = new Set<string>();
  for (const number of numbers) for (let n = Math.max(number, end); n >= number; n--) if (n === number || n <= end) names.add(`${basename(path)}.${n}`);
  return [...names].sort();
}

/** Write a file anew: `change` is given what each record says, and every seal is made again. */
export const anew = (path: string, change: (d: Record<string, unknown>) => void): void => forge(path, change, true);

/** Rewrite the carry record of the newest file and seal the file again. */
export function forge(path: string, change: (d: Record<string, unknown>) => void, every = false): void {
  const stored = JSON.parse(readFileSync(path, 'utf8')) as Stored, name = nameOf(stored);
  const entries = stored[name]!.map((link) => JSON.parse(JSON.stringify(link.entry)) as { detail: Record<string, unknown> });
  for (const entry of every ? entries : [entries[0]]) change(entry.detail);
  const now = new Map<string, string>(); // a request of this file has a new id once the carry record has changed
  let links: Chain = [];
  entries.forEach((entry, at) => {
    if (typeof entry.detail?.ref === 'string' && now.has(entry.detail.ref)) entry.detail.ref = now.get(entry.detail.ref);
    links = build([...links.map((link) => link.entry), entry]);
    now.set(stored[name]![at].seal, head(links));
  });
  writeFileSync(path, JSON.stringify({ [name]: links, head: head(links), limit: stored.limit }));
}

const two = (n: number): string => String(n).padStart(2, '0');
export const when = (n: number): string => `2026-12-07T${two(10 + Math.floor(n / 3600))}:${two(Math.floor(n / 60) % 60)}:${two(n % 60)}Z`;
export const words = (text: string): string => text.split(/\s+/).filter(Boolean).join(' ');
