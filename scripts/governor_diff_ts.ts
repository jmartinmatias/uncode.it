// The TypeScript governor on the cases of scripts/governor_diff.py: the cascade check, then the life
// of a rule, conflicts and the rule audit (the words are those of proofs/lean/diff/GovernorDiff.lean).
import { readFileSync } from 'node:fs';
import { governor, type RuleCheck, type PrimitiveView } from '../implementations/typescript/level-8/governor/governor';

type Case = { depth: number; prims: { name: number; deps: number[] }[]; roots: number[]; ops: string[] };

// What TypeScript calls the events, as Python and Go call them: `rule:evolved` was taken here.
const EVENTS: [string, string][] = [['rule:added', 'rule:added'], ['rule:superseded', 'rule:evolved'],
  ['rule:deprecated', 'rule:deprecated'], ['conflict:registered', 'conflict:registered'],
  ['conflict:resolved', 'conflict:resolved'], ['audit:completed', 'audit:completed'], ['audit:finding', 'audit:finding']];

const check = (word: string): RuleCheck => {
  const fails = () => ({ description: 'no', severity: 'warning' as const });
  if (word.startsWith('lt.')) return (p: PrimitiveView) => ((p.score ?? 0) < Number(word.slice(3)) ? fails() : null);
  if (word === 'all') return fails;
  if (word === 'none') return () => null;
  if (word === 'throw') return () => { throw new Error('the check is broken'); };
  if (word === 'junk') return (() => 42) as unknown as RuleCheck;
  return 'not a function' as unknown as RuleCheck;
};

const life = (ops: string[]): string => {
  const g = governor();
  let heard: string[] = [];
  const rules: string[] = [];
  const conflicts: string[] = [];
  const out: string[] = [];
  for (const [mine, theirs] of EVENTS) g.on(mine as 'rule:added', () => { heard.push(theirs); });
  const number = (ids: string[], i: number, kind: string) => (i <= ids.length ? ids[i - 1] : `${kind}-never-${i}`);
  for (const op of ops) {
    const w = op.split(' ');
    heard = [];
    let said: string;
    try {
      if (w[0] === 'a') {
        rules.push(g.addGovernanceRule(w[1] === 'n' ? 'rule' : '  ', 'd', check(w[2])).id);
        said = `+${rules.length}`;
      } else if (w[0] === 'e') {
        const made = g.evolveRule(number(rules, Number(w[1]), 'rule'), check(w[2]));
        rules.push(made.id);
        said = `+${rules.length}v${made.version}`;
      } else if (w[0] === 'd') {
        g.deprecateRule(number(rules, Number(w[1]), 'rule'));
        said = 'ok';
      } else if (w[0] === 'r') {
        const names = w[1].split('.').map((n) => `p${n}`);
        conflicts.push(g.registerConflict(names, w[2] === 'b' ? ' ' : 'd', (w[2] === 'v' ? 'bogus' : 'medium') as 'medium').id);
        said = `+${conflicts.length}`;
      } else if (w[0] === 's') {
        g.resolveConflict(number(conflicts, Number(w[1]), 'conflict'), w[2] === 'g' ? 'merged' : ' ');
        said = 'ok';
      } else {
        const prims = w[1] === '-' ? [] : w[1].split(',').map((x) => ({ name: `p${x.split(':')[0]}`, level: 0, lang: 'typescript', score: Number(x.split(':')[1]) }));
        const r = g.auditRules(prims);
        const found = r.findings.map((f) => `${rules.indexOf(f.ruleId) + 1}@${f.primitive.slice(1)}`).join(',') || '-';
        said = `${found} p${r.passed} f${r.failed}`;
      }
    } catch (err) {
      said = /not found/.test((err as Error).message) ? 'missing' : 'refused';
    }
    out.push(`${said} ${heard.join(',') || '-'}`);
  }
  const st = g.status();
  const state = { active: 'a', deprecated: 'd', superseded: 's' };
  out.push(`S ${g.governanceRules().map((r) => `${rules.indexOf(r.id) + 1}:${r.version}:${state[r.status]}`).join(',') || '-'} ` +
    `${g.registeredConflicts().map((c) => `${conflicts.indexOf(c.id) + 1}:${c.resolved ? 'r' : 'u'}`).join(',') || '-'} ` +
    `${st.rulesActive},${st.rulesTotal},${st.conflictsTotal},${st.conflictsResolved},${st.auditsRun}`);
  return out.join(' ; ');
};

const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const out: string[] = [];
for (const c of cases) {
  const g = governor({ cascadeDepth: c.depth });
  const prims = c.prims.map((p) => ({ name: `p${p.name}`, level: 1, lang: 'typescript', composesFrom: p.deps.map((d) => `p${d}`), ecosystemId: 'e' }));
  g.addEcosystem({ id: 'e', name: 'e', list: () => prims });
  const cascade = c.roots.map((r) => {
    try {
      const b = g.detectCascade(`p${r}`);
      return b.affected.map((a) => `${a.name.slice(1)}:${a.distance}`).join(',') || '-';
    } catch { return 'bad'; }
  }).join(' ; ');
  out.push(`${cascade} # ${g.status().cascadesDetected} | ${life(c.ops)}`);
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
