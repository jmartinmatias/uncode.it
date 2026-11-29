// The TypeScript observer on the cases of scripts/observer_diff.py.
import { readFileSync } from 'node:fs';
import { observer } from '../implementations/typescript/level-8/observer/observer';

type P = { name: number; deps: number[]; tags: number[]; score: number | null; deprecated: boolean };
type Case = { th: number; dth: number; ecos: Record<string, P[]>; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const n = (s: string) => s.slice(1);

function ecosystem(c: Case, k: number) {
  const prims = c.ecos[String(k)].map((p) => ({
    name: `p${p.name}`, level: 1, lang: 'typescript', composesFrom: p.deps.map((d) => `p${d}`),
    tags: p.tags.map((t) => `t${t}`), ...(p.score === null ? {} : { score: p.score }), deprecated: p.deprecated,
  }));
  return { id: `e${k}`, name: `e${k}`, list: () => prims };
}

const out: string[] = [];
for (const c of cases) {
  const ob = observer({ patternThreshold: c.th, deprecationThreshold: c.dth });
  const said: string[] = [];
  const pairs = (ps: { pair: readonly string[]; frequency: number; ecosystems: readonly string[] }[]) =>
    ps.map((p) => `${n(p.pair[0])}-${n(p.pair[1])}:${p.frequency}:${p.ecosystems.map(n).join('.')}`).join(',') || '-';
  for (const op of c.ops) {
    if (op[0] === 'o') { ob.addEcosystem(ecosystem(c, op[1])); said.push('ok'); continue; }
    if (op[0] === 'u') { said.push(String(ob.removeEcosystem(`e${op[1]}`))); continue; }
    const snap = ob.analyze();
    if (op[0] === 'p') said.push(pairs(snap.patterns as any));
    else if (op[0] === 'm') {
      const merged = snap.insights.filter((i: any) => i.kind === 'merge-candidate').map((i: any) => i.primitives.join());
      said.push(pairs((snap.patterns as any).filter((p: any) => merged.includes(p.pair.join()))));
    } else if (op[0] === 'd') {
      said.push(snap.insights.filter((i: any) => i.kind === 'deprecation-candidate').map((i: any) => n(i.primitive)).join(',') || '-');
    } else {
      said.push(snap.anomalies.filter((a) => a.type === 'score-outlier').map((a) => n(a.primitives[0])).join(',') || '-');
    }
  }
  out.push(said.join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
