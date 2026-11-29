// The TypeScript evolver on the cases of scripts/evolver_diff.py.
import { readFileSync } from 'node:fs';
import { evolver } from '../implementations/typescript/level-6/evolver/evolver';
import { factory } from '../implementations/typescript/level-6/factory/factory';

type R = { brick: number; ok: boolean; score: number | null };
type Case = { threshold: number; experiments: { name: number; control: R[]; variant: R[] }[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const build = (rs: R[]) => rs.map((r) => ({ ok: r.ok, lang: 'x', level: 0, primitive: String(r.brick), attempts: 1, ...(r.score === null ? {} : { score: r.score / 100 }) }));
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const ev = evolver(factory({ languages: [], levels: [], primitives: {} }), { regressionThreshold: c.threshold / 100 });
    const parts: string[] = [];
    const names: number[] = [];
    for (const e of c.experiments) {
      if (!names.includes(e.name)) names.push(e.name);
      const r = ev.record({ name: String(e.name), description: '', strategy: { maxRetries: e.name } }, build(e.control), build(e.variant));
      const scale = (e.control.length || 1) * (e.variant.length || 1);
      const regs = r.regressions.map((m) => /Regression in (\S+):/.exec(m)![1]);
      parts.push(`${r.winner} ${Math.round(r.improvement * scale * 100)} ${scale} [${regs.join(',')}]`);
    }
    const order = ev.analyze().map((s) => s.name);
    // apply must give the hypothesis's own strategy: anything else is marked
    const applied = names.flatMap((n) => { const s = ev.apply(String(n)); return s === null ? [] : [s.maxRetries === n ? String(n) : `!${n}`]; });
    out.push(`${parts.join(' ')} | ${order.join(' ')} | ${applied.join(' ')}`);
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
