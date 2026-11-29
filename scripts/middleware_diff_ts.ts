// The TypeScript middleware on the cases of scripts/middleware_diff.py.
import { readFileSync } from 'node:fs';
import { composeMiddleware, middleware, type MiddlewareFn } from '../implementations/typescript/level-3/middleware/middleware';

type Case = { input: number; layers: string[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const layer = (k: number, plan: string, marks: string[]): MiddlewareFn<number, number> => async (x, next) => {
  marks.push(`e${k}`);
  if (plan[0] === 'p') { const [a, b] = plan.slice(1).split(',').map(Number); const y = await next(x + a); marks.push(`l${k}`); return y + b; }
  if (plan[0] === 's') { marks.push(`l${k}`); return Number(plan.slice(1)); }
  if (plan === 'f') throw new Error('failed before');
  await next(x + Number(plan.slice(1)));
  throw new Error('failed after');
};
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const marks: string[] = [];
    const chain = composeMiddleware<number, number>(...c.layers.map((p, k) => middleware(layer(k, p, marks))));
    const r = await chain.run(c.input);
    out.push(`${r.kind === 'ok' ? `v${r.value}` : 'err'}/${marks.join(',')}`);
  }
  process.stdout.write(JSON.stringify(out));
})();
