// The TypeScript timeout on the cases of scripts/timeout_diff.py.
import { TICK_MS, now, reset, runOut } from './diff_clock';
import { readFileSync } from 'node:fs';
import { timeout, TimeoutError } from '../implementations/typescript/level-1/timeout/index';

type Call = { limit: number; work: ['n' | 'v' | 'e', number, number]; cleanup: number };
type Case = { together: boolean; calls: Call[] };

// The brick's timers are counted: when every call has its answer, none of them may be left. The works
// sleep on timers that are not counted.
const arm = globalThis.setTimeout, disarm = globalThis.clearTimeout;
const left = new Set<unknown>();
globalThis.setTimeout = ((fn: () => void, ms?: number) => { const h = arm(() => { left.delete(h); fn(); }, ms); left.add(h); return h; }) as typeof setTimeout;
globalThis.clearTimeout = ((h: Parameters<typeof disarm>[0]) => { left.delete(h); disarm(h); }) as typeof clearTimeout;

const HAIR_MS = 1000 / 1024; // a work ends a hair after its tick, so that a tie goes to the limit
const sleep = async (ms: number): Promise<void> => { // in slices: one timer holds no more than 2^31 - 1 ms
  for (let rest = ms; rest > 0; rest -= 2147483647) await new Promise<void>((r) => { arm(r, Math.min(rest, 2147483647)); });
};
const VALUES: unknown[] = [0, undefined, null, '', new Error('given back, not thrown'), 'five'];
const cleanupFailed = new Error('the clean-up failed');

const play = (c: Call, atOnce: boolean): { go: () => Promise<void>; row: () => string } => {
  const [kind, end, n] = c.work;
  const own = [new Error('own'), Object.assign(new Error("the platform's"), { name: 'TimeoutError', code: 'ETIMEDOUT' }), new TimeoutError("the work's"), undefined][n % 4];
  let started = 0, cleaned = 0, answer = 'no answer', told = '0';
  const over = (): unknown => { if (kind === 'e') throw own; return VALUES[n]; };
  const work = async (): Promise<unknown> => {
    if (kind === 'n') await new Promise<never>(() => {});
    if (end > 0) await sleep(end * TICK_MS + HAIR_MS);
    return over();
  };
  const go = async (): Promise<void> => {
    const began = now();
    const message = c.limit % 2 === 0 ? undefined : 'too slow';
    const onTimeout = c.cleanup === 0 ? undefined : () => { cleaned++; if (c.cleanup === 2) throw cleanupFailed; };
    const options = message || onTimeout ? { message, onTimeout } : undefined;
    let got: string, signal: AbortSignal | undefined, abortedAt = -1;
    try {
      const v = await timeout((s) => { started++; signal = s; s.addEventListener('abort', () => { abortedAt = Math.floor(now() - began); told = '1'; }); return atOnce && kind !== 'n' && end === 0 ? over() : work(); }, c.limit * TICK_MS, options);
      got = kind === 'v' && Object.is(v, VALUES[n]) ? `v${n}` : `the value ${String(v)}`;
    } catch (e) {
      const limit = c.cleanup === 2 ? e === cleanupFailed : e instanceof TimeoutError && (message ? e.message === message : e.message !== '');
      got = kind === 'e' && e === own ? `e${n}` : limit ? 'T' : `the error ${String(e)}`;
      if (signal?.aborted && !(abortedAt === c.limit && signal.reason instanceof TimeoutError && (c.cleanup === 2 || signal.reason === e))) told = 'told at another instant, or with another reason';
    }
    answer = `${got}@${Math.floor(now() - began)}`;
  };
  return { go, row: () => `${answer} ${started} ${cleaned} ${told}` };
};

const run = async (c: Case, atOnce: boolean): Promise<string> => {
  reset();
  left.clear();
  const calls = c.calls.map((x) => play(x, atOnce));
  let leaked = '';
  void (async () => {
    if (c.together) await Promise.all(calls.map((x) => x.go()));
    else for (const x of calls) await x.go();
    if (left.size > 0) leaked = `, and ${left.size} timers of the brick are left`;
    left.forEach((h) => disarm(h as Parameters<typeof disarm>[0]));
  })();
  await runOut();
  return calls.map((x) => x.row()).join(' ; ') + leaked;
};

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) {
    const [asynchronous, plain] = [await run(c, false), await run(c, true)]; // the works that end at once: async, then plain functions
    rows.push(plain === asynchronous ? plain : `plain functions: ${plain} (but async ones: ${asynchronous})`);
  }
  process.stdout.write(JSON.stringify(rows));
})();
