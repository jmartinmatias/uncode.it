// The TypeScript cache on the cases of scripts/cache_diff.py, on a clock the test sets (Date.now replaced).
import { readFileSync } from 'node:fs';
import { Cache } from '../implementations/typescript/level-3/cache/cache';

type Case = { cap: number; ops: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
let clock = 0;
Date.now = () => clock; // the test's time units are the cache's milliseconds
const order = (c: Cache<number, number>): number[] => { // least recently used first
  const out: number[] = [];
  for (let n = (c as unknown as { tail: { key: number; prev: unknown } | null }).tail; n; n = n.prev as typeof n) out.push(n.key);
  return out;
};
const rows = cases.map((c) => {
  const cache = new Cache<number, number>({ maxSize: c.cap });
  return c.ops.map((op) => {
    let said = '-';
    if (op === 'c') cache.clear();
    else {
      const [body, now] = op.slice(1).split('@');
      if (now !== undefined) clock = Number(now);
      if (op[0] === 's') {
        const [k, rest] = body.split('=');
        const [v, ttl] = rest.split('+');
        if (ttl === undefined) cache.set(Number(k), Number(v)); else cache.set(Number(k), Number(v), Number(ttl));
      } else if (op[0] === 'g') {
        const got = cache.get(Number(body));
        said = got.kind === 'some' ? `v${got.value}` : 'miss';
      } else if (op[0] === 'h') said = cache.has(Number(body)) ? 'yes' : 'no';
      else if (op[0] === 'd') said = cache.delete(Number(body)) ? 'yes' : 'no';
    }
    return `${said}/${order(cache).join(',') || '-'}`;
  });
});
process.stdout.write(JSON.stringify(rows));
