// The TypeScript retry on the cases of scripts/retry_diff.py.
import { TICK_MS, now, reset, runOut } from './diff_clock';
import { readFileSync } from 'node:fs';
import { retry, type RetryOptions } from '../implementations/typescript/level-1/retry/index';

type Outcome = { id: number; ok: boolean; took: number };
type Use = { start: number; outs: Outcome[] };
type Case = {
  limit: number | null; nan: boolean; base: number | null; backoff: RetryOptions['backoff'] | null;
  should: { refused: number[]; from: number; shown: boolean } | null; notes: boolean; uses: Use[];
};

const ticks = (n: number): Promise<void> => new Promise((r) => setTimeout(r, n * TICK_MS));
// What an attempt fails with: an Error, a bare number (0 too) or an object, so nothing leans on Error.
const failure = (id: number): unknown => (id % 3 === 0 ? id : id % 3 === 1 ? new Error(`e${id}`) : { code: id });
// What an attempt that succeeds gives: its number, or nothing at all for every fourth number.
const worth = (id: number): number | undefined => (id % 4 === 3 ? undefined : id);
type Work = number | undefined;
// Something with a `then` that is not a Promise, as some libraries hand back.
const thenable = (p: Promise<Work>): Promise<Work> => ({ then: p.then.bind(p) }) as Promise<Work>;

const one = async (c: Case): Promise<string> => {
  reset();
  const ids = new Map<unknown, number>(); // the very thing thrown -> its number
  const traces = c.uses.map((): string[] => []);
  const ended = c.uses.map(() => 0); // when the last attempt of each use ended, or when the use began
  const errors = new Map<number, unknown>();
  c.uses.forEach((u) => u.outs.forEach((o) => { if (!o.ok) { const e = failure(o.id); errors.set(o.id, e); ids.set(e, o.id); } }));
  const useOf = (id: number | undefined): number => c.uses.findIndex((u) => u.outs.some((o) => o.id === id));
  // Time that has gone by since the last attempt of the use ended comes first.
  const say = (i: number, said: string): void => {
    if (now() !== ended[i]) traces[i].push(`+${now() - ended[i]}`);
    traces[i].push(said);
    ended[i] = now();
  };

  const { should } = c;
  const options: RetryOptions = {
    ...(c.nan ? { maxAttempts: NaN } : c.limit === null ? {} : { maxAttempts: c.limit }),
    ...(c.base === null ? {} : { delayMs: c.base * TICK_MS }),
    ...(c.backoff === null ? {} : { backoff: c.backoff }),
    ...(should === null ? {} : { shouldRetry: (e: unknown, k: number) => {
      const id = ids.get(e);
      if (should.shown) say(useOf(id), `?${k}:${id}`);
      return !should.refused.includes(id as number) && (should.from === 0 || k < should.from);
    } }),
    ...(c.notes ? { onRetry: (e: unknown, k: number) => { say(useOf(ids.get(e)), `!${k}:${ids.get(e)}`); } } : {}),
  };
  const bare = Object.keys(options).length === 0;

  c.uses.forEach((u, i) => {
    let n = 0;
    const give = (o: Outcome): Work => { ended[i] = now(); if (o.ok) return worth(o.id); throw errors.get(o.id); };
    const operation = (): Work | Promise<Work> => {
      if (n > 0 && now() === ended[i]) traces[i].push('+0');
      const o = u.outs[n++];
      say(i, String(n));
      if (o.took === 0 && o.id % 2 === 0) return give(o); // given or thrown at once
      const later = (o.took > 0 ? ticks(o.took) : Promise.resolve()).then(() => give(o));
      return o.id % 3 === 0 ? thenable(later) : later;
    };
    // The number of the result, if it is the one the last attempt gave.
    const result = (v: Work): string => {
      const last = u.outs[n - 1];
      return `v${v === undefined && last?.ok && worth(last.id) === undefined ? last.id : v}`;
    };
    void ticks(u.start).then(() => { ended[i] = now(); return bare ? retry(operation) : retry(operation, options); })
      .then((v) => say(i, `= ${result(v)}`), (e: unknown) => say(i, `= ${ids.has(e) ? `e${ids.get(e)}` : `another error: ${e}`}`));
  });
  await runOut();
  return traces.map((t) => t.join(' ')).join(' ; ');
};

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) rows.push(await one(c));
  process.stdout.write(JSON.stringify(rows));
})();
