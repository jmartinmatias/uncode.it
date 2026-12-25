// The TypeScript fetcher on the cases of scripts/fetcher_diff.py.
import { TICK_MS, now, reset, runOut, runTo } from './diff_clock';
import { readFileSync } from 'node:fs';
import { createFetcher, fallback, FetcherError, type FetcherOptions, type FetcherResponse } from '../implementations/typescript/level-2/fetcher/index';
import { TimeoutError } from '../implementations/typescript/level-1/timeout/index';
import { err, ok, type Result } from '../implementations/typescript/level-2/result/index';

type Case = {
  max: number | null; base: number | null; kind: 'fixed' | 'linear' | 'exponential' | null; all: boolean; tell: boolean; stop: number;
  per: number | null; whole: number | null; fb: string | null; option: boolean; gap: number; place: number; nets: { outs: string[]; durs: number[] }[];
};

class Lost extends Error { constructor(readonly code: number) { super(`lost ${code}`); } }
class LostInTime extends TimeoutError { constructor(readonly code: number) { super("the request's own"); } } // a timeout, but not the fetcher's

/** The number of an error; 0 is the limit on an attempt, 1 the limit on the chain. Raw, as the caller's rule and onRetry get it, or in an answer. */
const codeOf = (e: unknown): number => {
  if (e instanceof Lost || e instanceof LostInTime) return e.code;
  if (!(e instanceof FetcherError)) return e instanceof TimeoutError ? 0 : -1;
  if (e.status !== undefined) return e.status;
  if (e.message === 'Request timed out') return 1;
  if (e.message === 'Attempt timed out') return 0;
  return e.cause instanceof Lost || e.cause instanceof LostInTime ? e.cause.code : -1;
};
const nameOf = (code: number): string => (code === 0 ? 'slow' : code === 1 ? 'late' : `e${code}`);
const good = (data: number): FetcherResponse => ({ status: 200, headers: {}, data, ok: true });
const words = (xs: unknown[]): string => xs.join(' ') || '-';

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) {
    reset();
    const starts: number[][] = c.nets.map(() => []);
    const told: string[][] = c.nets.map(() => []);
    const used = c.nets.map(() => 0);
    const answers = c.nets.map(() => 'no answer');
    const requestFn = (url: string): Promise<FetcherResponse> => {
      const n = Number(url.slice(-1));
      const k = starts[n].push(now() - n * c.gap);
      const out = c.nets[n].outs[k - 1] ?? 'e999';
      const wait = c.nets[n].durs[k - 1] ?? 0;
      const code = Number(out.slice(1));
      const fault = code >= 700 && code < 800 ? new LostInTime(code) : new Lost(code);
      const plain = out[0] === 'v' ? good(code) : code < 600 ? { status: code, headers: {}, data: null, ok: false } : null;
      if (plain === null && wait === 0) throw fault; // before there is any promise
      return new Promise((resolve, reject) => { setTimeout(() => (plain ? resolve(plain) : reject(fault)), wait * TICK_MS); });
    };
    // Where the options are given. 0: the limits in the defaults, the rest in the call. 1: all in the call, which must win
    // over wrong defaults (no limit over the chain is then said with 0). 2: all in the defaults but what differs by fetch.
    const retries = !(c.max === 1 && c.option);
    const numbers = { ...(c.max !== null && { maxAttempts: c.max }), ...(c.base !== null && { delayMs: c.base * TICK_MS }), ...(c.kind !== null && { backoff: c.kind }) };
    const wrong = {
      ...(c.max !== null && { maxAttempts: c.max + 2 }), ...(c.base !== null && { delayMs: (c.base + 3) * TICK_MS }),
      ...(c.kind !== null && { backoff: c.kind === 'fixed' ? 'linear' as const : 'fixed' as const }),
    };
    const limits: FetcherOptions = {
      ...(c.per !== null && { attemptTimeout: c.per * TICK_MS }), ...(c.whole !== null && { timeout: c.whole * TICK_MS }),
    };
    const defaults: FetcherOptions = c.place === 0 ? limits
      : c.place === 2 ? { ...limits, ...(retries && { retry: numbers }) }
        : { attemptTimeout: TICK_MS, timeout: TICK_MS, ...(retries && { retry: wrong }), ...(c.fb !== null && c.option && { fallbackFn: () => good(999) }) };
    const fetcher = createFetcher(requestFn, defaults); // one fetcher for every fetch of the case
    const fetchOne = async (n: number): Promise<void> => {
      const worth = (e: unknown, k: number): boolean => (c.all || !(codeOf(e) >= 400 && codeOf(e) < 500)) && (c.stop === 0 || k < c.stop);
      const second = (code: number): FetcherResponse => {
        used[n]++;
        if (c.fb === 'V' || c.fb === 'v77') return good(c.fb === 'V' ? code + 1000 : 77);
        throw new Lost(c.fb === 'E' ? code + 1000 : 877);
      };
      const hooks = {
        ...(!(c.all && c.stop === 0) && { shouldRetry: worth }),
        ...(c.tell && { onRetry: (e: unknown, k: number): void => { told[n].push(`${k}:${nameOf(codeOf(e))}@${now() - n * c.gap}`); } }),
      };
      const options: FetcherOptions = {
        ...(c.place === 1 && { attemptTimeout: undefined, timeout: 0, ...limits }),
        ...(retries && (c.place !== 2 || Object.keys(hooks).length > 0) && { retry: { ...(c.place !== 2 && numbers), ...hooks } }),
        ...(c.fb !== null && c.option && { fallbackFn: (e: FetcherError) => second(codeOf(e)) }),
      };
      const first = (): Promise<Result<FetcherResponse, FetcherError>> => fetcher(`http://x/${n}`, options);
      const r = c.fb === null || c.option ? await first() : await fallback(first, async () => {
        try { return ok(second(-1)); } catch (e) { return err(new FetcherError('Fallback failed', e)); }
      });
      answers[n] = `${r.kind === 'ok' ? `v${r.value.data}` : nameOf(codeOf(r.error))}@${now() - n * c.gap}`;
    };
    for (let n = 0; n < c.nets.length; n++) {
      await runTo(n * c.gap);
      void fetchOne(n);
    }
    await runOut(); // and whatever is sent after the answer
    rows.push(c.nets.map((_, n) => `${answers[n]} | ${words(starts[n])} | ${words(told[n])} | ${['-', 'fallback'][used[n]] ?? 'fallback twice'}`).join(' ; '));
  }
  process.stdout.write(JSON.stringify(rows));
})();
