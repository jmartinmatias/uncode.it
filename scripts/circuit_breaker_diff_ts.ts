// The TypeScript circuit breaker on the cases of scripts/circuit_breaker_diff.py, on a clock of its own.
import { readFileSync } from 'node:fs';
import { circuitBreaker, CircuitBreakerOpenError, type CircuitState } from '../implementations/typescript/level-2/circuit-breaker/index';

const TICK_MS = 125;
type Case = { fail: number; succ: number; wait: number; listener: number; defaults: boolean; events: [string, number, number][] };
type End = (ok: boolean) => void;

const one = async (c: Case): Promise<string[]> => {
  let tick = 0;
  const log: string[] = [];
  const out = new Map<number, End>();
  const look = (): string => {
    const state = cb.getState();
    const count = cb.getFailureCount();
    return state + (state === 'closed' ? `:${count}${count < c.fail ? '' : '!'}` : '');
  };
  const told = (from: CircuitState, to: CircuitState): void => {
    log.push(`${from}>${to}@${tick}`);
    if (c.listener === 2) log.push(`(${look()})`);
    if (c.listener === 3 && to !== 'open') start(0, to === 'half-open');
  };
  // The work of call n: over at once, or out until its end is called.
  const work = (n: number, ends: boolean | null): number | Promise<number> => {
    log.push(`run${n}`);
    if (ends === null) return new Promise((resolve, reject) => { out.set(n, (ok) => (ok ? resolve(n) : reject(n))); });
    if (!ends) throw n;
    return n;
  };
  const cb = circuitBreaker(work, {
    ...(c.defaults ? {} : { failureThreshold: c.fail, successThreshold: c.succ, timeout: c.wait * TICK_MS }), now: () => tick * TICK_MS,
    onStateChange: c.listener > 0 ? told : undefined,
  });
  const failed = (n: number, e: unknown): void => { log.push(e instanceof CircuitBreakerOpenError ? `no${n}` : `err${String(e)}`); };
  // Call n is made; what the caller gets back is written down when it comes.
  const start = (n: number, ends: boolean | null): void => {
    try {
      const got = cb.call(n, ends);
      if (typeof got === 'number') log.push(`ok${got}`);
      else got.then((v) => { log.push(`ok${v}`); }, (e) => { failed(n, e); });
    } catch (e) { failed(n, e); }
  };
  for (const [kind, t, n] of c.events) {
    tick = t;
    if (kind === 'o' || kind === 'x' || kind === 'b') start(n, kind === 'b' ? null : kind === 'o');
    else if (kind === 'g' || kind === 'f') {
      out.get(n)?.(kind === 'g');
      await new Promise<void>((done) => { setImmediate(done); }); // every promise that can go on has
    } else if (kind === 'r') cb.reset();
    else if (kind === 'p') { if (cb.getState() !== 'open') cb.forceOpen(); }
    else log.push(`[${look()}]`);
  }
  return log;
};

(async () => {
  const rows: string[][] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) rows.push(await one(c));
  process.stdout.write(JSON.stringify(rows));
})();
