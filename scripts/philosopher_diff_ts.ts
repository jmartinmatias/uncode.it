// The TypeScript philosopher on the cases of scripts/philosopher_diff.py.
import { readFileSync } from 'node:fs';
import { createPhilosopher, type Change, type Simulation } from '../implementations/typescript/level-9/philosopher/philosopher';

type P = { name: number; level: number; deps: number[]; ess: number };
type R = { name: number; applies: number[] };
type Case = { depth: number; budget: number; prims: P[]; rules: R[]; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const impacts = ['none', 'low', 'medium', 'high', 'critical'];
const kinds: Record<string, string> = { foundation: 'f', necessity: 'n', redundancy: 'd', missing: 'm', coherence: 'c' };
const num = (s: string) => (s ? s.slice(1) : '0');
const dots = (xs: readonly string[]) => xs.map(num).join('.') || '-';

const show = (s: Simulation): string => {
  const imp = impacts.indexOf(s.impact);
  if (s.kind === 'removal') return `${dots(s.affected)}|${s.cascadeDepth}|${s.brokenDependencies}|${imp}`;
  if (s.kind === 'merge') return `${dots(s.affected)}|${dots(s.dependsOn)}|${s.eliminatedDependencies}|${imp}`;
  return `${dots(s.affected)}|${dots(s.rules)}|${imp}`;
};
const change = (ch: any[]): Change =>
  ch[0] === 'r' ? { kind: 'removal', target: `p${ch[1]}` }
    : ch[0] === 'm' ? { kind: 'merge', target: `p${ch[1]}`, other: `p${ch[2]}` }
      : { kind: 'restructure', target: `p${ch[1]}`, toLevel: ch[2] };

const out: string[] = [];
for (const c of cases) {
  const ph = createPhilosopher({ maxSimulationDepth: c.depth, maxQuestions: c.budget });
  ph.loadSystem({
    name: 's',
    primitives: c.prims.map((p) => ({ name: `p${p.name}`, level: p.level, dependsOn: p.deps.map((d) => `p${d}`), essential: p.ess === 1 })),
    rules: c.rules.map((r) => ({ name: `r${r.name}`, appliesTo: r.applies.map((t) => `p${t}`) })),
  });
  const said: string[] = [];
  for (const op of c.ops) {
    try {
      if (op[0] === 'r') said.push(show(ph.simulateRemoval(`p${op[1]}`)));
      else if (op[0] === 'm') said.push(show(ph.simulateMerge(`p${op[1]}`, `p${op[2]}`)));
      else if (op[0] === 'x') said.push(show(ph.simulateRestructure(`p${op[1]}`, op[2])));
      else if (op[0] === 'q') {
        const qs = ph.generateQuestions();
        if (JSON.stringify(qs) !== JSON.stringify(ph.questions())) throw new Error('questions() differs');
        said.push(qs.map((q) => `${kinds[q.kind]}:${num(q.target)}:${num(q.other)}:${q.weight}`).join(',') || '-');
      } else if (op[0] === 'p') {
        const p = ph.propose('t', (op[1] as any[][]).map(change));
        said.push(`${impacts.indexOf(p.impact)}:${p.recommendation}`);
      } else said.push(`${ph.simulations().length}/${ph.proposals().length}`);
    } catch (e) {
      if ((e as Error).message === 'questions() differs') throw e;
      said.push('refused');
    }
  }
  out.push(said.join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
