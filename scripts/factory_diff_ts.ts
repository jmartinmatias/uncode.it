// The TypeScript factory on the cases of scripts/factory_diff.py.
import { readFileSync } from 'node:fs';
import { factory } from '../implementations/typescript/level-6/factory/factory';
import { agent } from '../implementations/typescript/level-5/agent/agent';

type Case = { retries: number; threshold: number; levels: number[][]; tries: string[][]; ops: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const n = c.tries.length;
    const calls = new Array(n).fill(0);
    const last = new Array(n).fill(0);
    const levelOf = new Map<number, number>();
    c.levels.forEach((g, i) => g.forEach((p) => levelOf.set(p, i)));
    const one = (name: string, run: () => unknown) => agent({
      name, tools: [{ name: 't', description: '', execute: run as any }],
      planner: { plan: () => [{ name: 's', tool: 't', input: {} }] }, safety: { maxRetries: 0 },
    } as any);
    const f = factory({
      languages: ['x'], levels: c.levels.map((_, i) => i),
      primitives: Object.fromEntries(c.levels.map((g, i) => [i, g.map((p) => `p${p}`)])),
      maxRetries: c.retries, lockThreshold: c.threshold / 100,
      builderAgent: (_l, _lv, prim) => one('b', () => {
        const p = Number(prim.slice(1));
        const k = calls[p]++;
        const t = c.tries[p]![k];
        if (t === 'e') throw new Error('build failed');
        last[p] = t === undefined ? 0 : Number(t);
        return `code ${last[p]}`;
      }),
      evaluatorAgent: (_l, _lv, prim) => one('e', () => ({ score: last[Number(prim.slice(1))] / 100 })),
    });
    for (const op of c.ops) {
      if (op === 'all') await f.buildAll();
      else { const p = Number(op.slice(1)); await f.build('x', levelOf.get(p)!, `p${p}`); }
    }
    const st = f.status();
    out.push(Array.from({ length: n }, (_, p) => {
      const s = st[Object.keys(st).find((k) => st[k]!.primitive === `p${p}`)!]!;
      return `${s.state}:${s.attempts}:${calls[p]}`;
    }).join(' '));
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
