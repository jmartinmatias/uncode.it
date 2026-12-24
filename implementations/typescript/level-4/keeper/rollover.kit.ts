/** Shared by the cases of a log in several files: the keeper's, the toolbox's and the kept machine's. */
import { readFileSync, writeFileSync } from 'node:fs';
import { basename } from 'node:path';
import { build, head, type Chain } from '../../level-1/chain/index';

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
      const stored = JSON.parse(String(text)) as { log?: unknown[]; rolled?: unknown[] };
      read.push([basename(file), (stored.log ?? stored.rolled ?? []).length]);
    }
    return text;
  };
  return { read, stop: () => { fs.readFileSync = real; } };
}
export const namesRead = (read: [string, number][]): string => [...new Set(read.map(([name]) => name))].sort().join();

/** Rewrite the carry record of the newest file and seal the file again. */
export function forge(path: string, change: (d: Record<string, unknown>) => void): void {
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

const two = (n: number): string => String(n).padStart(2, '0');
export const when = (n: number): string => `2026-12-07T${two(10 + Math.floor(n / 3600))}:${two(Math.floor(n / 60) % 60)}:${two(n % 60)}Z`;
export const words = (text: string): string => text.split(/\s+/).filter(Boolean).join(' ');
