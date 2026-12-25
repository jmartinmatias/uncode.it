// The TypeScript throttle on the cases of scripts/throttle_diff.py.
import { TICK_MS, now, reset, runOut, runTo } from './diff_clock';
import { readFileSync } from 'node:fs';
import { throttle } from '../implementations/typescript/level-1/throttle/index';

type Case = { d: number; leading: boolean; trailing: boolean; first: boolean; early: boolean; late: [number, number][]; events: [string, number, number, string][] };

class Thrown extends Error { constructor(readonly by: number) { super('thrown by the function of a case'); } }

// The timers of the throttle are counted: `most` may be to come at once, and none after a cancel. With
// `early` they come 25 ms, a fifth of an instant, too soon, when they have more than that to wait. A wait
// too long for one timer ends after 1 ms: a throttle that asks for one again and again must not keep
// this program busy for hours.
let set = 0, spare = 0, most = 1, early = false;
const toCome = new Set<unknown>();
const { setTimeout: setEvent, clearTimeout: clear } = globalThis;
globalThis.setTimeout = ((fn: () => void, ms?: number) => {
  if (++set > 1000) throw new Error('timers without end');
  const timer = setEvent(() => { toCome.delete(timer); fn(); }, early && ms !== undefined && ms > 25 ? ms - 25 : ms);
  if (toCome.add(timer).size > most) spare++;
  return timer;
}) as typeof setTimeout;
globalThis.clearTimeout = ((timer: NodeJS.Timeout) => { toCome.delete(timer); clear(timer); }) as typeof clearTimeout;

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) {
    reset();
    toCome.clear();
    set = spare = 0;
    most = c.trailing ? 1 : 0;
    early = c.early;
    // The clock the throttle reads runs on while no timer runs: that is a late timer.
    performance.now = () => c.late.reduce((t, [at, by]) => (at <= now() ? t + by : t), now()) * TICK_MS;
    const fired: string[] = [];
    let calls = 0;
    const back = new Set<number>(); // the calls that have come back to their caller
    const lost = new Set<number>(); // the errors that have come out nowhere yet
    const marks = new Map(c.events.map(([, , n, mark]) => [n, mark]));
    const call = (a: number): void => { calls++; try { f(a, 2 * a); } finally { back.add(a); } };
    const cancel = (): void => { f.cancel(); spare += toCome.size; };
    const f = throttle((a: number, twice: number) => {
      fired.push(`${a}${twice === 2 * a ? '' : '?'}${back.has(a) ? '' : '+'}@${now()}`);
      const mark = marks.get(a) ?? '';
      if (mark === 'x' || mark === 'b') cancel();
      if (mark === 'c' || mark === 'b') call(a + 100);
      if (mark === '!') { lost.add(a); throw new Thrown(a); }
    }, c.d * TICK_MS, { leading: c.leading, trailing: c.trailing });
    /** An error of the function has come out; any other is a fault of this program. */
    const out = (e: unknown): void => { if (!(e instanceof Thrown)) throw e; lost.delete(e.by); };
    /** Move the clock with `step`, and go on when a function that a timer ran has thrown. */
    const through = async (step: () => Promise<void>): Promise<void> => {
      for (;;) {
        try { return await step(); } catch (e) { out(e); }
      }
    };
    const play = (kind: string, a: number): void => {
      try { if (kind === 'c') call(a); else cancel(); } catch (e) { out(e); }
    };
    if (c.first) { // timers set before any other, so of two that are due at once they come first
      for (const [kind, t, a] of c.events) setEvent(() => play(kind, a), t * TICK_MS);
    } else {
      for (const [kind, t, a] of c.events) {
        await through(() => runTo(t));
        play(kind, a);
      }
    }
    await through(() => runOut());
    rows.push(`${fired.join(' ') || '-'} of ${calls}${lost.size ? `, ${lost.size} errors never came out` : ''}${spare ? `, ${spare} timers too many` : ''}`);
  }
  process.stdout.write(JSON.stringify(rows));
})();
