// The TypeScript council on the cases of scripts/council_diff.py.
import { readFileSync } from 'node:fs';
import { council } from '../implementations/typescript/level-6/council/council';

type Member = { raw: string; weight: number; threshold: number };
type Case = { threshold: number; unanimous: boolean; members: Member[] };
const LENSES = ['correctness', 'style', 'completeness', 'performance', 'composability'] as const;
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
(async () => {
  const out: string[] = [];
  for (const c of cases) {
    const calls = c.members.map(() => 0);
    const members = c.members.map((m, i) => ({
      lens: LENSES[i]!, weight: m.weight, threshold: m.threshold / 100,
      evaluate: () => {
        calls[i]!++;
        if (m.raw === 'e') throw new Error('evaluator down');
        return { lens: LENSES[i]!, score: m.raw === 'n' ? NaN : Number(m.raw) / 100, feedback: '', pass: false };
      },
    }));
    const r = await council({ aggregateThreshold: c.threshold / 100, requireUnanimous: c.unanimous, members }).evaluate('code', 'spec', 'ts');
    const den = c.members.reduce((a, m) => a + m.weight, 0);
    const failing = r.scores.flatMap((s, i) => (s.pass ? [] : [i]));
    let line = `${r.pass} ${Math.round(r.aggregate * den * 100)} ${den} | ${failing.join(',')}`;
    if (!calls.every((n) => n === 1)) line += ` !calls=${JSON.stringify(calls)}`;
    out.push(line);
  }
  process.stdout.write(JSON.stringify(out), () => process.exit(0));
})();
