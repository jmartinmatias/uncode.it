// The clock of scripts/diff_clock.py for TypeScript: import this BEFORE the brick. It puts timers,
// Date.now and performance.now on a clock the test moves by hand. One tick is 125 ms, as in Python.
export const TICK_MS = 125;
type Timer = { due: number; id: number; fn: () => void; every: number | null };
const realImmediate = globalThis.setImmediate;
let nowMs = 0;
let ids = 0;
const timers = new Map<number, Timer>();

const arm = (fn: (...a: unknown[]) => void, ms: unknown, every: boolean, args: unknown[]): { id: number; ref: () => unknown; unref: () => unknown; [Symbol.toPrimitive]: () => number } => {
  // As Node does: a wait that is no number, below 1 or too long for a timer is 1 ms. That would leave
  // the ticks, so here a wait below 1 ms is 0: over at once, but not before the running code is done.
  let wait = Number(ms);
  if (!(wait >= 1)) wait = 0;
  if (wait > 2147483647) wait = 1;
  const id = ++ids;
  timers.set(id, { due: nowMs + wait, id, fn: () => fn(...args), every: every ? Math.max(wait, 1) : null });
  const handle = { id, ref: () => handle, unref: () => handle, hasRef: () => true, [Symbol.toPrimitive]: () => id };
  return handle;
};
const disarm = (h: unknown): void => { if (h !== null && h !== undefined) timers.delete(typeof h === 'object' ? (h as { id: number }).id : Number(h)); };
const g = globalThis as unknown as Record<string, unknown>;
g.setTimeout = (fn: () => void, ms?: number, ...args: unknown[]) => arm(fn, ms, false, args);
g.setInterval = (fn: () => void, ms?: number, ...args: unknown[]) => arm(fn, ms, true, args);
g.clearTimeout = disarm;
g.clearInterval = disarm;
Date.now = () => nowMs;
performance.now = () => nowMs;

/** The time in ticks: a whole number when the clock stands on a tick. */
export const now = (): number => nowMs / TICK_MS;
/** Let every promise that can go on, go on. */
export const settle = async (turns = 2): Promise<void> => { for (let i = 0; i < turns; i++) await new Promise<void>((r) => realImmediate(() => r())); };
/** Forget every timer and set the clock to 0: call it before each case. */
export const reset = (): void => { timers.clear(); nowMs = 0; };

const next = (end: number): Timer | null => {
  let first: Timer | null = null;
  for (const t of timers.values()) if (t.due <= end && (first === null || t.due < first.due || (t.due === first.due && t.id < first.id))) first = t;
  return first;
};
const to = async (end: number): Promise<void> => {
  await settle();
  for (let t = next(end); t !== null; t = next(end)) {
    nowMs = Math.max(nowMs, t.due);
    if (t.every === null) timers.delete(t.id); else t.due += t.every;
    t.fn();
    await settle();
  }
  nowMs = Math.max(nowMs, end);
};
/** Go to `tick`; every timer due by then has run when this returns, unless `before` (a hair earlier). */
export const runTo = (tick: number, before = false): Promise<void> => to(tick * TICK_MS - (before ? 1000 / 1024 : 0));
/** Run until no timer is left. */
export const runOut = async (most = 10000): Promise<void> => {
  await settle();
  for (let i = 0; i < most && timers.size > 0; i++) await to(Math.min(...[...timers.values()].map((t) => t.due)));
  if (timers.size > 0) throw new Error('timers without end');
};
