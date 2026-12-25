// The TypeScript defer on the cases of scripts/defer_diff.py.
import { TICK_MS, now, reset, runOut, runTo, settle } from './diff_clock';
import { readFileSync } from 'node:fs';
import { CancelledError, defer } from '../implementations/typescript/level-1/defer/index';
import type { DeferResult } from '../implementations/typescript/level-1/defer/index';

type Work = { start: number; delay: number; given: string; takes: number; fails: boolean; value: number; own: boolean; heard: 'now' | 'end' | 'no' };
type Case = { works: Work[]; events: [number, number, string, number][] };

const ZEROS: Record<string, unknown[]> = { none: [], below: [-50], nan: [NaN], word: ['375'] }; // a delay of 0, given otherwise
let loud = ''; // a cancel that nobody listened to must not be reported
process.on('unhandledRejection', (reason) => { if (reason instanceof CancelledError) loud += ' ! unhandled'; });

const play = async (c: Case): Promise<string> => {
  reset();
  loud = '';
  const made: DeferResult<unknown>[] = [];
  const ran: number[][] = c.works.map(() => []);
  const heard: [string, number][] = [];
  const booms = c.works.map((w) => new Error(`${w.value}`));
  const work = (i: number) => (): unknown => {
    const w = c.works[i];
    ran[i].push(Math.ceil(now()) - w.start);
    if (w.own) made[i].cancel();
    if (w.takes > 0) return new Promise((ok, bad) => setTimeout(() => (w.fails ? bad(booms[i]) : ok(w.value)), w.takes * TICK_MS));
    if (w.fails) throw booms[i];
    return w.value;
  };
  const ask = (i: number): Promise<string> => made[i].promise.then(
    (v) => `v${v}`,
    (e) => (e instanceof CancelledError ? 'x' : e === booms[i] ? `e${c.works[i].value}` : 'another error'));
  for (const [tick, when, what, i] of c.events) {
    if (what === 'leave') continue; // a waiter that is cancelled: only Python has that
    if (what === 'start' || when !== 1) await runTo(tick, when === 0);
    if (what === 'cancel') made[i].cancel();
    else {
      made[i] = defer(work(i), ...((ZEROS[c.works[i].given] ?? [c.works[i].delay * TICK_MS]) as [number?]));
      if (c.works[i].heard === 'now') void ask(i).then((answer) => { heard[i] = [answer, Math.ceil(now())]; });
    }
  }
  await runOut(); // to the last timer: past the end of everything only when a timer was left behind
  if (now() > Math.max(...c.events.map((e) => e[0]), ...c.works.map((w, i) => (ran[i].length ? w.start + ran[i][0] + w.takes : 0)))) loud += ' ! a timer left';
  const out: string[] = [];
  for (const [i, w] of c.works.entries()) {
    if (w.heard === 'no') { out.push(`?@? ran ${ran[i].join(',') || '-'}`); continue; }
    let last = 'never';
    void ask(i).then((answer) => { last = answer; });
    await settle();
    const [first, at] = heard[i] ?? [last, null];
    out.push(`${first === last ? first : `${first}, then ${last}`}@${at === null ? '?' : at - w.start - (ran[i].length ? w.takes : 0)} ran ${ran[i].join(',') || '-'}`);
  }
  return out.join(' ; ') + loud;
};

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) rows.push(await play(c));
  process.stdout.write(JSON.stringify(rows));
})();
