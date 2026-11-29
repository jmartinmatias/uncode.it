// The TypeScript governor's cascade check on the cases of scripts/governor_diff.py.
import { readFileSync } from 'node:fs';
import { governor } from '../implementations/typescript/level-8/governor/governor';

type Case = { depth: number; prims: { name: number; deps: number[] }[]; roots: number[] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const out: string[] = [];
for (const c of cases) {
  const g = governor({ cascadeDepth: c.depth });
  const prims = c.prims.map((p) => ({ name: `p${p.name}`, level: 1, lang: 'typescript', composesFrom: p.deps.map((d) => `p${d}`), ecosystemId: 'e' }));
  g.addEcosystem({ id: 'e', name: 'e', list: () => prims });
  out.push(c.roots.map((r) => {
    try {
      const b = g.detectCascade(`p${r}`);
      return b.affected.map((a) => `${a.name.slice(1)}:${a.distance}`).join(',') || '-';
    } catch { return 'bad'; }
  }).join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
