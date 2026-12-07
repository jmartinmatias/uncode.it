// The TypeScript narrative on the cases of scripts/narrative_diff.py.
import { readFileSync } from 'node:fs';
import { createNarrative, type ChronicleEvent } from '../implementations/typescript/level-10/narrative/narrative';

type Case = { min: number; threshold: number; lo: number; hi: number; ops: string[][] };
const cases = JSON.parse(readFileSync(0, 'utf8')) as Case[];
// the number in a name: 'arc-12' is 12, 'e3' is 3, 'w7' is 7
const num = (s: string) => s.replace(/\D/g, '');
const dots = (xs: readonly string[]) => xs.map(num).join('.') || '-';
const letters = { active: 'a', completed: 'c', abandoned: 'b' };
const values = { unknown: 0, low: 1, moderate: 2, high: 3 };
const severities = { low: 0, medium: 1, high: 2 };
const millionths = (x: number) => Math.floor(x * 1e6 + 0.5);

const out: string[] = [];
for (const c of cases) {
  const n = createNarrative({ chapterMinEvents: c.min, driftThreshold: c.threshold });
  for (const op of c.ops) {
    try {
      if (op[0] === 'c') n.chronicle({ kind: op[3], id: op[1], timestamp: Number(op[2]), title: 't' } as ChronicleEvent);
      else if (op[0] === 't') n.trackArc('arc', op[1], op[2]);
      else if (op[0] === 'a') n.advanceArc(op[1], op[2], op[3]);
      else if (op[0] === 'x') n.completeArc(op[1]);
      else n.abandonArc(op[1]);
    } catch { /* refused */ }
  }
  const r = n.generateReport('r', c.lo, c.hi);
  out.push([
    'E ' + dots(n.events().map((e) => e.id)),
    'C ' + (n.chapters().map((ch) => dots(ch.events.map((e) => e.id))).join('|') || '-'),
    'A ' + (n.arcs().map((a) => `${num(a.id)}:${letters[a.status]}:${dots(a.events)}:${millionths(a.coherence)}`).join(',') || '-'),
    'D ' + (n.detectDrift().map((d) => `${num(d.arcId)}:${millionths(d.deviation)}:${severities[d.severity]}:${dots(d.direction)}:${dots(d.causes)}`).join(',') || '-'),
    `R ${r.eventsReviewed}:${millionths(r.coherenceScore)}:${values[r.value]}:${dots(r.unaligned)}:${r.chaptersReviewed}:${r.arcsTracked}:${r.driftsDetected}`,
  ].join(' ; '));
}
process.stdout.write(JSON.stringify(out), () => process.exit(0));
