// The TypeScript mirror on the cases of scripts/mirror_diff.py.
import { readFileSync } from 'node:fs';
import { createMirror } from '../implementations/typescript/level-10/mirror/mirror';

type Step = [number, number, number[]];
type Case = { th: number; cap: number; ops: any[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
const outcomeName = (n: number) => `Pick K${Math.floor(n / 10)} now v${n % 10}`;
const num = (id: string) => id.split('-')[1];

const out: string[] = [];
for (const c of cases) {
  let clock = 0;
  const told = { b: 0, s: 0 };
  const m = createMirror({ biasThreshold: c.th, maxJournalEntries: c.cap, now: () => clock });
  const start = () => {
    m.attach({ id: 'sys', name: 'system', domain: '' });
    m.on('bias:detected', () => { told.b++; });
    m.on('blindspot:found', () => { told.s++; });
  };
  start();
  const said: string[] = [];
  for (const op of c.ops) {
    if (op[0] === 't') {
      clock = m.decisions().length + 1;
      const chain = (op[3] as Step[]).map((s) => ({ id: '', timestamp: 0, description: `s${s[0]}`, evidence: s[2].map((e) => `e${e}`), confidence: s[1] / 100 }));
      said.push(num(m.traceDecision('d', outcomeName(op[1]), chain, (op[2] as number[]).map(outcomeName)).id));
    } else if (op[0] === 'b') {
      told.b = 0;
      const rows = m.detectBiases().map((b) => {
        const ids = b.affectedDecisions.map(num).join('.');
        if (b.kind === 'confirmation') return `c:${b.pattern.split(' ')[1].slice(1)}:${ids}`;
        if (b.kind === 'anchoring') return `a:${b.pattern.slice(1)}:${ids}`;
        return `r:${b.pattern.split(', ').map((e) => e.slice(1)).join('.')}:${ids}`;
      });
      said.push(`${rows.join(',') || '-'} +${told.b}`);
    } else if (op[0] === 's') {
      told.s = 0;
      const rows = m.findBlindSpots().map((s) => {
        if (s.kind === 'assumed') return `A:${s.assumption.slice(1)}`;
        if (s.kind === 'unexplored') { const w = s.area.split(' '); return `U:${10 * Number(w[1].slice(1)) + Number(w[3].slice(1))}`; }
        return `N:${s.topic.slice(1)}@${s.lastConsidered}`;
      });
      said.push(`${rows.join(',') || '-'} +${told.s}`);
    } else if (op[0] === 'j') {
      m.writeJournal('entry');
      said.push(m.journal().map((e) => `${num(e.id)}=${e.biasesFound.length}/${e.blindSpotsFound.length}`).join(','));
    } else {
      m.destroy();
      start();
      said.push('ok');
    }
  }
  out.push(said.join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
