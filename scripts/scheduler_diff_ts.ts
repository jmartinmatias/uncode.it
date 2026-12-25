// The TypeScript scheduler on the cases of scripts/scheduler_diff.py.
import { TICK_MS, now as tick, reset, runTo } from './diff_clock';
import { readFileSync } from 'node:fs';
import { schedule, scheduleRepeating } from '../implementations/typescript/level-2/scheduler/index';

type Case = {
  form: 'once' | 'every' | 'atonce'; d: number; value: number; kind: number; takes: number;
  held: number; bad: number[]; self: number; cancels: number[]; over: number; end: number;
};

// A plain run that takes time holds the thread. Until it is over the clock stands at its end, for the brick
// as for this file, and a wait begins there. And which timers of the brick wait, to see that none is left.
let heldTo = 0; // in ticks
const now = (): number => Math.max(tick(), heldTo);
Date.now = performance.now = () => now() * TICK_MS;
const waiting = new Set<unknown>();
const [arm, disarm] = [globalThis.setTimeout, globalThis.clearTimeout];
const byHand = globalThis as unknown as Record<string, unknown>;
byHand.setTimeout = (fn: () => void, ms: number) => {
  const h = arm(() => { waiting.delete(h); fn(); }, ms + (now() - tick()) * TICK_MS);
  waiting.add(h);
  return h;
};
byHand.clearTimeout = (h: ReturnType<typeof setTimeout>) => { waiting.delete(h); disarm(h); };

const wait = (ticks: number): Promise<void> => new Promise((r) => { arm(r, ticks * TICK_MS); });

type Playing = { cancel: () => void; answer: () => string };

const begin = (c: Case): Playing => {
  const ran: number[] = [];
  let cancel = (): void => { throw new Error('nothing to cancel yet'); };
  let odd = '';
  const boom = new Error(`${c.value}`);

  // A bad run throws an error (1) or a bare number (2), at once or later.
  const task = (): unknown => {
    const bad = c.bad[ran.length % c.bad.length];
    ran.push(now());
    const itself = c.self === ran.length; // this run cancels its own schedule, once it has worked for c.held
    const end = (): number => { if (bad) throw bad === 1 ? boom : c.value; return c.value; };
    if (c.kind === 0) {
      heldTo = now() + (itself ? c.held : 0);
      if (itself) cancel();
      heldTo += c.takes;
      return end();
    }
    const work = (async () => {
      if (itself && c.held > 0) await wait(c.held);
      if (itself) cancel();
      if (c.takes > 0) await wait(c.takes);
      return end();
    })();
    return c.kind === 1 ? work : { then: work.then.bind(work) }; // something to wait for, but no Promise
  };
  const runs = (): string => `ran ${ran.join(' ') || '-'}${odd}`;
  const atOnce = (): void => { for (const t of c.cancels) if (t === 0) cancel(); };

  if (c.form !== 'once') {
    const r = scheduleRepeating(task as () => void, c.d * TICK_MS, c.form === 'atonce' ? { immediate: true } : undefined);
    let stopped = false;
    cancel = () => {
      if (r.isActive() === stopped) odd += ` and at ${now()} active is ${!stopped ? 'false' : 'true'}`;
      stopped = true;
      r.cancel();
    };
    atOnce();
    return { cancel, answer: () => runs() + (r.isActive() ? ' and still active' : '') };
  }
  let told = 'nothing told 0';
  const s = schedule(task, c.d * TICK_MS);
  cancel = s.cancel;
  void s.promise.then((r) => {
    const said = r.kind === 'ok' ? `value ${r.value}`
      : r.error === 'cancelled' ? 'cancelled'
        : r.error === (c.bad[0] === 1 ? boom : c.value) ? `failed ${c.value}` : `another error: ${r.error}`;
    // A cancel is played a hair before its tick: see play.
    told = `${said} told ${said === 'cancelled' ? Math.ceil(now()) : now() - (ran.length > 0 ? c.takes : 0)}`;
  });
  atOnce();
  return { cancel, answer: () => `${told} ${runs()}` };
};

/** Some cases side by side on one clock. At one instant the cancels come first, a hair before the timers. */
const play = async (group: Case[]): Promise<string[]> => {
  reset();
  waiting.clear();
  heldTo = 0;
  const playing = group.map(begin);
  const over = Math.max(...group.map((c) => c.over));
  let left = '';
  for (const t of [...new Set([over, ...group.flatMap((c) => c.cancels)])].sort((a, b) => a - b)) {
    if (t > 0) {
      await runTo(t, true);
      group.forEach((c, i) => { for (const u of c.cancels) if (u === t) playing[i].cancel(); });
    }
    if (t === over) {
      await runTo(t);
      if (waiting.size > 0) left = ` and ${waiting.size} timers wait on`;
    }
  }
  await runTo(Math.max(...group.map((c) => c.end)));
  return playing.map((p) => p.answer() + left);
};

(async () => {
  const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
  const rows: string[] = new Array(cases.length);
  // A case that holds the thread would make the others late: it is played alone, and so is a long wait. The
  // others are played in threes.
  const alone = (i: number): boolean => cases[i].kind === 0 && cases[i].takes + cases[i].held > 0 || cases[i].d > 1000;
  const rest = cases.map((_, i) => i).filter((i) => !alone(i));
  const groups = cases.map((_, i) => [i]).filter(([i]) => alone(i));
  for (let i = 0; i < rest.length; i += 3) groups.push(rest.slice(i, i + 3));
  for (const group of groups) (await play(group.map((i) => cases[i]))).forEach((row, k) => { rows[group[k]] = row; });
  process.stdout.write(JSON.stringify(rows));
})();
