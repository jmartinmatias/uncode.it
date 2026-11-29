// The TypeScript router on the cases of scripts/router_diff.py.
import { readFileSync } from 'node:fs';
import { router, type RouterBuilder, type Params } from '../implementations/typescript/level-3/router/router';

type Sub = [number, string, string[]];
type R = ['p', number, string, string[]] | ['m', string, number | null, Sub[]];
type Case = { input: string; fallback: number | null; routes: R[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const digits = (v: string) => /^[0-9]+$/.test(v);
const handler = (h: number) => (_i: string, p: Params) => ({ h, p });
type Out = { h: number; p: Params };
const add = (b: RouterBuilder<string, Out>, h: number, pattern: string, ds: string[]) =>
  b.route(pattern, handler(h), Object.fromEntries(ds.map((d) => [d, digits])));
const out: string[] = [];
for (const c of cases) {
  let b = router<string, Out>();
  for (const r of c.routes) {
    if (r[0] === 'p') b = add(b, r[1], r[2], r[3]);
    else {
      let sub = router<string, Out>();
      for (const [h, pattern, ds] of r[3]) sub = add(sub, h, pattern, ds);
      if (r[2] !== null) sub = sub.fallback(handler(r[2]));
      b = b.mount(r[1], sub);
    }
  }
  if (c.fallback !== null) b = b.fallback(handler(c.fallback));
  const m = b.build().match(c.input);
  if (m.kind === 'err') { out.push('none'); continue; }
  const { h } = m.value.handler(c.input, {}) as Out;
  out.push(`h${h} ${Object.entries(m.value.params).sort(([a], [b]) => (a < b ? -1 : 1)).map(([k, v]) => `${k}=${v}`).join(',')}`);
}
process.stdout.write(JSON.stringify(out));
