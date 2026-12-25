// The TypeScript pool on the cases of scripts/pool_diff.py.
import { TICK_MS, now, reset, runOut, runTo } from './diff_clock';
import { readFileSync } from 'node:fs';
import { acquire, pool, PoolError, PoolTimeoutError, release } from '../implementations/typescript/level-2/pool/index';

type Case = { size: number; pre: number; limit: number | null; slow: boolean; stubborn: boolean; groups: [number, string[], string[], string[]][] };
type Resource = { id: number };

class Stubborn extends Error {}
// One given back after the closing that fails to go: release hands nobody the promise it leaves behind.
process.on('unhandledRejection', (e) => { if (!(e instanceof Stubborn)) throw e; });

async function one(c: Case): Promise<string> {
  reset();
  const made: Resource[] = [], gone: Resource[] = [];
  let held: Resource[] = [];
  let fail = false, closed = false;
  let said = new Map<number, string>(), fresh: [number, Resource][] = []; // what was said, and handed out, at this instant
  const asked = new Map<number, boolean>(); // who has no answer yet, and whether the pool was closed when they asked
  const make = (): Resource => {
    if (fail) throw new Error('no');
    made.push({ id: made.length });
    return made[made.length - 1];
  };
  const ask = (n: number): void => {
    asked.set(n, closed);
    const refused = (how: string): void => {
      if (how !== 'x' || asked.get(n)) said.set(n, how); // else in line at the closing, and told of it
      asked.delete(n);
    };
    (c.slow ? acquire(p) : p.acquire()).then((r) => { asked.delete(n); said.set(n, ''); fresh.push([n, r]); },
      (e: unknown) => refused(e instanceof PoolTimeoutError ? '-' : e instanceof PoolError ? 'x' : '!'));
  };
  const p = pool<Resource>(c.slow ? async () => { await null; return make(); } : make,
    { size: c.size, timeout: (c.limit ?? 1e6) * TICK_MS, onDestroy: (r) => { gone.push(r); if (c.stubborn) throw new Stubborn(); },
      ...(c.slow ? { healthCheck: async () => { await null; return true; } } : {}) });
  for (const r of await Promise.all(Array.from({ length: c.pre }, () => p.acquire()))) p.release(r);
  const row: string[] = [];
  for (const [t, , steps] of c.groups) {
    said = new Map();
    fresh = [];
    fail = steps.some((s) => s[0] === 'f');
    const spare = made.find((r) => !held.includes(r)) ?? { id: -1 };
    await runTo(t);
    for (const s of steps) {
      if (s === 'c') { closed = true; p.close().catch((e: unknown) => { if (!(e instanceof Stubborn)) said.set(0, '?close failed'); }); }
      else if (s[0] === 'a' || s[0] === 'f') ask(Number(s.slice(1)));
      else {
        const out = s !== 'x' && held.length > 0;
        const r = out ? held.splice(Number(s.slice(1)) % held.length, 1)[0] : spare;
        try { if (c.slow) release(p, r); else p.release(r); if (!out) said.set(0, '?a release of nothing passed'); }
        catch (e) { if (out || !(e instanceof PoolError)) said.set(0, '?a release was refused'); }
      }
    }
    await runTo(t);
    held = held.concat(fresh.sort((a, b) => a[0] - b[0]).map((x) => x[1]));
    const { available, inUse } = p.stats();
    const by = (a: number, b: number): number => a - b;
    const odd = (new Set(held).size !== held.length || held.some((r) => gone.includes(r)) || new Set(gone).size !== gone.length ? '?shared' : '')
      + (closed && asked.size > 0 ? '?in line at the closing, and not told' : '');
    row.push(`${[...said.keys()].sort(by).map((n) => `${n}${said.get(n)}`).join(',') || '-'}/`
      + `${closed ? '*' : [...asked.keys()].sort(by).join(',') || '-'}/${available},${inUse},${made.length},${gone.length}${odd}`);
  }
  // A timer left behind keeps the program from ending.
  const end = now(), waiting = asked.size > 0;
  await runOut();
  return row.join(' ') + (asked.size > 0 ? '?never told' : !waiting && now() !== end ? '?a timer left behind' : '');
}

(async () => {
  const rows: string[] = [];
  for (const c of JSON.parse(readFileSync(0, 'utf8')) as Case[]) rows.push(await one(c));
  process.stdout.write(JSON.stringify(rows));
})();
