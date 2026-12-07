// The TypeScript discoverer on the cases of scripts/discoverer_diff.py.
import { readFileSync } from 'node:fs';
import { discoverer } from '../implementations/typescript/level-8/discoverer/discoverer';

type P = { name: number; level: number; deps: number[] };
type Case = { th: number; regs: Record<string, P[]>; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const name = (k: number) => (k < 100 ? `p${k}` : `p${Math.floor(k / 100)}-p${k % 100}`);
const n = (s: string) => s.slice(1);

const out: string[] = [];
for (const c of cases) {
  const d = discoverer({ gapThreshold: c.th });
  const said: string[] = [];
  for (const op of c.ops) {
    if (op[0] === 'o') {
      const prims = c.regs[String(op[1])].map((p) => ({ name: name(p.name), level: p.level, lang: 'typescript', composesFrom: p.deps.map(name), tags: [] }));
      try { d.addRegistry({ id: `e${op[1]}`, list: () => prims }); } catch { /* already there */ }
      said.push('ok');
    } else if (op[0] === 'u') {
      said.push(String(d.removeRegistry(`e${op[1]}`)));
    } else if (op[0] === 'g') {
      d.scan();
      said.push(d.gaps().map((g) => `${n(g.pair[0])}-${n(g.pair[1])}:${g.frequency}:${g.suggestedLevel}`).join(',') || '-');
    } else if (op[0] === 'p') {
      d.propose();
      said.push(d.proposals().map((p) => `${n(p.gap.pair[0])}-${n(p.gap.pair[1])}:${p.status}`).join(',') || '-');
    } else {
      try { said.push(d.submit(`proposal-${op[1]}`, { evaluate: () => ({ accepted: op[2] === 1, score: 1 }) }).status); } catch { said.push('refused'); }
    }
  }
  out.push(said.join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
